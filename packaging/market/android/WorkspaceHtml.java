package org.dragonhydra.market;

import android.text.TextUtils;
import java.util.*;

/** Read-only rendering of computed values. User data is escaped and scripts are disabled. */
final class WorkspaceHtml {
    static String h(Object value) { return value==null?"—":TextUtils.htmlEncode(value.toString()); }
    static String num(Double value, double scale, String unit) {
        return value==null?"—":String.format(Locale.ROOT,"%.2f",value*scale)+unit;
    }
    static String page(String body, boolean contrast) {
        return "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'>"
            +"<meta http-equiv=Content-Security-Policy content=\"default-src 'none';style-src 'unsafe-inline'\">"
            +"<style>*{box-sizing:border-box}body{font:1rem/1.45 Roboto,sans-serif;margin:12px;color:#183d37;background:#fafbf8}"
            +"h2,h3,p{margin:.5em 0}table{border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{border:1px solid #afc0b9;"
            +"text-align:left;padding:.45em;vertical-align:top}th{background:#e8f0ea}.scroll{overflow-x:auto}small{display:block}"
            +".best{background:#d5f1cf;font-weight:bold}code{overflow-wrap:anywhere}summary{font-weight:bold;padding:.65em 0}"
            +"circle{fill:currentColor}svg{width:12em;height:3em;border-bottom:1px solid currentColor}"
            +(contrast?"body,th,td{color:#fff;background:#101010}th{border-color:#fff}.best{background:#fff;color:#000}":"")
            +"</style>"+body;
    }
    static String observations(List<Observation> rows, int page, MarketStore.Edition edition) {
        StringBuilder html=new StringBuilder("<h2>Source observations</h2><p>"+h(edition.name)+" · "+rows.size()
            +" records</p><code>SHA-256 "+h(edition.hash)+"</code><div class=scroll><table><tr>"
            +"<th>Record</th><th>Match / market</th><th>Bookmaker</th><th>Selection</th><th>Decimal</th><th>Status</th>"
            +"<th>Observed UTC</th><th>Quote UTC</th></tr>");
        for (int i=page*25;i<Math.min(rows.size(),(page+1)*25);i++) {
            Observation r=rows.get(i);
            html.append("<tr><td>").append(r.record).append("</td><td>").append(h(r.match)).append("<small>")
                .append(h(r.market)).append("</small></td><td>").append(h(r.book)).append("</td><td>").append(h(r.side))
                .append("</td><td>").append(price(r)).append("</td><td>").append(h(r.status)).append("</td><td>")
                .append(h(r.observed)).append("</td><td>").append(h(r.quoted)).append("</td></tr>");
        }
        return html.append("</table></div>").toString();
    }
    private static String price(Observation r) { return r==null||r.price==null?"—":h(r.price.toPlainString()); }
    private static String metric(MarketMath.Result r,int i) {
        switch(i) {
            case 0: return h(r.status())+(r.best?" · Best open":"");
            case 1: return price(r.quote);
            case 2: return num(r.implied,100,"%");
            case 3: return num(r.overround,100,"%");
            case 4: return num(r.noVig,100,"%");
            case 5: return num(r.fairOdds,1,"");
            case 6: return num(r.change,1,"");
            case 7: return num(r.magnitude,1,"");
            case 8: return num(r.relativePct,1,"%");
            case 9: return num(r.impliedChangePp,1," pp");
            case 10: return h(r.time);
            default: return price(r.previous)+"<small>"+h(r.previousTime)+"</small>";
        }
    }
    static String comparison(MarketReport report,List<Observation> rows,int page) {
        List<MarketMath.Result> visible=report.books.subList(Math.min(page*6,report.books.size()),Math.min((page+1)*6,report.books.size()));
        StringBuilder html=new StringBuilder("<h2>"+h(report.fixture.home)+" vs "+h(report.fixture.away)+"</h2><p>"
            +h(report.edition.kind)+" · Exploratory comparison</p><p>"+h(report.market)+" · "+h(report.side)
            +" · pre-kickoff</p>");
        if (report.books.isEmpty()) return html.append("<p>No eligible bookmaker snapshots at this cutoff.</p>").toString();
        html.append("<div class=scroll><table><tr><th>Measure</th>");
        for (MarketMath.Result b:visible) html.append("<th>").append(h(b.book)).append("</th>");
        html.append("</tr>");
        String[] names={"Availability","Decimal odds","Implied","Overround","No-vig probability","No-vig fair decimal",
            "Price change","Absolute change","Relative change","Implied change","Observed UTC","Previous input"};
        for (int i=0;i<names.length;i++) {
            html.append("<tr><th>").append(names[i]).append("</th>");
            for (MarketMath.Result b:visible) html.append(i<=1 && b.best?"<td class=best>":"<td>").append(metric(b,i)).append("</td>");
            html.append("</tr>");
        }
        html.append("</table></div><details><summary>Inputs and formulas</summary><p>").append(h(MarketMath.VERSION))
            .append("</p><p>").append(h(MarketReport.FORMULAS)).append("</p>");
        for (MarketMath.Result b:visible) {
            html.append("<p><b>").append(h(b.book)).append("</b> · ").append(h(b.time)).append("<br>");
            for (String side:Observation.outcomes(report.market)) {
                Observation r=b.snapshot.get(side);
                html.append(h(side)).append(" ").append(price(r)).append(" · ").append(r==null?"missing":h(r.status)+" #"+r.record).append("<br>");
            }
            if (b.previous!=null) html.append("Previous selection #").append(b.previous.record).append(" · ")
                .append(h(b.previous.status)).append(" · ").append(price(b.previous));
            html.append("</p>");
        }
        html.append("</details><details><summary>Recorded price history</summary><p>Dots show open prices in snapshot order. "
            +"Gaps indicate a missing or non-open selection. Each chart uses its own price range.</p>");
        for (MarketMath.Result b:visible) {
            TreeMap<String,Observation> history=new TreeMap<>();
            for (Observation r:rows) if (r.match.equals(report.fixture.match) && r.market.equals(report.market)
                    && r.book.equals(b.book) && r.observed.compareTo(b.time)<=0) {
                if (!history.containsKey(r.observed) || r.side.equals(report.side))
                    history.put(r.observed,r.side.equals(report.side)?r:null);
            }
            while (history.size()>24) history.pollFirstEntry();
            double min=Double.POSITIVE_INFINITY,max=0;
            for (Observation r:history.values()) if (r!=null && r.open()) {
                min=Math.min(min,r.price.doubleValue()); max=Math.max(max,r.price.doubleValue());
            }
            html.append("<p>").append(h(b.book)).append(" · latest ").append(history.size()).append(" snapshot(s)</p>");
            if (max==0) { html.append("<p>No open prices.</p>"); continue; }
            html.append("<svg role='img' aria-label='Observed open prices in snapshot order' viewBox='0 0 200 48'>");
            int j=0;
            for (Observation r:history.values()) {
                if (r!=null && r.open()) {
                    double y=max==min?24:44-40*(r.price.doubleValue()-min)/(max-min);
                    html.append("<circle r='3' cx='").append(4+192*j/Math.max(1,history.size()-1)).append("' cy='").append(y).append("'/>");
                }
                j++;
            }
            html.append("</svg><small>Range ").append(min).append(" to ").append(max).append("</small>");
        }
        return html.append("</details><p>Movement uses recorded observations. The bookmaker closing line is unverified.</p>").toString();
    }
}
