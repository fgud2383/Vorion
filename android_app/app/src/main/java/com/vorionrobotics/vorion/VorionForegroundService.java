package com.vorionrobotics.vorion;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.os.Build;
import android.os.IBinder;

import androidx.annotation.Nullable;
import androidx.core.app.NotificationCompat;

/**
 * V.O.R.I.O.N v3.9 — Android Doze Mode Koruması (Hafif Foreground Service)
 * Sessiz kalıcı durum bildirimiyle Bildirim Köprüsü ve Bulut Senkronizasyonunun
 * Android pil optimizasyonu tarafından kapatılmasını engeller.
 */
public class VorionForegroundService extends Service {
    private static final String CHANNEL_ID = "vorion_bg_sync";
    private static final int NOTIF_ID = 2101;
    public static final String EXTRA_ACCENT_HEX = "accent_hex";

    @Override
    public void onCreate() {
        super.onCreate();
        ensureChannel();
    }

    private int resolveThemeAccentColor(@Nullable Intent intent) {
        String hex = null;
        try {
            if (intent != null) {
                hex = intent.getStringExtra(EXTRA_ACCENT_HEX);
            }
            if (hex == null || hex.trim().isEmpty()) {
                SecureVault vault = new SecureVault(this);
                hex = vault.getSecret("theme_accent_hex");
            }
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

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        Intent openIntent = new Intent(this, MainActivity.class);
        openIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(
                this, 0, openIntent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        int accentColor = resolveThemeAccentColor(intent);
        Bitmap largeLogo = null;
        try {
            largeLogo = BitmapFactory.decodeResource(getResources(), R.mipmap.ic_launcher);
        } catch (Exception ignored) {}

        NotificationCompat.Builder nb = new NotificationCompat.Builder(this, CHANNEL_ID)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setColor(accentColor)
                .setContentTitle("V.O.R.I.O.N v4.1 Aktif")
                .setContentText("Hibrit bulut senkronizasyonu ve bildirim köprüsü hazır.")
                .setPriority(NotificationCompat.PRIORITY_MIN)
                .setOngoing(true)
                .setSilent(true)
                .setContentIntent(pi);
        if (largeLogo != null) {
            nb.setLargeIcon(largeLogo);
        }
        Notification notif = nb.build();
        startForeground(NOTIF_ID, notif);
        return START_STICKY;
    }

    private void ensureChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                    CHANNEL_ID,
                    "V.O.R.I.O.N Arka Plan Durumu",
                    NotificationManager.IMPORTANCE_MIN
            );
            ch.setShowBadge(false);
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            if (nm != null) nm.createNotificationChannel(ch);
        }
    }

    @Nullable
    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
