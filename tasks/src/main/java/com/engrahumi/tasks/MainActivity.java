package com.engrahumi.tasks;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    private static final int REQ_NOTIFY = 7;
    private WebView webView;
    private boolean askedFromButton;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        webView = new WebView(this);
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);   // tasks are saved in localStorage
        s.setAllowFileAccess(true);
        webView.setWebViewClient(new WebViewClient());
        webView.setBackgroundColor(0xFFF4F6FB);
        webView.addJavascriptInterface(new Bridge(), "Android");
        setContentView(webView);
        webView.loadUrl("file:///android_asset/index.html");
        if (needsPermission()) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFY);
    }

    private boolean needsPermission() {
        return Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED;
    }

    private void openNotificationSettings() {
        Intent i;
        if (Build.VERSION.SDK_INT >= 26) {
            i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                    .putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName());
        } else {
            i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()));
        }
        try { startActivity(i); } catch (Exception ignored) { }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        super.onRequestPermissionsResult(code, perms, results);
        if (code != REQ_NOTIFY) return;
        boolean denied = results.length == 0 || results[0] != PackageManager.PERMISSION_GRANTED;
        // Asked from the in-app button but Android won't show the dialog any more: open settings instead.
        if (denied && askedFromButton && Build.VERSION.SDK_INT >= 33
                && !shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)) {
            openNotificationSettings();
        }
        askedFromButton = false;
        refreshPage();
    }

    private void refreshPage() {
        webView.evaluateJavascript("window.onNativeResume && onNativeResume()", null);
    }

    /** Methods callable from the page as window.Android.* */
    private class Bridge {
        @JavascriptInterface
        public void syncReminders(String json) {
            Reminders.sync(getApplicationContext(), json);
        }

        @JavascriptInterface
        public boolean notificationsEnabled() {
            return !needsPermission() && Reminders.enabled(getApplicationContext());
        }

        @JavascriptInterface
        public void enableNotifications() {
            runOnUiThread(() -> {
                if (needsPermission()) {
                    askedFromButton = true;
                    requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFY);
                } else {
                    openNotificationSettings();
                }
            });
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        // Let the page close an open sheet / go back first; exit only when nothing is open.
        webView.evaluateJavascript("window.handleBack ? handleBack() : false", value -> {
            if (!"true".equals(value)) MainActivity.super.onBackPressed();
        });
    }

    @Override
    protected void onPause() {
        super.onPause();
        webView.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
        refreshPage();   // e.g. coming back from notification settings
    }
}
