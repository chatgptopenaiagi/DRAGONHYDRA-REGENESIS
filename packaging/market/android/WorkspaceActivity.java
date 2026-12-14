package org.dragonhydra.market;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.view.*;
import android.webkit.WebView;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Consumer;

public final class WorkspaceActivity extends Activity {
    private static final int PICK=30, WRITE=31;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private MarketStore db;
    private LinearLayout controls;
    private TextView message;
    private Button tabSwitch;
    private WebView view;
    private List<MarketStore.Edition> editions=Collections.emptyList();
    private List<Observation> rows=Collections.emptyList();
    private MarketStore.Edition current;
    private MarketReport report;
    private String match="",market="ft_1x2",side="Home",cutoff=null,pendingFile;
    private boolean strict=false, listing=false;
    private int page, request;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        setTitle(R.string.app);
        db=new MarketStore(getApplicationContext());
        if (state!=null) {
            match=state.getString("match",""); market=state.getString("market","ft_1x2"); side=state.getString("side","Home");
            cutoff=state.getString("cutoff"); strict=state.getBoolean("strict"); listing=state.getBoolean("listing");
            pendingFile=state.getString("pending");
        }
        LinearLayout root=column();
        root.setOnApplyWindowInsetsListener((v,insets)->{
            v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),
                         insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom()); return insets;
        });
        LinearLayout toolbar=line(root);
        button(toolbar,R.string.imp,v->pick());
        button(toolbar,R.string.exp,v->chooseExport());
        tabSwitch=button(toolbar,R.string.observations,v->{listing=!listing; page=0; render();});
        message=new TextView(this); root.addView(message);
        controls=column(); root.addView(controls);
        view=new WebView(this);
        view.getSettings().setJavaScriptEnabled(false); view.getSettings().setBlockNetworkLoads(true);
        view.getSettings().setAllowFileAccess(false); view.getSettings().setAllowContentAccess(false);
        root.addView(view,new LinearLayout.LayoutParams(-1,0,1));
        setContentView(root);
        load(getPreferences(0).getString("edition",null),null,null,null,false,null);
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        state.putString("match",match); state.putString("market",market); state.putString("side",side);
        state.putString("cutoff",cutoff); state.putBoolean("strict",strict); state.putBoolean("listing",listing);
        state.putString("pending",pendingFile);
    }

    @Override protected void onDestroy() {
        request++; worker.execute(()->db.close()); worker.shutdown(); super.onDestroy();
    }

    private void note(String text) { message.setText(text); }
    private void fail(Exception ex) {
        String s=ex.getMessage(); note("File or workspace error · "+(s==null?ex.getClass().getSimpleName():s));
    }
    private LinearLayout column() { LinearLayout l=new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); return l; }
    private LinearLayout line(LinearLayout parent) { LinearLayout l=new LinearLayout(this); parent.addView(l); return l; }
    private Button button(LinearLayout l,int label,View.OnClickListener action) {
        Button b=new Button(this); b.setText(label); b.setAllCaps(false); b.setOnClickListener(action);
        l.addView(b,new LinearLayout.LayoutParams(0,-2,1)); return b;
    }

    private <T> void spinner(LinearLayout parent,int label,List<T> values,List<String> names,T selected,Consumer<T> action) {
        Spinner s=new Spinner(this); s.setContentDescription(getString(label)); s.setPrompt(getString(label));
        ArrayAdapter<String> a=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,names);
        a.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        s.setAdapter(a); s.setSelection(Math.max(0,values.indexOf(selected)));
        s.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> v) {}
            public void onItemSelected(AdapterView<?> v,View row,int pos,long id) {
                if (s.isAttachedToWindow() && !Objects.equals(values.get(pos),selected)) action.accept(values.get(pos));
            }
        });
        parent.addView(s,new LinearLayout.LayoutParams(0,-2,1));
    }

    private void load(String wanted, byte[] input, String name, Map<String,String> fixture, boolean attest, String parent) {
        int ticket=++request;
        note(getString(R.string.loading));
        worker.execute(()->{
            try {
                String key=wanted;
                if (input!=null) key=db.ingest(input,name,parent==null?"User import":"Exploratory scenario",fixture,attest,parent);
                List<MarketStore.Edition> all=db.editions();
                if (all.isEmpty()) {
                    db.ingest(OddsImport.read(getAssets().open("market-day.csv")),"Synthetic market day","Synthetic",null,false,null);
                    all=db.editions();
                }
                MarketStore.Edition selection=all.get(0);
                for (MarketStore.Edition e:all) if (e.id.equals(key)) selection=e;
                List<Observation> found=db.rows(selection.id);
                final List<MarketStore.Edition> loaded=all;
                final MarketStore.Edition chosen=selection;
                runOnUiThread(()->{
                    if (ticket!=request || isDestroyed()) return;
                    editions=loaded; current=chosen; rows=found; page=0;
                    getPreferences(0).edit().putString("edition",chosen.id).apply();
                    note(chosen.kind+" · "+found.size()+" observations"); render();
                });
            } catch (OddsImport.NeedsFixture missing) {
                runOnUiThread(()->{ if (ticket==request && !isDestroyed()) { note(missing.getMessage()); compact(input,name); } });
            } catch (Exception ex) { runOnUiThread(()->{ if (ticket==request && !isDestroyed()) fail(ex); }); }
        });
    }

    private void pick() {
        Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
            .putExtra(Intent.EXTRA_LOCAL_ONLY,true);
        startActivityForResult(pick,PICK);
    }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        Uri uri=data==null?null:data.getData();
        if (code==WRITE) {
            String saved=pendingFile; pendingFile=null;
            if (saved==null) return;
            File source=new File(getCacheDir(),saved);
            if (result!=RESULT_OK || uri==null) { source.delete(); return; }
            worker.execute(()->{
                try (FileInputStream in=new FileInputStream(source); OutputStream out=getContentResolver().openOutputStream(uri,"wt")) {
                    if (out==null) throw new IOException("Cannot open export destination");
                    byte[] buf=new byte[8192]; int n; while ((n=in.read(buf))!=-1) out.write(buf,0,n);
                } catch (Exception e) { runOnUiThread(()->fail(e)); return; }
                finally { source.delete(); }
                runOnUiThread(()->note(getString(R.string.saved)));
            });
        } else if (code==PICK && result==RESULT_OK && uri!=null) {
            worker.execute(()->{
                try {
                    String label="Imported file";
                    try (Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)) {
                        if (c!=null && c.moveToFirst() && !c.isNull(0)) label=c.getString(0);
                    }
                    final String name=label;
                    byte[] body=OddsImport.read(getContentResolver().openInputStream(uri));
                    runOnUiThread(()->{if (!isDestroyed()) load(null,body,name,null,false,null);});
                } catch (Exception ex) {runOnUiThread(()->fail(ex));}
            });
        }
    }

    private void render() {
        if (current==null || rows.isEmpty()) return;
        controls.removeAllViews();
        List<String> names=new ArrayList<>();
        for (MarketStore.Edition e:editions) names.add(e.toString());
        spinner(line(controls),R.string.edition,editions,names,current,e->{cutoff=null; load(e.id,null,null,null,false,null);});
        Map<String,Observation> matches=new LinkedHashMap<>();
        for (Observation r:rows) matches.putIfAbsent(r.match,r);
        if (!matches.containsKey(match)) match=matches.keySet().iterator().next();
        Observation selected=matches.get(match);
        Set<String> markets=new LinkedHashSet<>();
        for (Observation r:rows) if (r.match.equals(match)) markets.add(r.market);
        if (!markets.contains(market)) market=markets.iterator().next();
        List<String> sides=Observation.outcomes(market);
        if (!sides.contains(side)) side=sides.get(0);
        Set<String> times=new TreeSet<>(Collections.reverseOrder());
        for (Observation r:rows) if (r.match.equals(match) && r.market.equals(market) && r.observed.compareTo(r.kickoff)<0) times.add(r.observed);
        if (!times.contains(cutoff==null?"":cutoff)) cutoff=null;
        report=new MarketReport(current,rows,selected,market,side,cutoff,strict);
        if (!listing) {
            List<String> labels=new ArrayList<>();
            for (Observation r:matches.values()) labels.add(r.home+" vs "+r.away+" · "+r.match);
            spinner(line(controls),R.string.match,new ArrayList<>(matches.keySet()),labels,match,v->{match=v;cutoff=null;page=0;render();});
            LinearLayout pair=line(controls);
            spinner(pair,R.string.market,new ArrayList<>(markets),new ArrayList<>(markets),market,v->{market=v;cutoff=null;page=0;render();});
            spinner(pair,R.string.selection,sides,sides,side,v->{side=v;page=0;render();});
            List<String> values=new ArrayList<>(); values.add(null); values.addAll(times);
            List<String> clocks=new ArrayList<>(values); clocks.set(0,getString(R.string.latest));
            spinner(line(controls),R.string.cutoff,values,clocks,cutoff,v->{cutoff=v;page=0;render();});
        }
        int pages=listing?(rows.size()+24)/25:Math.max(1,(report.books.size()+5)/6);
        page=Math.min(page,pages-1);
        if (pages>1) {
            LinearLayout nav=line(controls);
            button(nav,R.string.back,v->{page--;render();}).setEnabled(page>0);
            TextView counter=new TextView(this); counter.setText((page+1)+" / "+pages); nav.addView(counter);
            button(nav,R.string.next,v->{page++;render();}).setEnabled(page+1<pages);
        }
        tabSwitch.setText(listing?R.string.compare:R.string.observations);
        String body=listing?WorkspaceHtml.observations(rows,page,current):WorkspaceHtml.comparison(report,rows,page);
        view.getSettings().setTextZoom((int)(100*getResources().getConfiguration().fontScale*(pref("large")?1.3:1)));
        view.loadDataWithBaseURL(null,WorkspaceHtml.page(body,pref("contrast")),"text/html","UTF-8",null);
        invalidateOptionsMenu();
    }

    private boolean pref(String key) {return getPreferences(0).getBoolean(key,false);}
    private void toggle(String key) {getPreferences(0).edit().putBoolean(key,!pref(key)).apply(); render();}
    @Override public boolean onCreateOptionsMenu(Menu menu) {
        int[] actions={R.string.scenario,R.string.save,R.string.history,R.string.strict,R.string.larger,R.string.contrast,R.string.reports};
        for (int id:actions) menu.add(0,id,0,id);
        return true;
    }
    @Override public boolean onPrepareOptionsMenu(Menu menu) {
        menu.findItem(R.string.strict).setCheckable(true).setChecked(strict).setEnabled(cutoff!=null);
        menu.findItem(R.string.larger).setCheckable(true).setChecked(pref("large"));
        menu.findItem(R.string.contrast).setCheckable(true).setChecked(pref("contrast"));
        return super.onPrepareOptionsMenu(menu);
    }
    @Override public boolean onOptionsItemSelected(MenuItem item) {
        int id=item.getItemId();
        if (id==R.string.reports) startActivity(new Intent(this,MarketActivity.class));
        else if (id==R.string.larger) toggle("large");
        else if (id==R.string.contrast) toggle("contrast");
        else if (report==null) return false;
        else if (id==R.string.strict) {strict=!strict;page=0;render();}
        else if (id==R.string.scenario) scenario();
        else if (id==R.string.save) saveHistory();
        else if (id==R.string.history) history();
        else return super.onOptionsItemSelected(item);
        return true;
    }

    private void chooseExport() {
        if (report==null) return;
        final MarketReport captured=report;
        new AlertDialog.Builder(this).setTitle(R.string.exporttitle).setItems(new String[]{"JSON","CSV"},(d,i)->{
            String ext=i==0?"json":"csv";
            worker.execute(()->{
                try {
                    File file=File.createTempFile("comparison-","."+ext,getCacheDir());
                    try (OutputStream out=new FileOutputStream(file)) {
                        String contents=i==0?captured.json().toString(2):captured.csv();
                        out.write(contents.getBytes(StandardCharsets.UTF_8));
                    }
                    runOnUiThread(()->{
                        if (isDestroyed()) {file.delete();return;}
                        pendingFile=file.getName();
                        Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                            .setType(i==0?"application/json":"text/csv").putExtra(Intent.EXTRA_LOCAL_ONLY,true)
                            .putExtra(Intent.EXTRA_TITLE,"market-comparison."+ext);
                        startActivityForResult(save,WRITE);
                    });
                } catch(Exception ex){runOnUiThread(()->fail(ex));}
            });
        }).show();
    }

    private EditText field(LinearLayout form,String label,String value) {
        TextView title=new TextView(this);title.setText(label); form.addView(title);
        EditText edit=new EditText(this); edit.setSingleLine(true); edit.setContentDescription(label);
        if (value!=null) edit.setText(value);
        form.addView(edit);return edit;
    }
    private void form(int title,LinearLayout content,Runnable apply) {
        ScrollView scroll=new ScrollView(this); scroll.addView(content);
        new AlertDialog.Builder(this).setTitle(title).setView(scroll).setNegativeButton(R.string.cancel,null)
            .setPositiveButton(R.string.apply,(dialog,which)->apply.run()).show();
    }
    private void compact(byte[] raw,String name) {
        LinearLayout form=column(); Map<String,EditText> fields=new LinkedHashMap<>();
        for (String k:OddsImport.FIXTURE) fields.put(k,field(form,k,null));
        CheckBox attest=new CheckBox(this);attest.setText(R.string.attest);form.addView(attest);
        form(R.string.fixture,form,()->{
            Map<String,String> ctx=new HashMap<>();
            for (String k:fields.keySet()) ctx.put(k,fields.get(k).getText().toString());
            load(null,raw,name,ctx,attest.isChecked(),null);
        });
    }

    private void scenario() {
        LinearLayout form=column();
        TextView info=new TextView(this); info.setText("Exploratory copy · "+match+" · "+market+" · "+side);form.addView(info);
        EditText name=field(form,"Scenario name",null), book=field(form,"Bookmaker",null),
            time=field(form,"Observed UTC (with offset)",null), price=field(form,"Decimal odds",null);
        Spinner status=new Spinner(this);
        status.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"open","suspended","unavailable","unreported"}));
        form.addView(status);
        form(R.string.scenario,form,()->{
            try {
                String title=name.getText().toString().trim(); if (title.isEmpty()) throw new IllegalArgumentException("Enter a scenario name");
                String when=OddsImport.utc(time.getText().toString()), bookmaker=book.getText().toString();
                org.json.JSONArray data=new JSONArray();
                for (Observation r:rows) {
                    if (r.match.equals(match) && r.market.equals(market) && r.side.equals(side) &&
                        r.book.equals(bookmaker) && r.observed.equals(when)) continue;
                    data.put(sourceRow(r,r.book,r.side,r.market,r.observed,r.quoted,r.status,r.price==null?null:r.price.toPlainString()));
                }
                data.put(sourceRow(report.fixture,bookmaker,side,market,when,null,status.getSelectedItem().toString(),price.getText().toString()));
                cutoff=null;
                load(null,data.toString().getBytes(StandardCharsets.UTF_8),title,null,false,current.id);
            } catch(Exception e) {fail(e);}
        });
    }
    private static JSONObject sourceRow(Observation r,String book,String side,String market,String when,String quoted,String status,String price) throws JSONException {
        return new JSONObject().put("match_id",r.match).put("competition",r.league).put("home",r.home).put("away",r.away)
            .put("kickoff_utc",r.kickoff).put("bookmaker",book).put("market",market).put("selection",side)
            .put("observed_utc",when).put("quoted_utc",MarketReport.nullable(quoted)).put("availability",status)
            .put("decimal_odds",MarketReport.nullable(price));
    }
    private void saveHistory() {
        JSONArray recipe=new JSONArray().put(current.id).put(match).put(market).put(side).put(cutoff).put(strict).put(MarketMath.VERSION);
        db.saveHistory(recipe.toString(),current.name+" · "+match+" · "+market+" · "+side+" · "+(cutoff==null?"pre-kickoff":cutoff));
        note(getString(R.string.saved));
    }
    private void history() {
        EditText search=new EditText(this); search.setSingleLine(true); search.setHint(R.string.search);
        new AlertDialog.Builder(this).setTitle(R.string.history).setView(search).setPositiveButton(R.string.search,(d,i)->{
            Map<String,String> hits=db.history(search.getText().toString());
            if (hits.isEmpty()) {note(getString(R.string.none));return;}
            List<String> recipes=new ArrayList<>(hits.keySet());
            new AlertDialog.Builder(this).setTitle(R.string.history).setItems(hits.values().toArray(new String[0]),(d2,index)->{
                try {
                    JSONArray r=new JSONArray(recipes.get(index));
                    if (!MarketMath.VERSION.equals(r.getString(6))) throw new IllegalArgumentException("Different instrument version");
                    match=r.getString(1);market=r.getString(2);side=r.getString(3);cutoff=r.isNull(4)?null:r.getString(4);
                    strict=r.getBoolean(5);listing=false;load(r.getString(0),null,null,null,false,null);
                } catch(Exception e){fail(e);}
            }).show();
        }).setNegativeButton(R.string.cancel,null).show();
    }
}
