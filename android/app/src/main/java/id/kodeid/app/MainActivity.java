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
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceError;
import android.widget.EditText;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

public class MainActivity extends Activity {

    private WebView webView;
    private Python python;
    private boolean fallbackStarted = false;

    private static final String SERVER =
        "https://firmansah362.github.io/KODE-ID/";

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

        webView.setWebViewClient(new WebViewClient() {

            @Override
            public void onReceivedError(
                WebView view,
                WebResourceRequest request,
                WebResourceError error
            ) {
                super.onReceivedError(view, request, error);

                if (request.isForMainFrame()) {
                    fallbackToLocal();
                }
            }

            @Override
            public void onReceivedHttpError(
                WebView view,
                WebResourceRequest request,
                android.webkit.WebResourceResponse response
            ) {
                super.onReceivedHttpError(view, request, response);

                if (request.isForMainFrame()
                    && response.getStatusCode() >= 400) {
                    fallbackToLocal();
                }
            }
        });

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

        setContentView(webView);

        // Coba mengambil game terbaru dari server.
        webView.loadUrl(SERVER);
    }

    private void fallbackToLocal() {
        if (fallbackStarted || isFinishing()) {
            return;
        }

        fallbackStarted = true;

        runOnUiThread(() -> {
            webView.addJavascriptInterface(
                new Penghubung(),
                "KodeID"
            );

            // Jika server gagal, buka game dari APK.
            webView.loadUrl("file:///android_asset/index.html");
        });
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
