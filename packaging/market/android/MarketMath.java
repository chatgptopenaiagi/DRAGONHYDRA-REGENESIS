package org.dragonhydra.market;

import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.util.*;

/** Java port of the pre-kickoff snapshot path in market-comparison/2. */
final class MarketMath {
    static final String VERSION = "market-comparison/2 · Android port 1";
    private static final MathContext MC = new MathContext(28, RoundingMode.HALF_EVEN);

    // Python sorts labels by Unicode scalar value; Java's natural ordering uses UTF-16 units.
    private static int compareLabels(String left, String right) {
        int i=0, j=0;
        while (i<left.length() && j<right.length()) {
            int a=left.codePointAt(i), b=right.codePointAt(j);
            if (a!=b) return Integer.compare(a,b);
            i+=Character.charCount(a);
            j+=Character.charCount(b);
        }
        return Integer.compare(left.length()-i,right.length()-j);
    }

    static final class Result {
        final String book, time, previousTime, side;
        final Map<String,Observation> snapshot;
        final Observation quote, previous;
        Double implied, overround, noVig, fairOdds, change, magnitude, relativePct, impliedChangePp;
        boolean best;

        Result(String book, String side, List<String> outcomes, TreeMap<String,Map<String,Observation>> history) {
            this.book=book; this.side=side;
            time=history.lastKey(); previousTime=history.lowerKey(time);
            snapshot=history.get(time); quote=snapshot.get(side);
            previous=previousTime==null ? null : history.get(previousTime).get(side);
            double sum=0, correction=0;
            boolean complete=true;
            for (String outcome : outcomes) {
                Observation r=snapshot.get(outcome);
                if (r==null || !r.open()) { complete=false; break; }
                double impliedPrice=1.0/r.price.doubleValue();
                double total=sum+impliedPrice;
                correction+=sum>=impliedPrice ? (sum-total)+impliedPrice : (impliedPrice-total)+sum;
                sum=total;
            }
            sum+=correction;
            if (complete) overround=sum-1;
            if (quote==null || !quote.open()) return;
            implied=1.0/quote.price.doubleValue();
            if (complete) { noVig=implied/sum; fairOdds=1.0/noVig; }
            if (previous==null || !previous.open()) return;
            BigDecimal a=previous.price, b=quote.price, delta=b.subtract(a), hundred=BigDecimal.valueOf(100);
            change=delta.doubleValue(); magnitude=delta.abs().doubleValue();
            relativePct=hundred.multiply(delta).divide(a,MC).doubleValue();
            BigDecimal probabilityChange=BigDecimal.ONE.divide(b,MC).subtract(BigDecimal.ONE.divide(a,MC),MC);
            impliedChangePp=hundred.multiply(probabilityChange,MC).doubleValue();
        }

        String status() { return quote==null ? "missing" : quote.status; }
    }

    static List<Result> compare(List<Observation> rows, String match, String market, String side,
                                String cutoff, boolean strict) {
        List<String> outcomes=Observation.outcomes(market);
        if (!outcomes.contains(side)) throw new IllegalArgumentException("Invalid selection for market");
        Map<String,TreeMap<String,Map<String,Observation>>> books=new TreeMap<>(MarketMath::compareLabels);
        for (Observation row : rows) {
            if (!row.match.equals(match) || !row.market.equals(market) || row.observed.compareTo(row.kickoff)>=0) continue;
            int order=cutoff==null ? -1 : row.observed.compareTo(cutoff);
            if (order>0 || (strict && order==0)) continue;
            books.computeIfAbsent(row.book, k -> new TreeMap<>())
                 .computeIfAbsent(row.observed, k -> new LinkedHashMap<>()).put(row.side,row);
        }
        List<Result> results=new ArrayList<>();
        BigDecimal best=null;
        for (Map.Entry<String,TreeMap<String,Map<String,Observation>>> book : books.entrySet()) {
            Result result=new Result(book.getKey(),side,outcomes,book.getValue());
            results.add(result);
            if (result.quote!=null && result.quote.open() && (best==null || result.quote.price.compareTo(best)>0))
                best=result.quote.price;
        }
        for (Result r : results) r.best=r.quote!=null && r.quote.open() && r.quote.price.compareTo(best)==0;
        return results;
    }
}
