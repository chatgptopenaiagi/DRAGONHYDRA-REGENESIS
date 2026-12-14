"""Regression oracles for market-observations/1 and market-comparison/1."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import csv
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from cli import SAMPLE, SAMPLE_RECEIPT, SAMPLE_RIGHTS, SAMPLE_SOURCE, main
from evidence import FIELDS, edition, import_file, replay, utc
from calculations import scenario, sealed_models
from kernel import sha

SOURCE_ROWS = list(csv.DictReader(io.StringIO(SAMPLE.read_text(encoding="utf-8"))))
MATCH = ["--match", "harbour-vale"]
EARLY = "2026-03-14T10:00:00Z"


def json_edition(rows):
    return edition(json.dumps(rows).encode(), "json", "Personal export", "Owner permission", "personal")


def fixture_board(*args):
    return main(["compare", *MATCH, *args])["comparison"]


def by_book(board):
    return {b["bookmaker"]: b for b in board["bookmakers"]}


class Imports(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.library = self.root / "editions"

    def demo(self):
        return import_file(SAMPLE, self.library, SAMPLE_SOURCE, SAMPLE_RIGHTS, "synthetic")

    def test_pinned_round_trip_and_concurrent_idempotence(self):
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(lambda _: self.demo(), range(3)))
        self.assertEqual(len(set(r["path"] for r in results)), 1)
        self.assertEqual([p.name for p in self.library.iterdir()], [SAMPLE_RECEIPT + ".sqlite"])
        meta, rows, receipt = replay(Path(results[0]["path"]), SAMPLE_RECEIPT)
        self.assertEqual(receipt, SAMPLE_RECEIPT)
        self.assertEqual(meta["source_sha256"], sha(SAMPLE.read_bytes()))
        self.assertEqual([r["source_row"] for r in rows], list(range(1, 28)))
        self.assertEqual(len({r["observation_sha256"] for r in rows}), 27)

    def test_all_three_adapters_keep_prices_and_source_identity(self):
        path = self.root / "source.sqlite"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE odds(source_row INTEGER PRIMARY KEY," + ",".join(k + " TEXT" for k in FIELDS) + ")")
            for i, r in enumerate(SOURCE_ROWS, 100):
                db.execute("INSERT INTO odds VALUES(" + ",".join("?" for _ in range(13)) + ")",
                           [i, *(r[k] for k in FIELDS)])
        js = self.root / "source.json"
        js.write_text(json.dumps(SOURCE_ROWS), encoding="utf-8")
        input_hash = sha(path.read_bytes())
        receipts, normalized = set(), []
        for src in (SAMPLE, js, path):
            artifact = import_file(src, self.library, "File set", "Own research", "synthetic")
            meta, rows, receipt = replay(Path(artifact["path"]))
            self.assertEqual(meta["source_sha256"], sha(src.read_bytes()))
            self.assertEqual(rows[0]["source_row"], 100 if src == path else 1)
            receipts.add(receipt)
            normalized.append([[r[k] for k in FIELDS] for r in rows])
        self.assertEqual(len(receipts), 3)
        self.assertEqual(normalized, [normalized[0]] * 3)
        self.assertEqual(input_hash, sha(path.read_bytes()))

    def test_failed_import_never_publishes_partial_rows(self):
        path = self.root / "bad.json"
        path.write_text(json.dumps(SOURCE_ROWS + [dict(SOURCE_ROWS[0], decimal_odds=None)]))
        with self.assertRaisesRegex(ValueError, "record 28"):
            import_file(path, self.library, "Source", "Permission", "personal")
        self.assertFalse(self.library.exists())

    def test_corrections_create_an_independent_edition(self):
        path = self.root / "prices.json"
        def capture(price):
            path.write_text(json.dumps([dict(SOURCE_ROWS[0], decimal_odds=price)]))
            return import_file(path, self.library, "Source", "Permission", "historical")
        first, second = capture("2.40"), capture("2.41")
        self.assertNotEqual(first["receipt"], second["receipt"])
        self.assertEqual(replay(Path(first["path"]))[1][0]["decimal_odds"], "2.4")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            replay(Path(second["path"]), first["receipt"])

    def test_sql_freeze_and_tamper_detection(self):
        path = Path(self.demo()["path"])
        with closing(sqlite3.connect(path)) as db, db:
            for sql in ("UPDATE observations SET decimal_odds='9'", "DELETE FROM source_file",
                        "INSERT INTO observations(source_row) VALUES(500)"):
                with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
                    db.execute(sql)
            db.execute("DROP TRIGGER freeze_observations_UPDATE")
            db.execute("UPDATE observations SET decimal_odds='9' WHERE source_row=1")
        with self.assertRaisesRegex(ValueError, "source record 1"):
            self.demo()

    def test_standalone_sqlite_contract(self):
        path = self.root / "source.db"
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE VIEW odds AS SELECT 1 AS source_row")
        with self.assertRaisesRegex(ValueError, "ordinary odds table"):
            import_file(path, self.library, "Source", "Permission", "historical")
        Path(str(path) + "-wal").touch()
        with self.assertRaisesRegex(ValueError, "closed standalone"):
            import_file(path, self.library, "Source", "Permission", "historical")

    def test_validation_preserves_semantics(self):
        for changes in (dict(selection="home"), dict(decimal_odds=float("nan")), dict(decimal_odds=1),
                        dict(decimal_odds=True), dict(decimal_odds="3.000000001"), dict(observed_utc="yesterday"),
                        dict(observed_utc="2026-03-14T09:00:00Z"), dict(availability="unavailable"),
                        dict(market="result"), dict(unknown=0)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                json_edition([dict(SOURCE_ROWS[0], **changes)])
        for changes in (dict(home="Different"), dict(observed_utc="2026-03-14T11:00:00+01:00")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                json_edition([SOURCE_ROWS[0], dict(SOURCE_ROWS[0], **changes)])

    def test_duplicate_headers_keys_and_empty_sources(self):
        for fmt, raw in (("json", b'[{"a":1,"a":2}]'), ("csv", b"a,a\n1,2\n"),
                         ("json", b"[]"), ("csv", b"")):
            with self.subTest(fmt=fmt, raw=raw), self.assertRaises(ValueError):
                edition(raw, fmt, "s", "r", "personal")


class Calculations(unittest.TestCase):
    def test_closed_form_fair_prices_and_proxy(self):
        board = fixture_board("--entry-at", EARLY)
        book = by_book(board)["North Book"]
        home, draw, away = book["selections"]
        self.assertAlmostEqual(book["overround"], 1/28)
        self.assertAlmostEqual(home["implied"], 1/2)
        self.assertAlmostEqual(home["no_vig"], 14/29)
        self.assertAlmostEqual(home["fair_decimal"], 29/14)
        self.assertAlmostEqual(draw["no_vig"], 8/29)
        self.assertAlmostEqual(away["no_vig"], 7/29)
        self.assertAlmostEqual(home["clv_proxy"], .2)
        self.assertEqual(home["earlier_observation"]["source_row"], 1)
        self.assertEqual(home["observation"]["source_row"], 7)

    def test_unavailable_missing_and_suspended_remain_distinct(self):
        books = by_book(fixture_board())
        south, east = books["South Book"], books["East Book"]
        self.assertIsNone(south["overround"])
        self.assertIsNone(south["selections"][0]["no_vig"])
        suspended, unavailable = (r["observation"] for r in south["selections"][1:])
        self.assertEqual((suspended["availability"], suspended["decimal_odds"]), ("suspended", "3.3"))
        self.assertEqual((unavailable["availability"], unavailable["decimal_odds"]), ("unavailable", None))
        self.assertIsNone(east["selections"][1]["observation"])
        self.assertIsNone(east["selections"][0]["observation"]["quoted_utc"])

    def test_cutoff_delayed_capture_and_no_forward_filling(self):
        early = by_book(fixture_board("--as-of", EARLY))
        self.assertEqual(set(early), {"North Book", "South Book"})
        self.assertEqual(early["North Book"]["selections"][0]["observation"]["decimal_odds"], "2.4")
        future = by_book(fixture_board("--as-of", "2026-03-15T00:00:00Z"))
        self.assertEqual(future["North Book"]["selections"][0]["observation"]["decimal_odds"], "2")
        self.assertEqual(fixture_board("--as-of", "2026-03-14T09:59:59Z")["bookmakers"], [])
        raw = main(["quotes", *MATCH, "--as-of", "2026-03-14T16:01:00Z"])["quotes"]
        self.assertTrue(any(r["decimal_odds"] == "1.9" for r in raw))
        self.assertIsNone(future["South Book"]["selections"][1]["implied"])

    def test_proxy_needs_distinct_snapshots_and_ordered_cutoffs(self):
        same = by_book(fixture_board("--entry-at", "2026-03-14T15:00:00Z"))["North Book"]
        self.assertIsNone(same["selections"][0]["clv_proxy"])
        with self.assertRaisesRegex(ValueError, "precede"):
            fixture_board("--entry-at", EARLY, "--as-of", EARLY)

    def test_retrospective_archive_uses_late_evidence_only_by_request(self):
        board = fixture_board("--clock", "retrospective")
        self.assertEqual(board["clock"], "retrospective")
        self.assertEqual(by_book(board)["North Book"]["selections"][0]["observation"]["decimal_odds"], "1.9")
        with self.assertRaisesRegex(ValueError, "pre-kickoff clock"):
            fixture_board("--clock", "retrospective", "--entry-at", EARLY)

    def test_binary_markets_use_their_own_denominator(self):
        for market, labels in (("ft_ou_2.5", ["Over", "Under"]), ("ft_btts", ["Yes", "No"])):
            rows = by_book(fixture_board("--market", market))["North Book"]["selections"]
            self.assertEqual([r["selection"] for r in rows], labels)
            self.assertAlmostEqual(sum(r["no_vig"] for r in rows), 1)
            with self.assertRaises(ValueError):
                fixture_board("--market", market, "--rates", "1", "2")

    def test_models_are_labeled_and_unit_return_can_be_negative(self):
        board = fixture_board("--rates", "0", "0", "--rho", "0")
        self.assertEqual([m["name"] for m in board["models"]], ["Poisson", "Dixon–Coles"])
        self.assertEqual(board["models"][0]["probabilities"], {"Home": 0, "Draw": 1, "Away": 0})
        home, draw, _ = by_book(board)["North Book"]["selections"]
        self.assertEqual(home["models"]["Poisson"]["unit_return"], -1)
        self.assertEqual(draw["models"]["Poisson"]["unit_return"], 2.5)
        self.assertAlmostEqual(draw["models"]["Poisson"]["model_edge"], 1 - 8/29)
        for rates, rho in ((None, .1), ((-1, 1), None), ((2, 2), 1), ((100, 1), None)):
            with self.subTest(rates=rates, rho=rho), self.assertRaises(ValueError):
                scenario(rates, rho)

    def test_sealed_comparison_requires_exact_identity_and_issue_time(self):
        from prospective import read_forecasts
        _, events = read_forecasts()
        event = events[0]
        p = event["payload"]
        f = dict(match_id=p["fixture"], competition=p["league"], home=p["names"][0], away=p["names"][1],
                 kickoff_utc=utc(p["scheduled_utc"]))
        models, reason = sealed_models(f, utc(event["at"]), events, "ensemble")
        self.assertIsNone(reason)
        self.assertEqual(models[0]["receipt"], event["hash"])
        self.assertEqual(models[0]["probabilities"], p["models"]["ensemble"]["p"])
        for match, cutoff in ((dict(f, home=f["away"]), f["kickoff_utc"]), (dict(f, match_id="other"), f["kickoff_utc"]),
                              (f, utc(p["cutoff_utc"]))):
            self.assertFalse(sealed_models(match, cutoff, events, "ensemble")[0])


class Explorer(unittest.TestCase):
    def test_navigation_filter_and_as_of_history(self):
        self.assertEqual([m["match_id"] for m in main(["matches", "--team", "VALE"])["matches"]], ["harbour-vale"])
        self.assertEqual(len(main(["matches", "--competition", "example cup"])["matches"]), 1)
        self.assertEqual(len(main(["quotes", "--as-of", EARLY])["quotes"]), 6)
        self.assertFalse(main(["matches", "--team", "missing"])["matches"])

    def test_html_report_reproducibility_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "report.html"
            args = ["explore", "--output", str(path), *MATCH, "--rates", "1.4", "1.1", "--rho", "-0.05"]
            main(args)
            before = path.read_bytes()
            main(args)
            self.assertEqual(before, path.read_bytes())
            for token in ("Dixon–Coles", "exploratory scenario", "Suspended", "Missing", SAMPLE_RECEIPT):
                self.assertIn(token, before.decode())
            self.assertIn(" pp / return ", before.decode())
            with self.assertRaisesRegex(ValueError, "different file"):
                main(["explore", "--output", str(path)])
            self.assertEqual(before, path.read_bytes())

    def test_html_escapes_supplied_labels(self):
        from viewer import render
        board = fixture_board()
        match = dict(board["fixture"], home="<script>injected()</script>")
        meta = dict(source="<b>source</b>", kind="synthetic", rights="fixture", source_sha256="0"*64)
        html = render(meta, SAMPLE_RECEIPT, [(match, [board], None)])
        self.assertIn("&lt;script&gt;injected()&lt;/script&gt;", html)
        self.assertNotIn("<script>injected()", html)
        self.assertIn("&lt;b&gt;source&lt;/b&gt;", html)


class MovementTests(unittest.TestCase):
    def test_signed_changes_and_inverse_price_ratio(self):
        north = by_book(fixture_board("--entry-at", EARLY))["North Book"]
        home, draw, _ = north["selections"]
        m = home["movement"]
        self.assertAlmostEqual(m["decimal_change"], -.4)
        self.assertAlmostEqual(m["absolute_change"], .4)
        self.assertAlmostEqual(m["percent_change"], -100/6)
        self.assertAlmostEqual(m["implied_change_pp"], 100/12)
        self.assertAlmostEqual(m["observed_price_ratio"], .2)
        self.assertGreater(draw["movement"]["decimal_change"], 0)
        self.assertLess(draw["movement"]["implied_change_pp"], 0)
        self.assertIsNone(fixture_board()["closing_line"]["decimal_odds"])

    def test_previous_snapshot_and_unavailable_endpoints(self):
        books = by_book(fixture_board())
        self.assertEqual(books["North Book"]["selections"][0]["earlier_observation"]["source_row"], 1)
        self.assertIsNone(books["East Book"]["selections"][0]["movement"])
        self.assertIsNone(books["South Book"]["selections"][1]["movement"])
        self.assertIsNone(by_book(fixture_board("--clock", "retrospective"))["North Book"]["selections"][0]["movement"])

    def test_exclusive_cutoff_keeps_clocks_and_missing_books(self):
        strict = fixture_board("--before", "2026-03-14T16:00:00+01:00")
        inc = fixture_board("--as-of", "2026-03-14T15:00:00Z")
        self.assertEqual(strict["cutoff_boundary"], "exclusive")
        self.assertEqual(by_book(strict)["North Book"]["selections"][0]["observation"]["source_row"], 1)
        self.assertEqual(by_book(inc)["North Book"]["selections"][0]["observation"]["source_row"], 7)
        self.assertEqual(fixture_board("--before", EARLY)["bookmakers"], [])

    def test_best_prices_across_partial_markets_and_spread(self):
        cross = fixture_board()["cross_book"]
        self.assertEqual(cross["Home"], dict(open_books=3, best_decimal="2.1",
                         bookmakers=["South Book"], spread_decimal=.1))
        self.assertEqual(cross["Draw"]["bookmakers"], ["North Book"])
        self.assertIsNone(cross["Draw"]["spread_decimal"])
        self.assertEqual(fixture_board("--before", EARLY)["cross_book"]["Away"]["bookmakers"], [])

    def test_tied_best_and_no_fictitious_margin(self):
        from movement import compare
        meta, rows, receipt = json_edition([dict(SOURCE_ROWS[0], bookmaker=b) for b in ("Z", "A")])
        board = compare(fixture_board()["fixture"], rows, "ft_1x2")
        self.assertEqual(board["cross_book"]["Home"]["bookmakers"], ["A", "Z"])
        self.assertEqual(board["cross_book"]["Home"]["spread_decimal"], 0)
        self.assertIsNone(board["cross_book"]["Draw"]["best_decimal"])
        self.assertTrue(all(b["overround_gap_pp"] is None for b in board["bookmakers"]))

    def test_margin_comparison_denominators(self):
        books = by_book(fixture_board("--as-of", EARLY))
        gap = 100 * (1/16 - (1/2.25 + 1/3.4 + 1/3.1 - 1))
        self.assertAlmostEqual(books["North Book"]["overround_gap_pp"], gap)
        self.assertEqual(books["South Book"]["overround_gap_pp"], 0)
        self.assertTrue(all(b["overround_gap_pp"] is None for b in fixture_board()["bookmakers"]))

    def test_versioned_methods_and_v1_control(self):
        board = fixture_board("--rates", "1.4", "1.1", "--rho", "-0.05")
        for key in ("Poisson", "Dixon–Coles", "unit_return", "percent_change", "spread_decimal", "best_decimal"):
            method = board["methods"][key]
            self.assertEqual(method["version"], "market-comparison/2")
            self.assertTrue(method["inputs"] and method["formula"])
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "control.html"
            main(["explore", "--output", str(path), *MATCH, "--instrument-version", "1", "--rates",
                  "1.4", "1.1", "--rho", "-0.05", "--entry-at", EARLY])
            self.assertEqual(sha(path.read_bytes()), "3069ff32fd2bcb9311729cd140ae781e8431af087ea2c9e8b6fd916eb2aee972")
