package com.vorionrobotics.vorion;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Enumeration;
import java.util.Iterator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.Mac;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import javax.net.ssl.HttpsURLConnection;

/**
 * V.O.R.I.O.N v2.0 — Donanım Tabanlı AndroidKeyStore (AES-256-GCM) Kasası,
 * Kanonik HMAC-SHA256 Komut İmzalayıcı, Bağımsız Gemini HTTPS İstemcisi ve Wake-on-LAN.
 */
public final class SecureVault {
    private static final String KEY_ALIAS = "vorion_v2_master_aes";
    private static final String PREF_NAME = "vorion_secure_vault_v2";
    private static final String ANDROID_KEYSTORE = "AndroidKeyStore";
    private static final String TRANSFORMATION = "AES/GCM/NoPadding";

    private final SharedPreferences prefs;

    public SecureVault(Context ctx) {
        this.prefs = ctx.getApplicationContext().getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
    }

    private SecretKey getOrCreateMasterKey() throws Exception {
        KeyStore ks = KeyStore.getInstance(ANDROID_KEYSTORE);
        ks.load(null);
        if (!ks.containsAlias(KEY_ALIAS)) {
            KeyGenerator kg = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEYSTORE);
            KeyGenParameterSpec spec = new KeyGenParameterSpec.Builder(
                    KEY_ALIAS,
                    KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT
            )
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)
                    .build();
            kg.init(spec);
            return kg.generateKey();
        }
        return ((KeyStore.SecretKeyEntry) ks.getEntry(KEY_ALIAS, null)).getSecretKey();
    }

    public boolean saveSecret(String key, String plaintext) {
        if (key == null || key.trim().isEmpty()) return false;
        try {
            if (plaintext == null || plaintext.isEmpty()) {
                prefs.edit().remove(key).apply();
                return true;
            }
            Cipher cipher = Cipher.getInstance(TRANSFORMATION);
            cipher.init(Cipher.ENCRYPT_MODE, getOrCreateMasterKey());
            byte[] iv = cipher.getIV();
            byte[] enc = cipher.doFinal(plaintext.getBytes(StandardCharsets.UTF_8));
            String combined = Base64.encodeToString(iv, Base64.NO_WRAP)
                    + ":"
                    + Base64.encodeToString(enc, Base64.NO_WRAP);
            prefs.edit().putString(key, combined).apply();
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public String getSecret(String key) {
        if (key == null || key.trim().isEmpty()) return "";
        try {
            String stored = prefs.getString(key, "");
            if (stored == null || !stored.contains(":")) return "";
            String[] parts = stored.split(":", 2);
            byte[] iv = Base64.decode(parts[0], Base64.NO_WRAP);
            byte[] enc = Base64.decode(parts[1], Base64.NO_WRAP);
            Cipher cipher = Cipher.getInstance(TRANSFORMATION);
            cipher.init(Cipher.DECRYPT_MODE, getOrCreateMasterKey(), new GCMParameterSpec(128, iv));
            byte[] dec = cipher.doFinal(enc);
            return new String(dec, StandardCharsets.UTF_8);
        } catch (Exception e) {
            return "";
        }
    }

    public boolean hasSecret(String key) {
        return !getSecret(key).isEmpty();
    }

    /** Python json.dumps(sort_keys=True, separators=(",", ":")) ile birebir uyumlu kanonik JSON */
    public static String canonicalizeJson(Object obj) throws Exception {
        if (obj == null || obj == JSONObject.NULL) return "null";
        if (obj instanceof String) return JSONObject.quote((String) obj);
        if (obj instanceof Boolean || obj instanceof Number) return obj.toString();
        if (obj instanceof JSONObject) {
            JSONObject jo = (JSONObject) obj;
            List<String> keys = new ArrayList<>();
            Iterator<String> it = jo.keys();
            while (it.hasNext()) keys.add(it.next());
            Collections.sort(keys);
            StringBuilder sb = new StringBuilder("{");
            for (int i = 0; i < keys.size(); i++) {
                if (i > 0) sb.append(",");
                String k = keys.get(i);
                sb.append(JSONObject.quote(k)).append(":").append(canonicalizeJson(jo.get(k)));
            }
            sb.append("}");
            return sb.toString();
        }
        if (obj instanceof JSONArray) {
            JSONArray ja = (JSONArray) obj;
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < ja.length(); i++) {
                if (i > 0) sb.append(",");
                sb.append(canonicalizeJson(ja.get(i)));
            }
            sb.append("]");
            return sb.toString();
        }
        return JSONObject.quote(obj.toString());
    }

    public static String hmacSha256Hex(String secret, String message) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        byte[] digest = mac.doFinal(message.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder(digest.length * 2);
        for (byte b : digest) {
            sb.append(String.format(Locale.US, "%02x", b & 0xff));
        }
        return sb.toString();
    }

    /** DEVICE_SHARED_SECRET JS'ye çıkmadan native Java içinde imzalı bulut paketi üretir. */
    public String buildSignedCommandJson(String actionId, String paramsJson, String mode) {
        try {
            String secret = getSecret("device_shared_secret");
            if (secret.length() < 16) {
                return "{\"ok\":false,\"error\":\"DEVICE_SHARED_SECRET ayarlanmamış.\"}";
            }
            String safeMode = "pending_on_boot".equals(mode) ? "pending_on_boot" : "live";
            JSONObject paramsObj = (paramsJson != null && !paramsJson.trim().isEmpty())
                    ? new JSONObject(paramsJson)
                    : new JSONObject();
            long ts = System.currentTimeMillis() / 1000L;
            String nonce = UUID.randomUUID().toString();

            JSONObject canonical = new JSONObject();
            canonical.put("action_id", actionId);
            canonical.put("mode", safeMode);
            canonical.put("nonce", nonce);
            canonical.put("params", paramsObj);
            canonical.put("timestamp", ts);

            String canonicalStr = canonicalizeJson(canonical);
            String sig = hmacSha256Hex(secret, canonicalStr);

            JSONObject packet = new JSONObject();
            packet.put("action_id", actionId);
            packet.put("params", paramsObj);
            packet.put("mode", safeMode);
            packet.put("timestamp", ts);
            packet.put("nonce", nonce);
            packet.put("signature", sig);
            packet.put("status", "queued");

            JSONObject wrap = new JSONObject();
            wrap.put("ok", true);
            wrap.put("packet", packet);
            return wrap.toString();
        } catch (Exception e) {
            return "{\"ok\":false,\"error\":\"İmzalama hatası: " + e.getMessage() + "\"}";
        }
    }

    /** PC kapalıyken bağımsız modda Gemini API'sine doğrudan HTTPS çağrısı yapar (anahtar JS'ye sızmaz). */
    public String callGeminiStandalone(String prompt) {
        return callGeminiStandalone(prompt, "[]", "", false);
    }

    public String callGeminiStandalone(String prompt, String historyJson) {
        return callGeminiStandalone(prompt, historyJson, "", false);
    }

    public String callGeminiStandalone(String prompt, String historyJson, String customSystemPrompt, boolean searchGrounding) {
        try {
            String apiKey = getSecret("gemini_api_key");
            if (apiKey.isEmpty()) {
                return "{\"ok\":false,\"need_key\":true,\"error\":\"Bağımsız mobil mod için Gemini API anahtarı henüz kayıtlı değil. PC'ye bir kez bağlanın veya Ayarlar'dan API anahtarınızı girin.\"}";
            }

            JSONArray contents = new JSONArray();
            if (historyJson != null && !historyJson.trim().isEmpty()) {
                try {
                    JSONArray hist = new JSONArray(historyJson);
                    int start = Math.max(0, hist.length() - 10);
                    for (int i = start; i < hist.length(); i++) {
                        JSONObject item = hist.optJSONObject(i);
                        if (item == null) continue;
                        String role = "model".equals(item.optString("role")) ? "model" : "user";
                        String txt = item.optString("text", "").trim();
                        if (txt.isEmpty()) continue;
                        JSONObject c = new JSONObject();
                        c.put("role", role);
                        c.put("parts", new JSONArray().put(new JSONObject().put("text", txt)));
                        contents.put(c);
                    }
                } catch (Exception ignored) {}
            }
            JSONObject cur = new JSONObject();
            cur.put("role", "user");
            cur.put("parts", new JSONArray().put(new JSONObject().put("text", prompt == null ? "" : prompt)));
            contents.put(cur);

            String sysText = (customSystemPrompt != null && !customSystemPrompt.trim().isEmpty())
                    ? customSystemPrompt.trim()
                    : "Sen V.O.R.I.O.N'sun — Vorion Robotics kişisel yapay zeka asistanı. "
                      + "Kullanıcının bilgisayarı şu an kapalı olduğu için telefonda Bağımsız Mod'da çalışıyorsun. "
                      + "Samimi, zeki, kısa ve net Türkçe yanıtlar ver.";
            JSONObject sysPart = new JSONObject().put("text", sysText);
            JSONObject sysInstr = new JSONObject().put("parts", new JSONArray().put(sysPart));
            JSONObject body = new JSONObject();
            body.put("system_instruction", sysInstr);
            body.put("contents", contents);
            if (searchGrounding) {
                body.put("tools", new JSONArray().put(new JSONObject().put("google_search", new JSONObject())));
            }
            // Hızlı yanıt optimizasyonu: kısa/günlük sorularda Gemini 2.5 thinkingBudget=0 (3-5x daha hızlı!)
            String lowPrompt = (prompt == null ? "" : prompt).toLowerCase(Locale.US);
            boolean deepQuery = lowPrompt.length() > 360 || lowPrompt.contains("kanıtla") || lowPrompt.contains("algoritma") || lowPrompt.contains("integral") || lowPrompt.contains("```");
            if (!deepQuery) {
                JSONObject genCfg = new JSONObject();
                genCfg.put("thinkingConfig", new JSONObject().put("thinkingBudget", 0));
                genCfg.put("maxOutputTokens", 768);
                body.put("generationConfig", genCfg);
            }

            String[] models = new String[]{"gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"};
            String lastErr = "Bilinmeyen hata";
            for (String model : models) {
                String endpoint = "https://generativelanguage.googleapis.com/v1beta/models/" + model
                        + ":generateContent?key=" + java.net.URLEncoder.encode(apiKey, "UTF-8");
                URL url = new URL(endpoint);
                HttpsURLConnection conn = (HttpsURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setConnectTimeout(6500);
                conn.setReadTimeout(16000);
                conn.setDoOutput(true);
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                conn.setRequestProperty("Connection", "keep-alive");

                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body.toString().getBytes(StandardCharsets.UTF_8));
                }
                int code = conn.getResponseCode();
                BufferedReader br = new BufferedReader(new InputStreamReader(
                        code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream(),
                        StandardCharsets.UTF_8
                ));
                StringBuilder sb = new StringBuilder();
                String line;
                while ((line = br.readLine()) != null) sb.append(line);
                br.close();

                if (code >= 200 && code < 300) {
                    String reply = extractGeminiText(sb.toString());
                    if (!reply.isEmpty()) {
                        return new JSONObject().put("ok", true).put("reply", reply).toString();
                    }
                    lastErr = "Model boş yanıt döndürdü (" + model + ")";
                    continue;
                }
                lastErr = "Gemini HTTP " + code;
                if (code == 400 && (searchGrounding || body.has("generationConfig"))) {
                    // Bazı modellerde google_search veya thinkingConfig desteklenmeyebilir; sade istek ile yeniden dene
                    body.remove("tools");
                    body.remove("generationConfig");
                    searchGrounding = false;
                    try {
                        URL retryUrl = new URL(endpoint);
                        HttpsURLConnection rconn = (HttpsURLConnection) retryUrl.openConnection();
                        rconn.setRequestMethod("POST");
                        rconn.setConnectTimeout(6500);
                        rconn.setReadTimeout(16000);
                        rconn.setDoOutput(true);
                        rconn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                        rconn.setRequestProperty("Connection", "keep-alive");
                        try (OutputStream os2 = rconn.getOutputStream()) {
                            os2.write(body.toString().getBytes(StandardCharsets.UTF_8));
                        }
                        if (rconn.getResponseCode() >= 200 && rconn.getResponseCode() < 300) {
                            BufferedReader br2 = new BufferedReader(new InputStreamReader(rconn.getInputStream(), StandardCharsets.UTF_8));
                            StringBuilder sb2 = new StringBuilder();
                            String ln2;
                            while ((ln2 = br2.readLine()) != null) sb2.append(ln2);
                            br2.close();
                            String rpl2 = extractGeminiText(sb2.toString());
                            if (!rpl2.isEmpty()) {
                                return new JSONObject().put("ok", true).put("reply", rpl2).toString();
                            }
                        }
                    } catch (Exception ignored) {}
                    continue;
                }
                if (code == 401 || code == 403) {
                    return new JSONObject().put("ok", false).put("need_key", true)
                            .put("error", "API anahtarı geçersiz veya yetkisiz (HTTP " + code + ").").toString();
                }
            }
            return new JSONObject().put("ok", false).put("error", lastErr).toString();
        } catch (Exception e) {
            return "{\"ok\":false,\"error\":\"Bağımsız AI hatası: " + e.getMessage() + "\"}";
        }
    }

    private static String extractGeminiText(String rawJson) {
        try {
            JSONObject resp = new JSONObject(rawJson);
            JSONArray candidates = resp.optJSONArray("candidates");
            if (candidates == null || candidates.length() == 0) return "";
            JSONObject content = candidates.getJSONObject(0).optJSONObject("content");
            if (content == null) return "";
            JSONArray parts = content.optJSONArray("parts");
            if (parts == null) return "";
            StringBuilder out = new StringBuilder();
            for (int i = 0; i < parts.length(); i++) {
                JSONObject p = parts.optJSONObject(i);
                if (p == null) continue;
                String t = p.optString("text", "");
                if (!t.isEmpty()) {
                    if (out.length() > 0) out.append("\n");
                    out.append(t);
                }
            }
            return out.toString().trim();
        } catch (Exception e) {
            return "";
        }
    }

    /** Canlı Kamera Nesne Tanıma, Çeviri ve Görüntülü Sohbet (donanım şifreli API anahtarıyla doğrudan HTTPS) */
    public String callGeminiVisionStandalone(String prompt, String imageBase64, String mimeType, String historyJson, String mode) {
        try {
            String apiKey = getSecret("gemini_api_key");
            if (apiKey.isEmpty()) {
                return "{\"ok\":false,\"need_key\":true,\"error\":\"Canlı kamera için Gemini API anahtarı kayıtlı değil. Ayarlar'dan ücretsiz anahtarını ekleyebilirsin.\"}";
            }
            if (imageBase64 == null || imageBase64.trim().isEmpty()) {
                return "{\"ok\":false,\"error\":\"Kamera karesi boş.\"}";
            }
            String m = (mode == null || mode.trim().isEmpty()) ? "chat" : mode.trim().toLowerCase(Locale.ROOT);
            String sysText = ("translate".equals(m) || "detect".equals(m))
                    ? "Sen V.O.R.I.O.N Canlı Kamera asistanısın. Kameradaki ana nesneleri 1-2 kısa, doğal Türkçe cümleyle anlat. SADECE görüntüde gerçekten okunabilir yabancı bir yazı veya tabela varsa Türkçeye çevir; yazı yoksa 'çevrilecek yabancı yazı bulunmuyor' gibi gereksiz ifadeler ASLA kullanma."
                    : "Sen V.O.R.I.O.N Canlı Görüntülü Sohbet asistanısın. Kullanıcıyla telefon kamerasından canlı sohbet ediyorsun. Kameradaki nesneleri ve ortamı görerek doğal, samimi ve kısa Türkçe yanıt ver (en fazla 3-4 cümle).";

            JSONArray contents = new JSONArray();
            if (historyJson != null && !historyJson.trim().isEmpty()) {
                try {
                    JSONArray hist = new JSONArray(historyJson);
                    int start = Math.max(0, hist.length() - 6);
                    for (int i = start; i < hist.length(); i++) {
                        JSONObject item = hist.optJSONObject(i);
                        if (item == null) continue;
                        String role = "model".equals(item.optString("role")) ? "model" : "user";
                        String txt = item.optString("text", "").trim();
                        if (txt.isEmpty()) continue;
                        contents.put(new JSONObject().put("role", role)
                                .put("parts", new JSONArray().put(new JSONObject().put("text", txt))));
                    }
                } catch (Exception ignored) {}
            }

            String userText = (prompt != null && !prompt.trim().isEmpty())
                    ? prompt.trim()
                    : (("translate".equals(m) || "detect".equals(m))
                        ? "Kamerada gördüğün şeyi kısaca anlat (yalnızca gerçekten yabancı yazı varsa çevir)."
                        : "Şu an kamerada ne görüyorsun? Kısaca anlat.");

            JSONArray userParts = new JSONArray();
            userParts.put(new JSONObject().put("text", userText));
            JSONObject inlineData = new JSONObject();
            inlineData.put("mime_type", (mimeType != null && !mimeType.trim().isEmpty()) ? mimeType.trim() : "image/jpeg");
            inlineData.put("data", imageBase64.trim());
            userParts.put(new JSONObject().put("inline_data", inlineData));
            contents.put(new JSONObject().put("role", "user").put("parts", userParts));

            JSONObject body = new JSONObject();
            body.put("system_instruction", new JSONObject().put("parts", new JSONArray().put(new JSONObject().put("text", sysText))));
            body.put("contents", contents);

            String[] models = new String[]{"gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"};
            String lastErr = "Görsel analiz edilemedi.";
            for (String model : models) {
                String endpoint = "https://generativelanguage.googleapis.com/v1beta/models/" + model
                        + ":generateContent?key=" + java.net.URLEncoder.encode(apiKey, "UTF-8");
                URL url = new URL(endpoint);
                HttpsURLConnection conn = (HttpsURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setConnectTimeout(12000);
                conn.setReadTimeout(24000);
                conn.setDoOutput(true);
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body.toString().getBytes(StandardCharsets.UTF_8));
                }
                int code = conn.getResponseCode();
                BufferedReader br = new BufferedReader(new InputStreamReader(
                        code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream(),
                        StandardCharsets.UTF_8
                ));
                StringBuilder sb = new StringBuilder();
                String line;
                while ((line = br.readLine()) != null) sb.append(line);
                br.close();
                if (code >= 200 && code < 300) {
                    String reply = extractGeminiText(sb.toString());
                    if (!reply.isEmpty()) {
                        return new JSONObject().put("ok", true).put("guidance", reply).put("reply", reply).toString();
                    }
                }
                lastErr = "Gemini Vision HTTP " + code;
                if (code == 401 || code == 403) {
                    return new JSONObject().put("ok", false).put("need_key", true)
                            .put("error", "API anahtarı yetkisiz (HTTP " + code + ").").toString();
                }
            }
            return new JSONObject().put("ok", false).put("error", lastErr).toString();
        } catch (Exception e) {
            return "{\"ok\":false,\"error\":\"Canlı kamera hatası: " + e.getMessage() + "\"}";
        }
    }

    /** Cihazda Tailscale VPN (100.64.0.0/10) bağlantısının aktif olup olmadığını kontrol eder. */
    public static String getTailscaleInfoJson() {
        JSONObject out = new JSONObject();
        try {
            String tsIp = "";
            String tsIface = "";
            Enumeration<NetworkInterface> ifaces = NetworkInterface.getNetworkInterfaces();
            while (ifaces != null && ifaces.hasMoreElements()) {
                NetworkInterface ni = ifaces.nextElement();
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InterfaceAddress ia : ni.getInterfaceAddresses()) {
                    InetAddress addr = ia.getAddress();
                    if (addr == null) continue;
                    byte[] raw = addr.getAddress();
                    if (raw != null && raw.length == 4) {
                        int b0 = raw[0] & 0xFF;
                        int b1 = raw[1] & 0xFF;
                        // Tailscale CGNAT 100.64.0.0/10 (100.64.x.x - 100.127.x.x)
                        if (b0 == 100 && b1 >= 64 && b1 <= 127) {
                            tsIp = addr.getHostAddress();
                            tsIface = ni.getName();
                            break;
                        }
                    }
                }
                if (!tsIp.isEmpty()) break;
            }
            out.put("active", !tsIp.isEmpty());
            out.put("ip", tsIp);
            out.put("iface", tsIface);
        } catch (Exception e) {
            try { out.put("active", false); out.put("ip", ""); } catch (Exception ignored) {}
        }
        return out.toString();
    }

    /** Wi-Fi ve Tailscale (Subnet Router / hedefli broadcast) üzerinden Wake-on-LAN Magic Packet gönderir. */
    public static String sendWakeOnLan(String macStr, String broadcastIp) {
        return sendWakeOnLan(macStr, broadcastIp, "");
    }

    public static String sendWakeOnLan(String macStr, String broadcastIp, String tailscaleTarget) {
        try {
            if (macStr == null || macStr.trim().isEmpty()) {
                return "PC MAC adresi kayıtlı değil. Ayarlar'dan MAC adresini girin veya PC açıkken bir kez bağlanın.";
            }
            String cleanMac = macStr.trim().replace("-", ":").toUpperCase(Locale.US);
            if (!cleanMac.matches("^([0-9A-F]{2}:){5}[0-9A-F]{2}$")) {
                return "Geçersiz MAC adresi formatı (ör. AA:BB:CC:DD:EE:FF).";
            }
            String[] hex = cleanMac.split(":");
            byte[] macBytes = new byte[6];
            for (int i = 0; i < 6; i++) {
                macBytes[i] = (byte) Integer.parseInt(hex[i], 16);
            }
            byte[] packetBytes = new byte[6 + 16 * 6];
            for (int i = 0; i < 6; i++) packetBytes[i] = (byte) 0xff;
            for (int i = 6; i < packetBytes.length; i += 6) {
                System.arraycopy(macBytes, 0, packetBytes, i, 6);
            }

            Set<InetAddress> targets = new LinkedHashSet<>();
            try {
                Enumeration<NetworkInterface> ifaces = NetworkInterface.getNetworkInterfaces();
                while (ifaces != null && ifaces.hasMoreElements()) {
                    NetworkInterface ni = ifaces.nextElement();
                    if (!ni.isUp() || ni.isLoopback()) continue;
                    for (InterfaceAddress ia : ni.getInterfaceAddresses()) {
                        InetAddress bcast = ia.getBroadcast();
                        if (bcast != null) targets.add(bcast);
                    }
                }
            } catch (Exception ignored) {}

            if (broadcastIp != null && !broadcastIp.trim().isEmpty()) {
                for (String item : broadcastIp.split("[,;\\s]+")) {
                    String s = item.trim();
                    if (!s.isEmpty()) {
                        try { targets.add(InetAddress.getByName(s)); } catch (Exception ignored) {}
                    }
                }
            }
            if (tailscaleTarget != null && !tailscaleTarget.trim().isEmpty()) {
                String cleanHost = tailscaleTarget.trim()
                        .replaceFirst("^https?://", "")
                        .replaceFirst("/.*$", "")
                        .replaceFirst(":\\d+$", "");
                if (!cleanHost.isEmpty()) {
                    try { targets.add(InetAddress.getByName(cleanHost)); } catch (Exception ignored) {}
                }
            }
            try { targets.add(InetAddress.getByName("255.255.255.255")); } catch (Exception ignored) {}

            int sent = 0;
            try (DatagramSocket socket = new DatagramSocket()) {
                socket.setBroadcast(true);
                int[] ports = new int[]{9, 7};
                for (int burst = 0; burst < 3; burst++) {
                    for (InetAddress addr : targets) {
                        for (int port : ports) {
                            try {
                                DatagramPacket packet = new DatagramPacket(packetBytes, packetBytes.length, addr, port);
                                socket.send(packet);
                                sent++;
                            } catch (Exception ignored) {}
                        }
                    }
                    if (burst < 2) {
                        try { Thread.sleep(45); } catch (InterruptedException ignored) {}
                    }
                }
            }
            if (sent == 0) {
                return "Wake-on-LAN paketi gönderilemedi (Wi-Fi veya Tailscale bağlantısını kontrol edin).";
            }
            return "Wake-on-LAN Magic Packet gönderildi (" + cleanMac + ", " + sent + " paket, " + targets.size() + " hedef). PC birkaç saniye içinde açılacaktır.";
        } catch (Exception e) {
            return "Wake-on-LAN hatası: " + e.getMessage();
        }
    }
}
