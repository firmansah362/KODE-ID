package id.kodeid.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebSettings;
import android.webkit.WebChromeClient;
import android.webkit.JsPromptResult;
import android.webkit.JavascriptInterface;
import android.widget.EditText;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

public class MainActivity extends Activity {

    private WebView webView;
    private Python python;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(this));
        }

        python = Python.getInstance();

        webView = new WebView(this);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);

        webView.setWebViewClient(new WebViewClient());

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onJsPrompt(
                WebView view,
                String url,
                String message,
                String defaultValue,
                JsPromptResult result
            ) {
                EditText input = new EditText(MainActivity.this);
                input.setSingleLine(true);

                if (defaultValue != null) {
                    input.setText(defaultValue);
                }

                new AlertDialog.Builder(MainActivity.this)
                    .setTitle("KodeID")
                    .setMessage(message)
                    .setView(input)
                    .setPositiveButton("OK", (dialog, which) -> {
                        result.confirm(input.getText().toString());
                    })
                    .setNegativeButton("Batal", (dialog, which) -> {
                        result.cancel();
                    })
                    .setOnCancelListener(dialog -> result.cancel())
                    .show();

                return true;
            }
        });

        webView.addJavascriptInterface(
            new Penghubung(),
            "KodeID"
        );

        setContentView(webView);
        webView.loadUrl("file:///android_asset/index.html");
    }

    public class Penghubung {

        @JavascriptInterface
        public String jalankan(String kode, String jawaban) {
            try {
                return python
                    .getModule("bridge")
                    .callAttr("jalankan_kode", kode, jawaban)
                    .toString();

            } catch (Exception error) {
                return "Kesalahan Android: " + error.getMessage();
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
