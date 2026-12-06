import json,io,zipfile,sqlite3,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'historical'))
from stage import BASE,ROOT,check,mkdir,sha,dump,ASSETS,csv_members,season,inferred
from analysis import calculate,markets
from entry import preflight
from sqlstore import Pg,Ms,closing
class Retrospective(unittest.TestCase):
    def test_same_day_and_future_cannot_change_issued_vector(self):
        def game(day,n,h,a):return [day,"2024/2025",format(n,"064x"),"H","A",h,a]
        one=game("2024-09-01",1,3,0);two=game("2024-09-01",2,0,4);later=game("2024-09-10",3,7,1)
        issued=lambda rows:calculate(rows)[1]
        first=issued([one,two])
        self.assertEqual(issued([one,two,later])[:2],first)
        changed=one[:];changed[-2:]=[0,5]
        self.assertEqual(issued([changed,two]),first)
        self.assertNotEqual(issued([one,two,later])[-1][2],issued([changed,two,later])[-1][2])

    def test_incomplete_market_is_excluded(self):
        spec=[(("B365","preclosing"),{"H":0,"D":1,"A":2})]
        for row in [["2","", "3"],["2","NaN","3"],["2","inf","3"],["2","-1","3"],["2","3"]]:self.assertFalse(list(markets(row,spec)))
        _,_,od,p,margin=next(markets(["2","3","4"],spec));self.assertAlmostEqual(sum(p),1);self.assertGreater(p[0],p[2]);self.assertAlmostEqual(margin,1/12)

    def test_unrelated_name_cannot_supply_division(self):
        data=b"Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\nD1,10/09/2024,A,B,1,0\nD1,02/05/2025,C,D,0,1\n"
        self.assertIsNone(inferred(data,"E0.csv"))
        self.assertEqual(inferred(data,"D1.csv")["season"],"2024/2025")
        self.assertEqual(season("2024/25"),"2024/2025")

    def test_spreadsheet_active_values_refused(self):
        from backend import checked_csv
        for v in ("=1+2"," +3","-2", "@sum(2)","\t1","\r=2"):
            with self.assertRaises(ValueError):checked_csv('"'+v+'"\n')
        self.assertEqual(checked_csv('Home,Draw,Away\n0.5,0.3,0.2\n'),'Home,Draw,Away\n0.5,0.3,0.2\n')

    def test_archive_member_traversal_and_duplicates(self):
        tpl=ASSETS["season-2024-2025"]
        def archive(names):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w') as z:
                for name in names:z.writestr(name,b'football')
            return buf.getvalue()
        for keys in [["../E0.csv"],["one/E0.csv","two/E0.csv"]]:
            with self.assertRaises(ValueError):list(csv_members(archive(keys),tpl,ASSETS))
        self.assertEqual(list(csv_members(archive(["one/E0.csv"]),tpl,ASSETS))[0][1]["division"],"E0")

class LiveHistorical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=json.loads((BASE/"active.json").read_bytes());p=check(BASE/cls.r["stage"]/"stage.sqlite3",ROOT)
        cls.db=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)
    @classmethod
    def tearDownClass(cls):cls.db.close()
    def test_file_custody_and_inbox(self):
        from stage import INBOX
        for raw, in self.db.execute("select doc from files"):
            d=json.loads(raw);h=d["sha256"]
            self.assertEqual(sha(check(INBOX/d["path"],INBOX).read_bytes()),h)
            self.assertEqual(sha(check(BASE/"objects"/h[:2]/h,ROOT).read_bytes()),h)
    def test_match_partition(self):
        i=self.r["inventory"];self.assertEqual(i["source_observations"],sum(i[k] for k in ("unique_matches","rejected_observations","conflicting_clean_observations","duplicate_clean_observations")))
        self.assertEqual(self.db.execute("select count(distinct mkey) from matches").fetchone()[0],i["unique_matches"])
    def test_half_time_and_rejections(self):
        self.assertEqual(self.db.execute("select count(*) from matches where hh>hg or ha>ag or (hh is null)<>(ha is null)").fetchone()[0],0)
        self.assertEqual(self.db.execute("select count(*) from matches m join obs o on m.oid=o.id where o.flags<>'[]'").fetchone()[0],0)
    def test_originals_source_links(self):
        self.assertEqual(self.db.execute("select count(*) from obs o left join datasets s on s.id=o.sid where s.id is null").fetchone()[0],0)
        self.assertEqual(self.db.execute("select count(*) from matches m left join obs o on o.id=m.oid where o.id is null").fetchone()[0],0)
    def test_both_engine_markers(self):
        for pg,label in ((True,"pg"),(False,"ms")):
            with closing(Pg() if pg else Ms()) as db:
                rows=db.run("SELECT digest,rows_total FROM gfh_ready WHERE edition="+("$1" if pg else "?"),[self.r["edition"]])
                self.assertEqual(rows[0][0],self.r["stores"][label]["sha256"])
                self.assertEqual(int(rows[0][1]),sum(self.r["stores"][label]["counts"].values()))
    def test_database_destinations(self):
        paths=preflight();self.assertEqual(set(paths),{"pg","ms"});self.assertTrue(all(Path(p).drive.lower()=='c:' for qs in paths.values() for p in qs))
    def test_research_uses_heldout_match_identity(self):
        data=json.loads(self.db.execute("select doc from views where id='research-forecasts'").fetchone()[0])
        expected=set(self.db.execute("select id,day from matches where country='England' and division='E0' and season='2024/2025'"))
        self.assertEqual({(k,d) for k,d,_ in data},expected);self.assertEqual(sha(dump(data).encode()),self.r['research']['forecast_hash'])
        self.assertTrue(all(abs(sum(p)-1)<1e-10 for _,_,models in data for p in models.values()))
