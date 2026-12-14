package org.dragonhydra.market;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

final class Observation {
    static final List<String> FIELDS = Arrays.asList("match_id", "competition", "home", "away", "kickoff_utc",
            "bookmaker", "market", "selection", "quoted_utc", "observed_utc", "availability", "decimal_odds");
    final int record;
    final String match, league, home, away, kickoff, book, market, side, quoted, observed, status;
    final BigDecimal price;

    Observation(int record, Map<String, String> row) {
        this.record = record;
        match = row.get("match_id");
        league = row.get("competition");
        home = row.get("home");
        away = row.get("away");
        kickoff = row.get("kickoff_utc");
        book = row.get("bookmaker");
        market = row.get("market");
        side = row.get("selection");
        observed = row.get("observed_utc");
        quoted = row.get("quoted_utc");
        status = row.get("availability");
        price = row.get("decimal_odds") == null ? null : new BigDecimal(row.get("decimal_odds"));
    }

    boolean open() { return status.equals("open"); }

    static List<String> outcomes(String market) {
        switch (market) {
            case "ft_1x2": return Arrays.asList("Home", "Draw", "Away");
            case "ft_ou_2.5": return Arrays.asList("Over", "Under");
            case "ft_btts": return Arrays.asList("Yes", "No");
            default: throw new IllegalArgumentException("Unknown market: " + market);
        }
    }
}
