package com.homenas.app;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * Home NAS for Android: remembers your NAS address and shows the NAS inside the app,
 * with uploads from the gallery, downloads to the phone and a working back button.
 */
public class MainActivity extends Activity {
    private static final int PICK_FILES = 1;
    private static final int BLUE = 0xFF2563EB;

    private SharedPreferences prefs;
    private WebView web;
    private ValueCallback<Uri[]> pendingPick;
    private String base;  // e.g. http://192.168.1.50:8080

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(BLUE);
        prefs = getSharedPreferences("nas", MODE_PRIVATE);
        base = prefs.getString("url", null);
        if (base == null) showSetup(null); else openNas();
    }

    // ---------------------------------------------------------------- first-run setup

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private TextView text(String s, int sp, boolean bold, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private Button button(String label, boolean primary) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTextSize(16);
        b.setTextColor(primary ? Color.WHITE : BLUE);
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(dp(12));
        bg.setColor(primary ? BLUE : Color.WHITE);
        if (!primary) bg.setStroke(dp(1), 0xFFD0D7E2);
        b.setBackground(bg);
        return b;
    }

    private LinearLayout page() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(28), dp(56), dp(28), dp(28));
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.mipmap.ic_launcher);
        box.addView(logo, new LinearLayout.LayoutParams(dp(64), dp(64)));
        return box;
    }

    private void show(LinearLayout box) {
        web = null;
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(0xFFF5F7FB);
        sv.addView(box);
        setContentView(sv);
    }

    private static LinearLayout.LayoutParams gap(int top) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = top;
        return lp;
    }

    private void showSetup(String error) {
        LinearLayout box = page();
        box.addView(text("Home NAS", 28, true, 0xFF1B2230), gap(dp(18)));
        box.addView(text("Type your NAS address. You'll find it in the NAS under Settings ➜ Connect from other devices.\n\n"
                + "Your phone must be on the home Wi-Fi.", 15, false, 0xFF667085), gap(dp(8)));

        EditText addr = new EditText(this);
        addr.setHint("192.168.1.50:8080");
        addr.setSingleLine(true);
        addr.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        addr.setImeOptions(EditorInfo.IME_ACTION_GO);
        if (base != null) addr.setText(base.replaceFirst("^https?://", ""));
        box.addView(addr, gap(dp(22)));

        TextView msg = text(error == null ? "" : error, 14, false, 0xFFD92D20);
        Button go = button("Connect", true);
        View.OnClickListener connect = v -> {
            String url = normalize(addr.getText().toString());
            if (url.equals("http://")) { msg.setText("Type the address first"); return; }
            msg.setTextColor(0xFF667085);
            msg.setText("Checking " + url + " …");
            go.setEnabled(false);
            new Thread(() -> {
                String name = probe(url);  // network must stay off the main thread
                runOnUiThread(() -> {
                    go.setEnabled(true);
                    if (name != null) {
                        prefs.edit().putString("url", url).apply();
                        base = url;
                        openNas();
                    } else {
                        msg.setTextColor(0xFFD92D20);
                        msg.setText("Can't reach a Home NAS at " + url + ".\nCheck the address, and that you're on the home Wi-Fi.");
                    }
                });
            }).start();
        };
        go.setOnClickListener(connect);
        addr.setOnEditorActionListener((v, id, e) -> { connect.onClick(v); return true; });
        box.addView(go, gap(dp(16)));
        box.addView(msg, gap(dp(14)));
        show(box);
    }

    static String normalize(String s) {
        s = s.trim();
        if (!s.matches("(?i)^https?://.*")) s = "http://" + s;
        while (s.endsWith("/")) s = s.substring(0, s.length() - 1);
        return s;
    }

    /** Returns the NAS name if a Home NAS answers at this address, otherwise null. */
    static String probe(String url) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(url + "/api/info").openConnection();
            c.setConnectTimeout(4000);
            c.setReadTimeout(4000);
            if (c.getResponseCode() != 200) return null;
            InputStream in = c.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
            JSONObject j = new JSONObject(new String(out.toByteArray(), StandardCharsets.UTF_8));
            return j.has("site_name") ? j.getString("site_name") : null;
        } catch (Exception e) {
            return null;
        }
    }

    private void showOffline() {
        LinearLayout box = page();
        box.addView(text("Can't reach Home NAS", 24, true, 0xFF1B2230), gap(dp(18)));
        box.addView(text("Make sure your phone is on the home Wi-Fi and the NAS is switched on.\n\n" + base,
                15, false, 0xFF667085), gap(dp(8)));
        Button again = button("Try again", true);
        again.setOnClickListener(v -> openNas());
        Button change = button("Change address", false);
        change.setOnClickListener(v -> showSetup(null));
        box.addView(again, gap(dp(24)));
        box.addView(change, gap(dp(12)));
        show(box);
    }

    // ---------------------------------------------------------------- the NAS itself

    /** Lets the NAS page (Settings) offer "Change NAS address" inside the app. Only our NAS is ever loaded. */
    public class Bridge {
        @JavascriptInterface
        public void changeAddress() {
            runOnUiThread(() -> showSetup(null));
        }
    }

    private void openNas() {
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setUserAgentString(s.getUserAgentString() + " HomeNASApp/1");
        CookieManager.getInstance().setAcceptCookie(true);
        web.addJavascriptInterface(new Bridge(), "HomeNASApp");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                String u = req.getUrl().toString();
                if (u.startsWith(base + "/") || u.equals(base)) return false;  // the NAS stays in the app
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, req.getUrl()));  // anything else opens the browser
                } catch (ActivityNotFoundException ignored) {
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError err) {
                if (req.isForMainFrame()) showOffline();
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (pendingPick != null) pendingPick.onReceiveValue(null);
                pendingPick = cb;
                Intent i = p.createIntent();
                if (p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                try {
                    startActivityForResult(i, PICK_FILES);
                } catch (ActivityNotFoundException e) {
                    pendingPick = null;
                    return false;
                }
                return true;
            }
        });

        // downloads (files and folder zips) go to the phone's Downloads folder, signed in with the app's session
        web.setDownloadListener((url, userAgent, disposition, mime, length) -> {
            String name = URLUtil.guessFileName(url, disposition, mime);
            DownloadManager.Request r = new DownloadManager.Request(Uri.parse(url));
            String cookie = CookieManager.getInstance().getCookie(url);
            if (cookie != null) r.addRequestHeader("Cookie", cookie);
            r.addRequestHeader("User-Agent", userAgent);
            r.setTitle(name);
            r.setMimeType(mime);
            r.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            r.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
            ((DownloadManager) getSystemService(DOWNLOAD_SERVICE)).enqueue(r);
            Toast.makeText(this, "Downloading " + name, Toast.LENGTH_SHORT).show();
        });

        setContentView(web);
        web.loadUrl(base + "/");
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        if (request != PICK_FILES || pendingPick == null) {
            super.onActivityResult(request, result, data);
            return;
        }
        Uri[] picked = null;
        if (result == RESULT_OK && data != null) {
            ClipData many = data.getClipData();
            if (many != null) {
                picked = new Uri[many.getItemCount()];
                for (int i = 0; i < picked.length; i++) picked[i] = many.getItemAt(i).getUri();
            } else if (data.getData() != null) {
                picked = new Uri[]{data.getData()};
            }
        }
        pendingPick.onReceiveValue(picked);
        pendingPick = null;
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web == null) {
            super.onBackPressed();
            return;
        }
        // the NAS page handles back itself (close preview, go up a folder…); if it has nothing to do, leave the app
        web.evaluateJavascript("window.nasBack ? nasBack() : false", result -> {
            if (!"true".equals(result)) finish();
        });
    }
}
