package org.dragonhydra.market;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.*;

/** Private immutable file editions. Re-importing identical bytes returns the existing edition. */
final class MarketStore extends SQLiteOpenHelper {
    MarketStore(Context context) { super(context, "market-workspace.sqlite", null, 1); }
    @Override public void onConfigure(SQLiteDatabase db) { db.setForeignKeyConstraintsEnabled(true); }
    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE editions(id TEXT PRIMARY KEY, hash TEXT NOT NULL, label TEXT NOT NULL, kind TEXT NOT NULL, "
                + "mapping TEXT NOT NULL, format TEXT NOT NULL, body BLOB NOT NULL)");
        db.execSQL("CREATE TABLE observations(edition TEXT NOT NULL REFERENCES editions(id), record INTEGER NOT NULL,"
                + android.text.TextUtils.join(" TEXT,", Observation.FIELDS) + " TEXT, PRIMARY KEY(edition,record))");
        db.execSQL("CREATE TABLE history(recipe TEXT PRIMARY KEY, title TEXT NOT NULL)");
    }
    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        throw new IllegalStateException("Unsupported workspace database version");
    }

    static final class Edition {
        final String id, hash, name, kind, mapping;
        Edition(String id, String hash, String name, String kind, String mapping) {
            this.id=id; this.hash=hash; this.name=name; this.kind=kind; this.mapping=mapping;
        }
        @Override public String toString() { return name + " · " + id.substring(0,8); }
    }

    String ingest(byte[] bytes, String name, String kind, Map<String,String> context, boolean attestedOpen, String parent) throws Exception {
        OddsImport source = new OddsImport(bytes,context,attestedOpen);
        org.json.JSONArray mapping = new org.json.JSONArray().put("android-import/1").put(kind).put(parent);
        if (context!=null) {
            for (String k:OddsImport.FIXTURE) mapping.put(context.get(k));
            mapping.put(attestedOpen);
        }
        String descriptor=mapping.toString();
        StringBuilder key=new StringBuilder();
        for (byte b : java.security.MessageDigest.getInstance("SHA-256").digest(
                (source.hash+descriptor).getBytes(java.nio.charset.StandardCharsets.UTF_8)))
            key.append(String.format(Locale.ROOT,"%02x",b & 255));
        String id=key.toString();
        SQLiteDatabase db = getWritableDatabase();
        db.beginTransaction();
        try {
            try (Cursor c = db.rawQuery("SELECT 1 FROM editions WHERE id=?", new String[]{id})) {
                if (c.moveToFirst()) { db.setTransactionSuccessful(); return id; }
            }
            ContentValues file = new ContentValues();
            file.put("id",id); file.put("hash",source.hash); file.put("label",name); file.put("kind",kind); file.put("mapping",descriptor);
            file.put("format",source.format); file.put("body",bytes);
            db.insertOrThrow("editions",null,file);
            int n=0;
            for (Map<String,String> row : source.rows) {
                ContentValues entry = new ContentValues();
                entry.put("edition",id); entry.put("record",++n);
                for (String k : Observation.FIELDS) entry.put(k,row.get(k));
                db.insertOrThrow("observations",null,entry);
            }
            db.setTransactionSuccessful();
            return id;
        } finally { db.endTransaction(); }
    }

    List<Edition> editions() {
        List<Edition> out = new ArrayList<>();
        try (Cursor c = getReadableDatabase().rawQuery("SELECT id,hash,label,kind,mapping FROM editions ORDER BY rowid",null)) {
            while (c.moveToNext()) out.add(new Edition(c.getString(0), c.getString(1), c.getString(2),c.getString(3),c.getString(4)));
        }
        return out;
    }

    List<Observation> rows(String hash) {
        List<Observation> out = new ArrayList<>();
        try (Cursor c = getReadableDatabase().rawQuery("SELECT * FROM observations WHERE edition=? ORDER BY record",new String[]{hash})) {
            while (c.moveToNext()) {
                Map<String,String> row = new HashMap<>();
                for (String k : Observation.FIELDS) row.put(k,c.getString(c.getColumnIndexOrThrow(k)));
                out.add(new Observation(c.getInt(c.getColumnIndexOrThrow("record")),row));
            }
        }
        return out;
    }

    void saveHistory(String recipe, String title) {
        ContentValues v=new ContentValues(); v.put("recipe",recipe); v.put("title",title);
        getWritableDatabase().insertWithOnConflict("history",null,v,SQLiteDatabase.CONFLICT_IGNORE);
    }

    Map<String,String> history(String query) {
        Map<String,String> result=new LinkedHashMap<>();
        try (Cursor c=getReadableDatabase().rawQuery("SELECT recipe,title FROM history WHERE instr(lower(title),lower(?))>0 "
                +"ORDER BY rowid DESC LIMIT 100",new String[]{query})) {
            while (c.moveToNext()) result.put(c.getString(0),c.getString(1));
        }
        return result;
    }
}
