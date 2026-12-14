package org.dragonhydra.market;

import android.util.JsonReader;
import android.util.JsonToken;
import java.io.*;
import java.math.BigDecimal;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.regex.*;

/** market-observations/1 file vocabulary, with explicit mobile intake bounds. */
final class OddsImport {
    static final int MAX_BYTES = 2 * 1024 * 1024, MAX_ROWS = 5000;
    private static final Pattern CLOCK = Pattern.compile(
        "([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\\.([0-9]{1,6}))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])");
    private static final Pattern PRICE = Pattern.compile("[0-9]{1,6}(?:\\.[0-9]{1,8})?");
    final List<Map<String,String>> rows = new ArrayList<>();
    private final Map<String,List<String>> matches = new HashMap<>();
    private final Set<List<String>> keys = new HashSet<>();
    final String hash;
    final String format;
    static final List<String> COMPACT = Arrays.asList("bookmaker","market","selection","odds","timestamp");
    static final List<String> FIXTURE = Observation.FIELDS.subList(0,5);
    static final class NeedsFixture extends IOException { NeedsFixture() { super("Compact file needs fixture context"); } }
    private final Map<String,String> fixtureContext;
    private final boolean attestedOpen;
    private Boolean compactLayout;

    static byte[] read(InputStream input) throws IOException {
        if (input == null) throw new IOException("Cannot open selected file");
        try (InputStream stream = input; ByteArrayOutputStream bytes = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = stream.read(buf)) != -1) {
                if (bytes.size() + n > MAX_BYTES) throw new IOException("File exceeds the 2 MiB limit");
                bytes.write(buf, 0, n);
            }
            return bytes.toByteArray();
        }
    }

    OddsImport(byte[] raw) throws Exception {
        this(raw,null,false);
    }

    OddsImport(byte[] raw, Map<String,String> context, boolean attestedOpen) throws Exception {
        fixtureContext=context; this.attestedOpen=attestedOpen;
        if (raw.length > MAX_BYTES) throw new IOException("File exceeds the 2 MiB limit");
        String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(raw)).toString();
        if (text.startsWith("\uFEFF")) text = text.substring(1);
        StringBuilder digest = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(raw)) digest.append(String.format(Locale.ROOT,"%02x",b & 255));
        hash = digest.toString();
        format = text.trim().startsWith("[") || text.trim().startsWith("{") ? "JSON" : "CSV";
        if (format.equals("JSON")) json(text); else csv(text);
        if (rows.isEmpty()) throw new IOException("No observation records");
    }

    private IOException error(String reason) { return new IOException("Record " + (rows.size()+1) + " · " + reason); }

    private void json(String text) throws IOException {
        try (JsonReader r = new JsonReader(new StringReader(text))) {
            if (r.peek() != JsonToken.BEGIN_ARRAY) throw error("Expected an array of observations");
            r.beginArray();
            while (r.hasNext()) {
                if (r.peek() != JsonToken.BEGIN_OBJECT) throw error("Expected an observation object");
                Map<String,String> row = new HashMap<>();
                r.beginObject();
                while (r.hasNext()) {
                    String field = r.nextName();
                    if ((!Observation.FIELDS.contains(field) && !COMPACT.contains(field) && !field.equals("status")) || row.containsKey(field))
                        throw error("Unknown or duplicate field: " + field);
                    JsonToken type = r.peek();
                    if (type == JsonToken.NULL) { r.nextNull(); row.put(field, null); }
                    else if (type == JsonToken.STRING || ((field.equals("decimal_odds") || field.equals("odds")) && type == JsonToken.NUMBER))
                        row.put(field, r.nextString());
                    else throw error("Invalid value for " + field);
                }
                r.endObject();
                add(row);
            }
            r.endArray();
            if (r.peek() != JsonToken.END_DOCUMENT) throw error("Unexpected trailing JSON");
        }
    }

    private void csv(String text) throws IOException {
        List<String> header = null, cells = new ArrayList<>();
        StringBuilder cell = new StringBuilder();
        boolean quoted = false, closed = false;
        for (int i = 0; i <= text.length(); i++) {
            boolean end = i == text.length();
            char c = end ? '\n' : text.charAt(i);
            if (quoted) {
                if (end) throw error("Unterminated quoted CSV cell");
                if (c != '"') cell.append(c);
                else if (i+1 < text.length() && text.charAt(i+1) == '"') { cell.append('"'); i++; }
                else { quoted = false; closed = true; }
            } else if (c == ',' || c == '\n' || c == '\r') {
                if (end && cells.isEmpty() && cell.length()==0 && !closed) break;
                cells.add(cell.toString()); cell.setLength(0); closed = false;
                if (cells.size() > Observation.FIELDS.size()) throw error("Too many CSV fields");
                if (c == ',') continue;
                if (c == '\r' && i+1 < text.length() && text.charAt(i+1) == '\n') i++;
                if (header == null) {
                    if (new HashSet<>(cells).size()!=cells.size()) throw new IOException("Duplicate CSV column");
                    header = cells;
                } else {
                    if (cells.size()!=header.size()) throw error("CSV field count differs from header");
                    Map<String,String> row = new HashMap<>();
                    for (int j=0; j<header.size(); j++) row.put(header.get(j), cells.get(j));
                    add(row);
                }
                cells = new ArrayList<>();
            } else if (closed) throw error("Unexpected text after quoted CSV cell");
            else if (c == '"') {
                if (cell.length()!=0) throw error("Unexpected quote in CSV cell");
                quoted=true;
            } else cell.append(c);
        }
    }

    static String utc(String value) {
        Matcher m = CLOCK.matcher(value == null ? "" : value);
        if (!m.matches() || value.startsWith("0000")) throw new IllegalArgumentException("Expected timestamp with UTC offset");
        SimpleDateFormat fmt = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.ROOT);
        GregorianCalendar calendar = new GregorianCalendar(TimeZone.getTimeZone("UTC"), Locale.ROOT);
        calendar.setGregorianChange(new Date(Long.MIN_VALUE));
        fmt.setCalendar(calendar); fmt.setLenient(false);
        try {
            long ms = fmt.parse(m.group(1)).getTime();
            String zone = m.group(3);
            if (!zone.equals("Z")) {
                int minutes = Integer.parseInt(zone.substring(1,3))*60 + Integer.parseInt(zone.substring(4));
                ms -= (zone.charAt(0)=='+' ? 1L : -1L)*minutes*60000L;
            }
            calendar.setTimeInMillis(ms);
            if (calendar.get(Calendar.ERA)!=GregorianCalendar.AD || calendar.get(Calendar.YEAR)>9999)
                throw new IllegalArgumentException("UTC year out of range");
            String fraction = (m.group(2)==null ? "" : m.group(2)) + "000000";
            return fmt.format(new Date(ms)) + "." + fraction.substring(0,6) + "Z";
        } catch (java.text.ParseException e) { throw new IllegalArgumentException("Invalid calendar timestamp"); }
    }

    private void add(Map<String,String> row) throws IOException {
        if (rows.size() >= MAX_ROWS) throw error("Dataset exceeds 5000 records");
        boolean compact=row.containsKey("odds") || row.containsKey("timestamp");
        if (compactLayout!=null && compactLayout!=compact) throw error("Mixed observation layouts");
        compactLayout=compact;
        if (row.containsKey("status")) {
            if (row.containsKey("availability")) throw error("Use only one status column");
            row.put("availability",row.remove("status"));
        }
        if (compact) {
            if (!row.keySet().containsAll(COMPACT) || row.size()!=COMPACT.size()+(row.containsKey("availability")?1:0))
                throw error("Expected bookmaker, market, selection, odds, timestamp and optional status");
            if (fixtureContext==null) throw new NeedsFixture();
            row.putAll(fixtureContext);
            row.put("observed_utc",row.remove("timestamp")); row.put("quoted_utc",null);
            row.put("decimal_odds",row.remove("odds"));
        }
        String supplied=row.get("availability");
        boolean unspecified=supplied==null || supplied.isEmpty();
        if (unspecified) row.put("availability",compact && attestedOpen && row.get("decimal_odds")!=null &&
                                 !row.get("decimal_odds").isEmpty() ? "open" : "unreported");
        if (!row.keySet().containsAll(Observation.FIELDS)) throw error("Missing required column");
        if (row.size()!=Observation.FIELDS.size()) throw error("Unexpected observation column");
        for (String k : Observation.FIELDS) {
            if (k.equals("decimal_odds") || k.equals("quoted_utc")) continue;
            String v = row.get(k);
            if (v == null || v.isEmpty() || v.length()>300 || !v.equals(v.trim()) ||
                    v.codePoints().anyMatch(c -> Character.isISOControl(c) || Character.getType(c)==Character.FORMAT))
                throw error("Invalid or blank " + k);
        }
        try {
            if (!Observation.outcomes(row.get("market")).contains(row.get("selection"))) throw error("Unknown selection");
            for (String k : Arrays.asList("kickoff_utc", "quoted_utc", "observed_utc")) {
                String v = row.get(k);
                row.put(k, k.equals("quoted_utc") && (v == null || v.isEmpty()) ? null : utc(v));
            }
        } catch (IllegalArgumentException e) { throw error(e.getMessage()); }
        if (row.get("quoted_utc")!=null && row.get("quoted_utc").compareTo(row.get("observed_utc"))>0)
            throw error("Quote timestamp follows its observation");
        String price = row.get("decimal_odds"), status = row.get("availability");
        if (!Arrays.asList("open","unavailable","suspended","unreported").contains(status)) throw error("Unknown availability");
        if (price==null || price.isEmpty()) {
            if (status.equals("open")) throw error("Open selection requires decimal odds");
            row.put("decimal_odds", null);
        } else {
            if (status.equals("unavailable") || !PRICE.matcher(price).matches()) throw error("Invalid decimal odds or availability");
            BigDecimal d = new BigDecimal(price);
            if (d.compareTo(BigDecimal.ONE)<=0 || d.compareTo(BigDecimal.valueOf(100000))>0) throw error("Decimal odds outside (1, 100000]");
            row.put("decimal_odds", d.stripTrailingZeros().toPlainString());
        }
        List<String> fixture = Arrays.asList(row.get("competition"),row.get("home"),row.get("away"),row.get("kickoff_utc"));
        List<String> previous = matches.put(row.get("match_id"), fixture);
        if (row.get("home").equals(row.get("away")) || (previous!=null && !previous.equals(fixture))) throw error("Conflicting fixture identity");
        if (!keys.add(Arrays.asList(row.get("match_id"),row.get("bookmaker"),row.get("market"),row.get("observed_utc"),row.get("selection"))))
            throw error("Duplicate selection in bookmaker snapshot");
        rows.add(row);
    }
}
