package com.vorionrobotics.vorion;

import android.app.Notification;
import android.content.Intent;
import android.os.Bundle;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/**
 * Seçili izinli uygulamalardan (WhatsApp, Gmail, Telegram) gelen bildirim özetlerini
 * masaüstü maskotuna iletmek üzere güvenli şekilde yakalar (banka/OTP uygulamaları hariçtir).
 */
public class VorionNotificationListener extends NotificationListenerService {
    private static final Set<String> ALLOWED_PACKAGES = new HashSet<>(Arrays.asList(
            "com.whatsapp",
            "com.google.android.gm",
            "org.telegram.messenger"
    ));

    @Override
    public void onNotificationPosted(StatusBarNotification sbn) {
        if (sbn == null) return;
        String pkg = sbn.getPackageName();
        if (pkg == null || !ALLOWED_PACKAGES.contains(pkg)) return;
        Notification n = sbn.getNotification();
        if (n == null || n.extras == null) return;
        Bundle extras = n.extras;
        CharSequence titleCs = extras.getCharSequence(Notification.EXTRA_TITLE);
        CharSequence textCs = extras.getCharSequence(Notification.EXTRA_TEXT);
        String title = titleCs != null ? titleCs.toString() : "";
        String text = textCs != null ? textCs.toString() : "";
        if (title.isEmpty() && text.isEmpty()) return;

        // OTP / doğrulama kodu içeren bildirimleri gizlilik için iletme
        String low = (title + " " + text).toLowerCase();
        if (low.contains("doğrulama kodu") || low.contains("verification code") || low.contains("otp")) {
            return;
        }
        Intent bcast = new Intent("com.vorionrobotics.vorion.NOTIF_BRIDGE");
        bcast.setPackage(getPackageName());
        bcast.putExtra("pkg", pkg);
        bcast.putExtra("title", title);
        bcast.putExtra("text", text.length() > 160 ? text.substring(0, 160) : text);
        sendBroadcast(bcast);
    }
}
