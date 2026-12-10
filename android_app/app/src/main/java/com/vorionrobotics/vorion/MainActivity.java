package com.vorionrobotics.vorion;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.KeyguardManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Bundle;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.provider.ContactsContract;
import android.speech.RecognizerIntent;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.app.NotificationCompat;
import androidx.core.content.ContextCompat;
import androidx.core.content.FileProvider;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.webkit.WebViewAssetLoader;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public class MainActivity extends AppCompatActivity {
    private static final int REQ_PERMS = 1001;
    private static final int REQ_FILE = 1002;
    private static final int REQ_VOICE = 1003;
    private static final int REQ_DEVICE_AUTH = 1004;
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private SecureVault secureVault;
    private TextToSpeech tts;
    private boolean ttsReady = false;
    private AudioFocusRequest vorionAudioFocusRequest = null;
    private final AudioManager.OnAudioFocusChangeListener vorionFocusListener = focusChange -> {};
    private long lastPausedMs = 0L;
    private final java.util.concurrent.ExecutorService bgPool = java.util.concurrent.Executors.newFixedThreadPool(4);
    private volatile String pendingApkUrl = null;
    private volatile String pendingApkVer = null;

    private void resolveAsyncCallback(final String reqId, final String rawJson) {
        if (webView == null || reqId == null || reqId.isEmpty()) return;
        final String qId = JSONObject.quote(reqId);
        final String qPayload = JSONObject.quote(rawJson == null ? "{}" : rawJson);
        runOnUiThread(() -> {
            if (webView != null) {
                webView.evaluateJavascript(
                        "window.__resolveVorionAsync && window.__resolveVorionAsync(" + qId + "," + qPayload + ");",
                        null
                );
            }
        });
    }

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        secureVault = new SecureVault(this);
        if ("1".equals(secureVault.getSecret("screen_secure"))) {
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }

        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int res = tts.setLanguage(new Locale("tr", "TR"));
                if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                    int fallback = tts.setLanguage(Locale.getDefault());
                    ttsReady = (fallback != TextToSpeech.LANG_MISSING_DATA && fallback != TextToSpeech.LANG_NOT_SUPPORTED);
                } else {
                    ttsReady = true;
                }
                tts.setSpeechRate(1.05f);
                tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                    @Override public void onStart(String utteranceId) {
                        requestMediaPauseAudioFocus();
                    }
                    @Override public void onDone(String utteranceId) {
                        abandonMediaAudioFocus();
                    }
                    @Override public void onError(String utteranceId) {
                        abandonMediaAudioFocus();
                    }
                });
            }
        });

        requestNeededPermissions();

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFF050608);

        webView = new WebView(this);
        webView.setBackgroundColor(0xFF050608);
        root.addView(webView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
        ));
        setContentView(root);

        // Android 15+ edge-to-edge: saat, pil ve alt gezinme çubuğunu kesinlikle kapatma
        ViewCompat.setOnApplyWindowInsetsListener(root, (v, windowInsets) -> {
            Insets bars = windowInsets.getInsets(
                    WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.ime()
            );
            v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
            return WindowInsetsCompat.CONSUMED;
        });

        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        // WebView güvenliği: yerel file:// kapalı; Tailscale (100.x.y.z) ve LAN PC bağlantısı için karma içerik uyumlu
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        ws.setGeolocationEnabled(true);
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(true);
        ws.setAllowFileAccessFromFileURLs(false);
        ws.setAllowUniversalAccessFromFileURLs(false);

        webView.addJavascriptInterface(new VorionAndroidBridge(), "VorionAndroid");

        final WebViewAssetLoader assetLoader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (uri != null && "appassets.androidplatform.net".equals(uri.getHost())) {
                    return assetLoader.shouldInterceptRequest(uri);
                }
                return super.shouldInterceptRequest(view, request);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request != null ? request.getUrl() : null;
                if (uri == null) return false;
                String host = uri.getHost() != null ? uri.getHost().toLowerCase(Locale.US) : "";
                if ("appassets.androidplatform.net".equals(host)) {
                    return false;
                }
                // Güvenlik: Yetkili WebView çerçevesinde harici site açma — sistem tarayıcısına yönlendir
                try {
                    Intent ext = new Intent(Intent.ACTION_VIEW, uri);
                    ext.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(ext);
                } catch (Exception ignored) {}
                return true;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                callback.invoke(origin, true, false);
            }

            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> {
                    for (String res : request.getResources()) {
                        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res)
                                && ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.CAMERA)
                                != PackageManager.PERMISSION_GRANTED) {
                            ActivityCompat.requestPermissions(MainActivity.this, new String[]{Manifest.permission.CAMERA}, REQ_PERMS);
                        }
                    }
                    request.grant(request.getResources());
                });
            }

            @Override
            public boolean onShowFileChooser(WebView webView, ValueCallback<Uri[]> filePathCallback, FileChooserParams fileChooserParams) {
                if (MainActivity.this.filePathCallback != null) {
                    MainActivity.this.filePathCallback.onReceiveValue(null);
                }
                MainActivity.this.filePathCallback = filePathCallback;
                Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                if (fileChooserParams != null && fileChooserParams.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                    intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                }
                try {
                    startActivityForResult(Intent.createChooser(intent, "VORION'a Dosya / Fotoğraf / PDF Seç"), REQ_FILE);
                    return true;
                } catch (Exception e) {
                    MainActivity.this.filePathCallback = null;
                    return false;
                }
            }
        });

        webView.loadUrl("https://appassets.androidplatform.net/assets/index.html");
    }

    private void requestNeededPermissions() {
        List<String> wanted = new ArrayList<>();
        wanted.add(Manifest.permission.RECORD_AUDIO);
        wanted.add(Manifest.permission.CAMERA);
        wanted.add(Manifest.permission.ACCESS_FINE_LOCATION);
        wanted.add(Manifest.permission.ACCESS_COARSE_LOCATION);
        wanted.add(Manifest.permission.READ_CONTACTS);
        wanted.add(Manifest.permission.CALL_PHONE);
        if (Build.VERSION.SDK_INT >= 33) {
            wanted.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        List<String> missing = new ArrayList<>();
        for (String perm : wanted) {
            if (ContextCompat.checkSelfPermission(this, perm) != PackageManager.PERMISSION_GRANTED) {
                missing.add(perm);
            }
        }
        if (!missing.isEmpty()) {
            ActivityCompat.requestPermissions(this, missing.toArray(new String[0]), REQ_PERMS);
        }
    }

    private static String normTr(String s) {
        if (s == null) return "";
        return s.toLowerCase(new Locale("tr", "TR"))
                .replace('ı', 'i').replace('İ', 'i')
                .replace('ğ', 'g').replace('ü', 'u')
                .replace('ş', 's').replace('ö', 'o')
                .replace('ç', 'c').trim();
    }

    private static String normalizePhoneDigits(String raw) {
        if (raw == null) return "";
        String digits = raw.replaceAll("[^0-9+]", "");
        if (digits.startsWith("0") && digits.length() == 11) {
            return "90" + digits.substring(1);
        }
        if (digits.startsWith("+")) {
            return digits.substring(1);
        }
        return digits;
    }

    private class VorionAndroidBridge {
        @JavascriptInterface
        public String findContact(String query) {
            JSONObject out = new JSONObject();
            try {
                if (ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.READ_CONTACTS)
                        != PackageManager.PERMISSION_GRANTED) {
                    out.put("found", false);
                    out.put("error", "Rehber izni verilmedi. Lütfen uygulama ayarlarından Kişiler iznini aç.");
                    return out.toString();
                }
                String needle = normTr(query);
                // Türkçe iyelik eklerini temizle (babamı -> baba, anneme -> anne)
                String stem = needle.replaceAll("(imi|imu|umu|umi|ami|emi|ama|eme|mi|mu|ma|me|in|un|im|um|am|em)$", "");
                if (stem.length() < 2) stem = needle;

                String bestName = null;
                String bestPhone = null;
                int bestScore = 0;

                Cursor c = getContentResolver().query(
                        ContactsContract.CommonDataKinds.Phone.CONTENT_URI,
                        new String[]{
                                ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                                ContactsContract.CommonDataKinds.Phone.NUMBER
                        },
                        null, null, null
                );
                if (c != null) {
                    try {
                        int nameIdx = c.getColumnIndex(ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME);
                        int numIdx = c.getColumnIndex(ContactsContract.CommonDataKinds.Phone.NUMBER);
                        while (c.moveToNext()) {
                            String name = c.getString(nameIdx);
                            String num = c.getString(numIdx);
                            if (name == null || num == null) continue;
                            String nn = normTr(name);
                            int score = 0;
                            if (nn.equals(needle) || nn.equals(stem)) score = 100;
                            else if (nn.startsWith(needle) || nn.startsWith(stem)) score = 80;
                            else if (nn.contains(needle) || nn.contains(stem)) score = 60;
                            if (score > bestScore) {
                                bestScore = score;
                                bestName = name;
                                bestPhone = num.trim();
                            }
                        }
                    } finally {
                        c.close();
                    }
                }
                if (bestPhone != null) {
                    out.put("found", true);
                    out.put("name", bestName);
                    out.put("phone", bestPhone);
                } else {
                    out.put("found", false);
                    out.put("error", "'" + query + "' rehberde bulunamadı.");
                }
            } catch (Exception e) {
                try {
                    out.put("found", false);
                    out.put("error", e.getMessage());
                } catch (Exception ignored) {}
            }
            return out.toString();
        }

        @JavascriptInterface
        public String callNumber(String phone) {
            try {
                String clean = phone.replaceAll("[^0-9+]", "");
                boolean canCall = ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.CALL_PHONE)
                        == PackageManager.PERMISSION_GRANTED;
                Intent intent = new Intent(canCall ? Intent.ACTION_CALL : Intent.ACTION_DIAL);
                intent.setData(Uri.parse("tel:" + clean));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(intent);
                return canCall ? "Arama başlatıldı." : "Arama ekranı açıldı.";
            } catch (Exception e) {
                return "Arama yapılamadı: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public String openWhatsApp(String phone, String message) {
            try {
                String digits = normalizePhoneDigits(phone);
                String url = "https://api.whatsapp.com/send?phone=" + digits
                        + "&text=" + URLEncoder.encode(message == null ? "" : message, "UTF-8");
                Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(intent);
                return "WhatsApp açıldı.";
            } catch (Exception e) {
                return "WhatsApp açılamadı: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public String openSpotify(String query) {
            try {
                String enc = URLEncoder.encode(query == null ? "" : query, "UTF-8");
                Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse("spotify:search:" + enc));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                try {
                    startActivity(intent);
                } catch (Exception fallback) {
                    Intent web = new Intent(Intent.ACTION_VIEW, Uri.parse("https://open.spotify.com/search/" + enc));
                    web.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(web);
                }
                return "Spotify açıldı.";
            } catch (Exception e) {
                return "Spotify açılamadı: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public String openYouTube(String query) {
            try {
                String enc = URLEncoder.encode(query == null ? "" : query, "UTF-8");
                Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=" + enc));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(intent);
                return "YouTube açıldı.";
            } catch (Exception e) {
                return "YouTube açılamadı: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public String getAllContacts() {
            JSONArray arr = new JSONArray();
            try {
                if (ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.READ_CONTACTS)
                        != PackageManager.PERMISSION_GRANTED) {
                    return "[]";
                }
                Cursor c = getContentResolver().query(
                        ContactsContract.CommonDataKinds.Phone.CONTENT_URI,
                        new String[]{
                                ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                                ContactsContract.CommonDataKinds.Phone.NUMBER
                        },
                        null, null, null
                );
                if (c != null) {
                    try {
                        int nameIdx = c.getColumnIndex(ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME);
                        int numIdx = c.getColumnIndex(ContactsContract.CommonDataKinds.Phone.NUMBER);
                        int count = 0;
                        while (c.moveToNext() && count < 600) {
                            String name = c.getString(nameIdx);
                            String num = c.getString(numIdx);
                            if (name == null || num == null) continue;
                            JSONObject item = new JSONObject();
                            item.put("name", name.trim());
                            item.put("phone", num.trim());
                            arr.put(item);
                            count++;
                        }
                    } finally {
                        c.close();
                    }
                }
            } catch (Exception ignored) {}
            return arr.toString();
        }

        @JavascriptInterface
        public String mediaControl(String action) {
            try {
                AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
                if (am == null) return "Ses yöneticisine ulaşılamadı.";
                String a = action == null ? "play_pause" : action.toLowerCase(Locale.ROOT);
                int code = KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE;
                if (a.contains("pause") || a.contains("durdur")) code = KeyEvent.KEYCODE_MEDIA_PAUSE;
                else if (a.contains("play") || a.contains("baslat") || a.contains("devam")) code = KeyEvent.KEYCODE_MEDIA_PLAY;
                else if (a.contains("next") || a.contains("sonraki")) code = KeyEvent.KEYCODE_MEDIA_NEXT;
                else if (a.contains("prev") || a.contains("onceki")) code = KeyEvent.KEYCODE_MEDIA_PREVIOUS;
                am.dispatchMediaKeyEvent(new KeyEvent(KeyEvent.ACTION_DOWN, code));
                am.dispatchMediaKeyEvent(new KeyEvent(KeyEvent.ACTION_UP, code));
                return "Medya kontrolü uygulandı.";
            } catch (Exception e) {
                return "Medya kontrol hatası: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public void vibrate(long ms) {
            try {
                long dur = Math.max(20, Math.min(800, ms));
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                    VibratorManager vm = (VibratorManager) getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
                    if (vm != null) {
                        vm.getDefaultVibrator().vibrate(VibrationEffect.createOneShot(dur, VibrationEffect.DEFAULT_AMPLITUDE));
                    }
                } else {
                    Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                    if (v != null) {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            v.vibrate(VibrationEffect.createOneShot(dur, VibrationEffect.DEFAULT_AMPLITUDE));
                        } else {
                            v.vibrate(dur);
                        }
                    }
                }
            } catch (Exception ignored) {}
        }

        @JavascriptInterface
        public String getBatteryInfo() {
            try {
                BatteryManager bm = (BatteryManager) getSystemService(Context.BATTERY_SERVICE);
                int pct = bm != null ? bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) : -1;
                boolean charging = bm != null && bm.isCharging();
                JSONObject obj = new JSONObject();
                obj.put("percent", pct);
                obj.put("charging", charging);
                return obj.toString();
            } catch (Exception e) {
                return "{\"percent\":-1,\"charging\":false}";
            }
        }

        private int getNotificationAccentColor() {
            try {
                String hex = secureVault != null ? secureVault.getSecret("theme_accent_hex") : "";
                if (hex != null) {
                    hex = hex.trim();
                    if (!hex.isEmpty()) {
                        if (!hex.startsWith("#")) hex = "#" + hex;
                        return Color.parseColor(hex);
                    }
                }
            } catch (Exception ignored) {}
            return 0xFFF5A11C;
        }

        @JavascriptInterface
        public boolean setThemeAccentColor(String hexColor) {
            try {
                if (hexColor == null || hexColor.trim().isEmpty()) return false;
                String clean = hexColor.trim();
                if (!clean.startsWith("#")) clean = "#" + clean;
                Color.parseColor(clean); // Validate hex color
                if (secureVault != null) {
                    secureVault.saveSecret("theme_accent_hex", clean);
                }
                Intent svc = new Intent(MainActivity.this, VorionForegroundService.class);
                svc.putExtra(VorionForegroundService.EXTRA_ACCENT_HEX, clean);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(svc);
                } else {
                    startService(svc);
                }
                return true;
            } catch (Exception ignored) {
                return false;
            }
        }

        @JavascriptInterface
        public void showNotification(String title, String body) {
            try {
                String channelId = "vorion_alerts";
                NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
                if (nm == null) return;
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    NotificationChannel ch = new NotificationChannel(channelId, "V.O.R.I.O.N Bildirimleri", NotificationManager.IMPORTANCE_HIGH);
                    nm.createNotificationChannel(ch);
                }
                Bitmap largeLogo = null;
                try {
                    largeLogo = BitmapFactory.decodeResource(getResources(), R.mipmap.ic_launcher);
                } catch (Exception ignored) {}
                String safeBody = body == null ? "" : body;
                NotificationCompat.Builder nb = new NotificationCompat.Builder(MainActivity.this, channelId)
                        .setSmallIcon(R.drawable.ic_stat_vorion)
                        .setColor(getNotificationAccentColor())
                        .setContentTitle(title == null || title.isEmpty() ? "V.O.R.I.O.N" : title)
                        .setContentText(safeBody)
                        .setStyle(new NotificationCompat.BigTextStyle().bigText(safeBody))
                        .setPriority(NotificationCompat.PRIORITY_HIGH)
                        .setAutoCancel(true);
                if (largeLogo != null) {
                    nb.setLargeIcon(largeLogo);
                }
                nm.notify((int) (System.currentTimeMillis() & 0x7fffffff), nb.build());
            } catch (Exception ignored) {}
        }

        @JavascriptInterface
        public String getClipboardText() {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm != null && cm.hasPrimaryClip() && cm.getPrimaryClip() != null && cm.getPrimaryClip().getItemCount() > 0) {
                    CharSequence cs = cm.getPrimaryClip().getItemAt(0).coerceToText(MainActivity.this);
                    return cs != null ? cs.toString() : "";
                }
            } catch (Exception ignored) {}
            return "";
        }

        @JavascriptInterface
        public void setClipboardText(String text) {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm != null) {
                    cm.setPrimaryClip(ClipData.newPlainText("VORION", text == null ? "" : text));
                }
            } catch (Exception ignored) {}
        }

        @JavascriptInterface
        public boolean saveVaultSecret(String key, String value) {
            return secureVault != null && secureVault.saveSecret(key, value);
        }

        @JavascriptInterface
        public boolean hasVaultSecret(String key) {
            return secureVault != null && secureVault.hasSecret(key);
        }

        @JavascriptInterface
        public String signCloudCommand(String actionId, String paramsJson, String mode) {
            if (secureVault == null) return "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}";
            return secureVault.buildSignedCommandJson(actionId, paramsJson, mode);
        }

        @JavascriptInterface
        public String callStandaloneAI(String prompt) {
            if (secureVault == null) return "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}";
            return secureVault.callGeminiStandalone(prompt);
        }

        @JavascriptInterface
        public String callStandaloneAIWithHistory(String prompt, String historyJson) {
            if (secureVault == null) return "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}";
            return secureVault.callGeminiStandalone(prompt, historyJson);
        }

        @JavascriptInterface
        public String callStandaloneAIExtended(String prompt, String historyJson, String systemPrompt, boolean searchGrounding) {
            if (secureVault == null) return "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}";
            return secureVault.callGeminiStandalone(prompt, historyJson, systemPrompt, searchGrounding);
        }

        @JavascriptInterface
        public String callStandaloneVision(String prompt, String imageBase64, String mimeType, String historyJson, String mode) {
            if (secureVault == null) return "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}";
            return secureVault.callGeminiVisionStandalone(prompt, imageBase64, mimeType, historyJson, mode);
        }

        @JavascriptInterface
        public String callStandaloneAIAsync(final String reqId, final String prompt, final String historyJson, final String systemPrompt, final boolean searchGrounding) {
            bgPool.execute(() -> {
                String out;
                try {
                    out = (secureVault == null)
                            ? "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}"
                            : secureVault.callGeminiStandalone(prompt, historyJson, systemPrompt, searchGrounding);
                } catch (Exception e) {
                    out = "{\"ok\":false,\"error\":\"AI bağlantı hatası.\"}";
                }
                resolveAsyncCallback(reqId, out);
            });
            return "OK";
        }

        @JavascriptInterface
        public String callStandaloneVisionAsync(final String reqId, final String prompt, final String imageBase64, final String mimeType, final String historyJson, final String mode) {
            bgPool.execute(() -> {
                String out;
                try {
                    out = (secureVault == null)
                            ? "{\"ok\":false,\"error\":\"Kasa hazır değil.\"}"
                            : secureVault.callGeminiVisionStandalone(prompt, imageBase64, mimeType, historyJson, mode);
                } catch (Exception e) {
                    out = "{\"ok\":false,\"error\":\"Görsel analiz hatası.\"}";
                }
                resolveAsyncCallback(reqId, out);
            });
            return "OK";
        }

        @JavascriptInterface
        public String getAllContactsAsync(final String reqId) {
            bgPool.execute(() -> resolveAsyncCallback(reqId, getAllContacts()));
            return "OK";
        }

        @JavascriptInterface
        public String getTailscaleStatus() {
            return SecureVault.getTailscaleInfoJson();
        }

        @JavascriptInterface
        public String getSavedMac() {
            return secureVault != null ? secureVault.getSecret("pc_mac") : "";
        }

        @JavascriptInterface
        public void pauseBackgroundMedia() {
            requestMediaPauseAudioFocus();
        }

        @JavascriptInterface
        public void releaseBackgroundMedia() {
            abandonMediaAudioFocus();
        }

        @JavascriptInterface
        public boolean speak(String text) {
            return speakWithRate(text, 1.05f);
        }

        @JavascriptInterface
        public boolean speakWithRate(String text, float rate) {
            if (tts == null || !ttsReady || text == null || text.trim().isEmpty()) return false;
            final float clamped = Math.max(0.5f, Math.min(2.2f, rate));
            runOnUiThread(() -> {
                try {
                    // Spotify, YouTube vb. arka plan müziklerini konuşma boyunca durdur
                    requestMediaPauseAudioFocus();
                    String clean = text.replaceAll("[*#`_~]", " ").trim();
                    if (clean.length() > 480) clean = clean.substring(0, 480);
                    tts.setSpeechRate(clamped);
                    tts.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "vorion_tts");
                } catch (Exception ignored) {}
            });
            return true;
        }

        @JavascriptInterface
        public void stopSpeaking() {
            if (tts != null) {
                runOnUiThread(() -> {
                    try { tts.stop(); } catch (Exception ignored) {}
                    abandonMediaAudioFocus();
                });
            }
        }

        @JavascriptInterface
        public boolean startVoiceInput() {
            try {
                // Mikrofon tuşuna basıldığında Spotify/YouTube vb. medyayı hemen duraklat
                requestMediaPauseAudioFocus();
                Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
                intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "V.O.R.I.O.N Dinliyor...");
                runOnUiThread(() -> {
                    try {
                        startActivityForResult(intent, REQ_VOICE);
                    } catch (Exception e) {
                        if (webView != null) {
                            webView.evaluateJavascript("window.__onNativeVoiceError && window.__onNativeVoiceError('Sesli tanıma servisi bulunamadı.');", null);
                        }
                    }
                });
                return true;
            } catch (Exception e) {
                return false;
            }
        }

        @JavascriptInterface
        public String sendWakeOnLan(String macAddress, String broadcastIp) {
            return sendWakeOnLanTailscale(macAddress, broadcastIp, "");
        }

        @JavascriptInterface
        public String sendWakeOnLanTailscale(String macAddress, String broadcastIp, String tailscaleTarget) {
            String targetMac = (macAddress != null && !macAddress.trim().isEmpty())
                    ? macAddress.trim()
                    : (secureVault != null ? secureVault.getSecret("pc_mac") : "");
            return SecureVault.sendWakeOnLan(targetMac, broadcastIp, tailscaleTarget);
        }

        @JavascriptInterface
        public String downloadAndInstallApk(String apkUrl, String newVersion) {
            if (apkUrl == null || !apkUrl.trim().startsWith("https://")) {
                return "{\"ok\":false,\"error\":\"Geçersiz HTTPS APK bağlantısı.\"}";
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !getPackageManager().canRequestPackageInstalls()) {
                pendingApkUrl = apkUrl.trim();
                pendingApkVer = newVersion;
                runOnUiThread(() -> {
                    try {
                        Intent permIntent = new Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                Uri.parse("package:" + getPackageName()));
                        permIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        startActivity(permIntent);
                    } catch (Exception ignored) {}
                });
                emitApkProgress(0, "Açılan ekrandan 'Bu kaynaktan izin ver' seçeneğini aç; geri döndüğünde otomatik indirilecek.");
                return "{\"ok\":true,\"message\":\"İzin ekranı açıldı; onayladığında otomatik başlayacak.\"}";
            }
            pendingApkUrl = null;
            pendingApkVer = null;
            final String urlStr = apkUrl.trim();
            final String safeVer = (newVersion == null ? "latest" : newVersion.replaceAll("[^0-9A-Za-z._-]", ""));
            new Thread(() -> {
                java.net.HttpURLConnection conn = null;
                try {
                    emitApkProgress(4, "Yeni sürüm (v" + safeVer + ") indiriliyor...");
                    java.io.File baseDir = getExternalFilesDir("updates");
                    if (baseDir == null) {
                        baseDir = new java.io.File(getCacheDir(), "updates");
                    }
                    if (!baseDir.exists()) baseDir.mkdirs();
                    java.io.File[] oldFiles = baseDir.listFiles();
                    if (oldFiles != null) {
                        for (java.io.File f : oldFiles) {
                            if (f != null && f.isFile() && f.getName().endsWith(".apk")) {
                                try { f.delete(); } catch (Exception ignored) {}
                            }
                        }
                    }
                    java.io.File outFile = new java.io.File(baseDir, "VORION-" + safeVer + ".apk");

                    String currentUrl = urlStr;
                    int code = -1;
                    for (int hop = 0; hop < 8; hop++) {
                        conn = (java.net.HttpURLConnection) new java.net.URL(currentUrl).openConnection();
                        conn.setInstanceFollowRedirects(false);
                        conn.setConnectTimeout(15000);
                        conn.setReadTimeout(90000);
                        conn.setRequestProperty("User-Agent", "VORION-Android-Updater/4.2");
                        conn.setRequestProperty("Accept", "application/octet-stream, */*");
                        code = conn.getResponseCode();
                        if (code >= 300 && code < 400) {
                            String loc = conn.getHeaderField("Location");
                            conn.disconnect();
                            if (loc == null || loc.trim().isEmpty()) {
                                emitApkProgress(-1, "Güvenli indirme yönlendirmesi alınamadı.");
                                return;
                            }
                            String resolved = new java.net.URL(new java.net.URL(currentUrl), loc.trim()).toString();
                            if (!resolved.startsWith("https://")) {
                                emitApkProgress(-1, "Güvenlik: HTTPS dışı yönlendirme engellendi.");
                                return;
                            }
                            currentUrl = resolved;
                            continue;
                        }
                        break;
                    }
                    if (conn == null || code < 200 || code >= 300) {
                        emitApkProgress(-1, "APK indirilemedi (HTTP " + code + ").");
                        return;
                    }
                    long total = conn.getContentLengthLong();
                    long read = 0;
                    int lastPct = 4;
                    long lastEmitMs = System.currentTimeMillis();
                    try (java.io.InputStream is = conn.getInputStream();
                         java.io.FileOutputStream fos = new java.io.FileOutputStream(outFile)) {
                        byte[] buf = new byte[32768];
                        int n;
                        while ((n = is.read(buf)) > 0) {
                            fos.write(buf, 0, n);
                            read += n;
                            if (total > 0) {
                                int pct = (int) Math.min(98, (read * 100L) / total);
                                if (pct >= lastPct + 4) {
                                    lastPct = pct;
                                    String mb = String.format(Locale.US, "%.1f / %.1f MB", read / 1048576.0, total / 1048576.0);
                                    emitApkProgress(pct, "İndiriliyor... %" + pct + " (" + mb + ")");
                                }
                            } else if (System.currentTimeMillis() - lastEmitMs > 600) {
                                lastEmitMs = System.currentTimeMillis();
                                emitApkProgress(Math.min(90, lastPct + 4), "İndiriliyor... " + (read / 1024) + " KB");
                            }
                        }
                    }
                    if (outFile.length() < 100000L) {
                        emitApkProgress(-1, "İndirilen APK dosyası eksik görünüyor, tekrar dene.");
                        return;
                    }
                    try { outFile.setReadable(true, false); } catch (Exception ignored) {}
                    emitApkProgress(100, "İndirme tamamlandı, kurulum açılıyor...");
                    Uri contentUri = FileProvider.getUriForFile(
                            MainActivity.this,
                            getPackageName() + ".fileprovider",
                            outFile
                    );
                    Intent install = new Intent(Intent.ACTION_VIEW);
                    install.setDataAndType(contentUri, "application/vnd.android.package-archive");
                    install.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                    runOnUiThread(() -> {
                        try {
                            startActivity(install);
                        } catch (Exception e) {
                            emitApkProgress(-1, "Kurulum ekranı açılamadı: " + e.getMessage());
                        }
                    });
                } catch (Exception e) {
                    emitApkProgress(-1, "Güncelleme hatası: " + e.getMessage());
                } finally {
                    if (conn != null) {
                        try { conn.disconnect(); } catch (Exception ignored) {}
                    }
                }
            }, "vorion-apk-updater").start();
            return "{\"ok\":true,\"message\":\"İndirme başlatıldı.\"}";
        }

        private void emitApkProgress(int pct, String msg) {
            if (webView == null) return;
            final String qMsg = JSONObject.quote(msg == null ? "" : msg);
            runOnUiThread(() -> webView.evaluateJavascript(
                    "window.__onApkUpdateProgress && window.__onApkUpdateProgress(" + pct + "," + qMsg + ");",
                    null
            ));
        }

        @JavascriptInterface
        public String startBackgroundService() {
            try {
                Intent svc = new Intent(MainActivity.this, VorionForegroundService.class);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(svc);
                } else {
                    startService(svc);
                }
                return "Arka plan servisi aktif.";
            } catch (Exception e) {
                return "Arka plan servisi hatası: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public String scheduleReminderNotification(String title, String body, int delaySeconds) {
            try {
                final String t = (title == null || title.trim().isEmpty()) ? "V.O.R.I.O.N Hatırlatma" : title.trim();
                final String b = (body == null || body.trim().isEmpty()) ? "Planladığın toplantı / hatırlatma zamanı geldi." : body.trim();
                final long delayMs = Math.max(0L, (long) delaySeconds) * 1000L;
                final android.app.NotificationManager nm =
                        (android.app.NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
                final String chId = "vorion_reminders";
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && nm != null) {
                    android.app.NotificationChannel ch = new android.app.NotificationChannel(
                            chId, "V.O.R.I.O.N Toplantı ve Hatırlatmalar",
                            android.app.NotificationManager.IMPORTANCE_HIGH
                    );
                    nm.createNotificationChannel(ch);
                }
                new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> {
                    try {
                        if (nm == null) return;
                        Bitmap largeLogo = null;
                        try {
                            largeLogo = BitmapFactory.decodeResource(getResources(), R.mipmap.ic_launcher);
                        } catch (Exception ignored) {}
                        NotificationCompat.Builder nb = new NotificationCompat.Builder(MainActivity.this, chId)
                                .setSmallIcon(R.drawable.ic_stat_vorion)
                                .setColor(getNotificationAccentColor())
                                .setContentTitle(t)
                                .setContentText(b)
                                .setStyle(new NotificationCompat.BigTextStyle().bigText(b))
                                .setPriority(NotificationCompat.PRIORITY_HIGH)
                                .setAutoCancel(true);
                        if (largeLogo != null) {
                            nb.setLargeIcon(largeLogo);
                        }
                        nm.notify((int) (System.currentTimeMillis() & 0x7fffffff), nb.build());
                    } catch (Exception ignored) {}
                }, delayMs);
                return "Bildirim planlandı (" + delaySeconds + " sn sonra).";
            } catch (Exception e) {
                return "Bildirim planlanamadı: " + e.getMessage();
            }
        }

        private boolean isAllowedPcEndpoint(String rawUrl) {
            try {
                URL u = new URL(rawUrl);
                String proto = u.getProtocol().toLowerCase(Locale.US);
                String host = u.getHost().toLowerCase(Locale.US);
                if ("https".equals(proto)) {
                    return host.endsWith(".trycloudflare.com")
                            || host.endsWith(".ts.net")
                            || host.equals("ntfy.sh");
                }
                if ("http".equals(proto)) {
                    String[] p = host.split("\\.");
                    if (p.length == 4) {
                        int a = Integer.parseInt(p[0]);
                        int b = Integer.parseInt(p[1]);
                        if (a == 10) return true; // LAN / Hotspot
                        if (a == 192 && b == 168) return true; // Ev Wi-Fi LAN
                        if (a == 172 && b >= 16 && b <= 31) return true; // Özel LAN
                        if (a == 100 && b >= 64 && b <= 127) return true; // Tailscale CGNAT
                    }
                    return "127.0.0.1".equals(host) || "localhost".equals(host);
                }
            } catch (Exception ignored) {}
            return false;
        }

        /**
         * Chromium Mixed-Content / Private Network Access engeline takılmadan yalnızca izinli
         * PC (LAN / Hotspot / Tailscale / Cloudflare) adreslerine güvenli native HTTP isteği atar.
         */
        @JavascriptInterface
        public String nativePcFetch(String targetUrl, String method, String bodyJson, String authToken) {
            return nativePcFetchInternal(targetUrl, method, bodyJson, authToken, 2800, 12000);
        }

        @JavascriptInterface
        public String nativePcFetchAsync(final String reqId, final String targetUrl, final String method, final String bodyJson, final String authToken, final int timeoutMs) {
            final int cTimeout = Math.max(900, Math.min(4000, timeoutMs > 0 ? timeoutMs : 2500));
            final int rTimeout = Math.max(2500, Math.min(18000, timeoutMs > 0 ? timeoutMs * 2 : 10000));
            bgPool.execute(() -> {
                String res = nativePcFetchInternal(targetUrl, method, bodyJson, authToken, cTimeout, rTimeout);
                resolveAsyncCallback(reqId, res);
            });
            return "OK";
        }

        private String nativePcFetchInternal(String targetUrl, String method, String bodyJson, String authToken, int connectTimeoutMs, int readTimeoutMs) {
            try {
                if (targetUrl == null || !isAllowedPcEndpoint(targetUrl.trim())) {
                    return new JSONObject().put("ok", false).put("status", 403)
                            .put("error", "Güvenlik: Yalnızca yerel ağ, Tailscale veya Cloudflare PC adreslerine izin verilir.").toString();
                }
                URL url = new URL(targetUrl.trim());
                HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                String m = (method != null && !method.trim().isEmpty()) ? method.trim().toUpperCase(Locale.US) : "GET";
                conn.setRequestMethod(m);
                conn.setConnectTimeout(connectTimeoutMs);
                conn.setReadTimeout(readTimeoutMs);
                conn.setUseCaches(false);
                conn.setRequestProperty("Accept", "application/json");
                conn.setRequestProperty("Connection", "keep-alive");
                if (authToken != null && !authToken.trim().isEmpty()) {
                    conn.setRequestProperty("Authorization", "Bearer " + authToken.trim());
                }
                if ("POST".equals(m) || "PUT".equals(m)) {
                    conn.setDoOutput(true);
                    conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                    byte[] payload = (bodyJson != null ? bodyJson : "{}").getBytes(StandardCharsets.UTF_8);
                    try (OutputStream os = conn.getOutputStream()) {
                        os.write(payload);
                    }
                }
                int code = conn.getResponseCode();
                InputStream is = (code >= 200 && code < 400) ? conn.getInputStream() : conn.getErrorStream();
                StringBuilder sb = new StringBuilder();
                if (is != null) {
                    try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8))) {
                        String line;
                        while ((line = br.readLine()) != null) sb.append(line);
                    }
                }
                conn.disconnect();
                return new JSONObject()
                        .put("ok", code >= 200 && code < 300)
                        .put("status", code)
                        .put("body", sb.toString())
                        .toString();
            } catch (Exception e) {
                try {
                    return new JSONObject().put("ok", false).put("status", 0)
                            .put("error", e.getMessage() != null ? e.getMessage() : "Bağlantı hatası").toString();
                } catch (Exception ignored) {
                    return "{\"ok\":false,\"status\":0,\"error\":\"Bağlantı hatası\"}";
                }
            }
        }

        @JavascriptInterface
        public boolean saveAuthTokenVault(String tok) {
            return secureVault.saveSecret("pc_auth_token", tok == null ? "" : tok.trim());
        }

        @JavascriptInterface
        public String getAuthTokenVault() {
            return secureVault.getSecret("pc_auth_token");
        }

        @JavascriptInterface
        public boolean clearAuthTokenVault() {
            return secureVault.saveSecret("pc_auth_token", "");
        }

        @JavascriptInterface
        public boolean setScreenSecure(boolean enable) {
            secureVault.saveSecret("screen_secure", enable ? "1" : "0");
            runOnUiThread(() -> {
                if (enable) {
                    getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
                } else {
                    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
                }
            });
            return enable;
        }

        @JavascriptInterface
        public boolean isScreenSecure() {
            return "1".equals(secureVault.getSecret("screen_secure"));
        }

        @JavascriptInterface
        public boolean authenticateDevice(String title, String subtitle) {
            try {
                KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
                if (km == null || !km.isDeviceSecure()) {
                    return false;
                }
                Intent intent = km.createConfirmDeviceCredentialIntent(
                        (title != null && !title.isEmpty()) ? title : "V.O.R.I.O.N Güvenlik Doğrulaması",
                        (subtitle != null && !subtitle.isEmpty()) ? subtitle : "Parmak izi, yüz veya ekran kilidinizle doğrulayın."
                );
                if (intent != null) {
                    startActivityForResult(intent, REQ_DEVICE_AUTH);
                    return true;
                }
            } catch (Exception ignored) {}
            return false;
        }
    }

    @Override
    protected void onStop() {
        super.onStop();
        lastPausedMs = System.currentTimeMillis();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (pendingApkUrl != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && getPackageManager().canRequestPackageInstalls()) {
            final String u = pendingApkUrl;
            final String v = pendingApkVer;
            pendingApkUrl = null;
            pendingApkVer = null;
            new VorionAndroidBridge().downloadAndInstallApk(u, v);
        }
        if (lastPausedMs > 0L && webView != null) {
            long awaySec = Math.max(0L, (System.currentTimeMillis() - lastPausedMs) / 1000L);
            lastPausedMs = 0L;
            runOnUiThread(() -> webView.evaluateJavascript(
                    "window.__onAppResumed && window.__onAppResumed(" + awaySec + ");",
                    null
            ));
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_FILE) {
            if (filePathCallback != null) {
                Uri[] results = null;
                if (resultCode == RESULT_OK && data != null) {
                    if (data.getClipData() != null) {
                        int cnt = data.getClipData().getItemCount();
                        results = new Uri[cnt];
                        for (int i = 0; i < cnt; i++) {
                            results[i] = data.getClipData().getItemAt(i).getUri();
                        }
                    } else if (data.getData() != null) {
                        results = new Uri[]{data.getData()};
                    }
                }
                filePathCallback.onReceiveValue(results);
                filePathCallback = null;
            }
            return;
        }
        if (requestCode == REQ_DEVICE_AUTH) {
            final boolean ok = (resultCode == RESULT_OK);
            if (webView != null) {
                runOnUiThread(() -> webView.evaluateJavascript(
                        "window.__onDeviceAuthResult && window.__onDeviceAuthResult(" + (ok ? "true" : "false") + ");",
                        null
                ));
            }
            return;
        }
        if (requestCode == REQ_VOICE) {
            // Sesli dinleme bittiğinde (TTS konuşmuyorsa) medya odağını serbest bırak
            if (tts == null || !tts.isSpeaking()) {
                abandonMediaAudioFocus();
            }
            if (resultCode == RESULT_OK && data != null) {
                ArrayList<String> matches = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
                if (matches != null && !matches.isEmpty() && webView != null) {
                    String spoken = JSONObject.quote(matches.get(0));
                    runOnUiThread(() -> webView.evaluateJavascript(
                            "window.__onNativeVoiceResult && window.__onNativeVoiceResult(" + spoken + ");",
                            null
                    ));
                    return;
                }
            }
            if (webView != null) {
                runOnUiThread(() -> webView.evaluateJavascript(
                        "window.__onNativeVoiceError && window.__onNativeVoiceError('Ses algılanamadı, tekrar dokunabilirsin.');",
                        null
                ));
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    private void requestMediaPauseAudioFocus() {
        try {
            AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                AudioAttributes attrs = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ASSISTANT)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build();
                vorionAudioFocusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE)
                        .setAudioAttributes(attrs)
                        .setAcceptsDelayedFocusGain(false)
                        .setWillPauseWhenDucked(true)
                        .setOnAudioFocusChangeListener(vorionFocusListener)
                        .build();
                am.requestAudioFocus(vorionAudioFocusRequest);
            } else {
                //noinspection deprecation
                am.requestAudioFocus(
                        vorionFocusListener,
                        AudioManager.STREAM_MUSIC,
                        AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE
                );
            }
        } catch (Exception ignored) {}
    }

    private void abandonMediaAudioFocus() {
        try {
            AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && vorionAudioFocusRequest != null) {
                am.abandonAudioFocusRequest(vorionAudioFocusRequest);
            } else {
                //noinspection deprecation
                am.abandonAudioFocus(vorionFocusListener);
            }
        } catch (Exception ignored) {}
    }

    @Override
    protected void onDestroy() {
        abandonMediaAudioFocus();
        if (tts != null) {
            try { tts.stop(); tts.shutdown(); } catch (Exception ignored) {}
        }
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, @NonNull String[] permissions, @NonNull int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
    }
}
