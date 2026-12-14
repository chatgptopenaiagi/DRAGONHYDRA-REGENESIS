package org.dragonhydra.market;

import android.text.TextUtils;
import org.json.*;
import java.util.*;

/** A frozen exploratory comparison used by both the screen and document exports. */
final class MarketReport {
    final MarketStore.Edition edition;
    final Observation fixture;
    final String market, side, cutoff;
    final boolean strict;
    final List<MarketMath.Result> books;
    static final String FORMULAS = "d = open decimal odds; implied = 1/d; S = sum(1/d) across the complete open book; "
        + "overround = S-1; no_vig = (1/d)/S; fair_decimal = 1/no_vig; change = b-a; magnitude = abs(b-a); "
        + "relative_pct = 100*(b-a)/a; implied_change_pp = 100*(1/b-1/a); best = max(open d), including ties.";

    MarketReport(MarketStore.Edition edition, List<Observation> rows, Observation fixture, String market,
                 String side, String cutoff, boolean strict) {
        this.edition=edition; this.fixture=fixture; this.market=market; this.side=side; this.cutoff=cutoff; this.strict=strict;
        books=MarketMath.compare(rows,fixture.match,market,side,cutoff,strict);
    }

    static JSONObject input(Observation r) throws JSONException {
        if (r==null) return null;
        JSONObject o=new JSONObject();
        o.put("source_record",r.record).put("selection",r.side).put("availability",r.status)
         .put("observed_utc",r.observed).put("quoted_utc",nullable(r.quoted))
         .put("decimal_odds",nullable(r.price==null?null:r.price.toPlainString()));
        return o;
    }
    static Object nullable(Object value) { return value==null?JSONObject.NULL:value; }

    private JSONObject row(MarketMath.Result r) throws JSONException {
        JSONObject inputs=new JSONObject();
        for (String outcome:Observation.outcomes(market)) inputs.put(outcome,nullable(input(r.snapshot.get(outcome))));
        return new JSONObject().put("bookmaker",r.book).put("observed_utc",r.time)
            .put("previous_snapshot_utc",nullable(r.previousTime)).put("status",r.status())
            .put("decimal_odds",nullable(r.quote==null||r.quote.price==null?null:r.quote.price.toPlainString()))
            .put("snapshot_inputs",inputs).put("previous_selection",nullable(input(r.previous)))
            .put("implied",nullable(r.implied)).put("overround",nullable(r.overround)).put("no_vig",nullable(r.noVig))
            .put("fair_decimal",nullable(r.fairOdds)).put("change",nullable(r.change)).put("magnitude",nullable(r.magnitude))
            .put("relative_pct",nullable(r.relativePct)).put("implied_change_pp",nullable(r.impliedChangePp)).put("best",r.best);
    }

    JSONObject json() throws JSONException {
        JSONArray results=new JSONArray();
        for (MarketMath.Result book:books) results.put(row(book));
        return new JSONObject().put("classification","exploratory").put("instrument",MarketMath.VERSION)
            .put("source_sha256",edition.hash).put("edition_id",edition.id).put("import_mapping",new JSONArray(edition.mapping))
            .put("edition",edition.name).put("kind",edition.kind)
            .put("match_id",fixture.match).put("home",fixture.home).put("away",fixture.away).put("competition",fixture.league)
            .put("kickoff_utc",fixture.kickoff).put("market",market).put("selection",side).put("cutoff",nullable(cutoff))
            .put("cutoff_rule",strict?"exclusive":"inclusive").put("clock","strictly pre-kickoff")
            .put("reference","previous recorded snapshot of the same bookmaker and market")
            .put("closing_line_status","unverified").put("formulas",FORMULAS).put("bookmakers",results);
    }

    String csv() throws JSONException {
        JSONObject context=json();
        JSONArray results=context.getJSONArray("bookmakers");
        context.remove("bookmakers");
        String[] keys={"bookmaker","observed_utc","status","decimal_odds","implied","overround","no_vig",
                "fair_decimal","change","magnitude","relative_pct","implied_change_pp","best","previous_snapshot_utc",
                "previous_selection","snapshot_inputs"};
        StringBuilder text=new StringBuilder("context_json,"+TextUtils.join(",",keys)+"\r\n");
        for (int i=0;i<Math.max(1,results.length());i++) {
            JSONObject item=results.optJSONObject(i);
            text.append(escapeCsv(context.toString()));
            for (String key:keys) {
                Object v=item==null?null:item.opt(key);
                String s=v==null||v==JSONObject.NULL?"":v.toString();
                if (key.equals("bookmaker") && s.matches("^[=+@-].*")) s="'"+s;
                text.append(',').append(escapeCsv(s));
            }
            text.append("\r\n");
        }
        return text.toString();
    }

    private static String escapeCsv(String v) { return "\""+v.replace("\"","\"\"")+"\""; }
}
