package org.dragonhydra.market;

import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.LinearLayout;
import android.widget.Spinner;

public final class MarketActivity extends Activity {
    private static final String[] TITLES = {"Market day", "Early bookmaker comparison", "Harbour–Vale scenario"};
    private static final String[] REPORTS = {"overview.html", "early.html", "scenario.html"};

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setOnApplyWindowInsetsListener((view, insets) -> {
            view.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                            insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets;
        });
        Spinner reports = new Spinner(this);
        reports.setContentDescription("Select offline market report");
        reports.setAdapter(new ArrayAdapter<String>(this, android.R.layout.simple_spinner_dropdown_item, TITLES));
        layout.addView(reports);
        WebView browser = new WebView(this);
        WebSettings settings = browser.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(true);
        settings.setJavaScriptEnabled(true);
        layout.addView(browser, new LinearLayout.LayoutParams(-1, 0, 1));
        reports.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            public void onItemSelected(AdapterView<?> parent, View view, int index, long id) {
                browser.loadUrl("file:///android_asset/" + REPORTS[index]);
            }
            public void onNothingSelected(AdapterView<?> parent) {}
        });
        setContentView(layout);
    }
}
