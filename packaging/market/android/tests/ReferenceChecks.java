package org.dragonhydra.market;

import java.io.FileInputStream;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.json.*;

/** Executed by ART using production classes loaded from the actual signed APK. */
public final class ReferenceChecks {
    private static int cases, fields, numeric;
    private static double maxAbsolute, maxRelative;

    private static void equal(JSONObject target, String key, Object actual) throws Exception {
        Object expected=target.get(key);
        fields++;
        if (actual instanceof Double && expected instanceof Number) {
            double want=((Number)expected).doubleValue(), got=(Double)actual;
            double err=Math.abs(want-got);
            maxAbsolute=Math.max(maxAbsolute,err);
            if (want!=0) maxRelative=Math.max(maxRelative,err/Math.abs(want));
            numeric++;
            if (Double.isFinite(got) && err<=Math.max(1e-12,1e-12*Math.abs(want))) return;
        } else if (actual==null ? expected==JSONObject.NULL : actual.equals(expected)) return;
        throw new AssertionError("case "+cases+" "+key+" expected "+expected+" got "+actual);
    }

    public static void main(String[] args) throws Exception {
        JSONObject vectors=new JSONObject(new String(OddsImport.read(new FileInputStream(args[0])),StandardCharsets.UTF_8));
        JSONArray datasets=vectors.getJSONArray("datasets"), invalid=vectors.getJSONArray("invalid");
        boolean mandatory=false;
        for (int d=0; d<datasets.length(); d++) {
            JSONObject dataset=datasets.getJSONObject(d);
            OddsImport source=new OddsImport(dataset.getString("raw").getBytes(StandardCharsets.UTF_8));
            List<Observation> rows=new ArrayList<>();
            for (Map<String,String> r : source.rows) rows.add(new Observation(rows.size()+1,r));
            if (rows.size()!=dataset.getInt("rows")) throw new AssertionError("Imported row count");
            JSONArray tests=dataset.getJSONArray("cases");
            for (int i=0; i<tests.length(); i++) {
                JSONObject c=tests.getJSONObject(i);
                List<MarketMath.Result> result=MarketMath.compare(rows,c.getString("match"),c.getString("market"),
                    c.getString("side"),c.isNull("cutoff")?null:c.getString("cutoff"),c.getBoolean("strict"));
                JSONArray expected=c.getJSONArray("expected");
                if (expected.length()!=result.size()) throw new AssertionError("Eligible bookmaker count");
                cases++;
                for (int j=0; j<result.size(); j++) {
                    MarketMath.Result r=result.get(j);
                    JSONObject e=expected.getJSONObject(j);
                    equal(e,"book",r.book); equal(e,"time",r.time); equal(e,"status",r.status());
                    equal(e,"record",r.quote==null?null:r.quote.record);
                    equal(e,"previous_record",r.previous==null?null:r.previous.record);
                    equal(e,"best",r.best); equal(e,"implied",r.implied); equal(e,"overround",r.overround);
                    equal(e,"no_vig",r.noVig); equal(e,"fair_odds",r.fairOdds);
                    equal(e,"change",r.change); equal(e,"magnitude",r.magnitude);
                    equal(e,"relative_pct",r.relativePct); equal(e,"implied_change_pp",r.impliedChangePp);
                    if (r.previous!=null && r.quote!=null && r.book.equals("North Book") && r.side.equals("Home")
                            && r.relativePct!=null && r.previous.price.doubleValue()==2.4 && r.quote.price.doubleValue()==2.0) {
                        if (Math.abs(r.relativePct+100.0/6)>1e-12 || Math.abs(r.impliedChangePp-100.0/12)>1e-12)
                            throw new AssertionError("2.40 to 2.00 arithmetic");
                        mandatory=true;
                    }
                }
            }
        }
        for (int i=0; i<invalid.length(); i++) {
            try { new OddsImport(invalid.getString(i).getBytes(StandardCharsets.UTF_8)); }
            catch (Exception rejected) { continue; }
            throw new AssertionError("Accepted invalid input "+i);
        }
        if (!mandatory) throw new AssertionError("Missing required 2.40 to 2.00 example");
        Map<String,String> fixture=new HashMap<>();
        for (String k:OddsImport.FIXTURE) fixture.put(k,k);
        fixture.put("kickoff_utc","2026-03-14T16:00:00Z");
        byte[] compact="bookmaker,market,selection,odds,timestamp\nA,ft_1x2,Home,2.4,2026-03-14T10:00:00Z".getBytes(StandardCharsets.UTF_8);
        for (boolean attested:new boolean[]{false,true}) {
            OddsImport source=new OddsImport(compact,fixture,attested);
            Observation r=new Observation(1,source.rows.get(0));
            if (r.open()!=attested || r.price.doubleValue()!=2.4) throw new AssertionError("Unreported price status");
        }
        System.out.println("PASS: "+cases+" boards, "+fields+" field comparisons, "+numeric+" numeric comparisons, "
            +invalid.length()+" invalid files rejected, maximum absolute error "+maxAbsolute+", maximum relative error "+maxRelative);
    }
}
