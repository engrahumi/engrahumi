package com.engrahumi.tasks;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Keeps the list of upcoming reminders (sent from the web page) and schedules one alarm per reminder.
 * The list is stored so alarms can be re-created after a reboot or an app update.
 */
final class Reminders {
    static final String ACTION_REMIND = "com.engrahumi.tasks.REMIND";
    private static final String PREFS = "reminders";
    private static final String KEY = "list";
    private static final String CHANNEL = "task_reminders";

    private Reminders() {}

    /** Replaces all scheduled reminders with {@code json}: [{id, at, title, body}, ...]. */
    static synchronized void sync(Context c, String json) {
        SharedPreferences p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        for (JSONObject o : parse(p.getString(KEY, "[]"))) cancel(c, o.optString("id"));
        p.edit().putString(KEY, json == null ? "[]" : json).apply();
        scheduleAll(c);
    }

    static synchronized void scheduleAll(Context c) {
        String json = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, "[]");
        long now = System.currentTimeMillis();
        for (JSONObject o : parse(json)) {
            long at = o.optLong("at");
            if (at > now) schedule(c, o.optString("id"), at, o.optString("title"), o.optString("body"));
        }
    }

    private static java.util.List<JSONObject> parse(String json) {
        java.util.List<JSONObject> out = new java.util.ArrayList<>();
        try {
            JSONArray a = new JSONArray(json);
            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.optJSONObject(i);
                if (o != null && o.has("id")) out.add(o);
            }
        } catch (JSONException ignored) { }
        return out;
    }

    private static int immutable() {
        return Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0;
    }

    private static PendingIntent alarmIntent(Context c, String id, String title, String body, int flags) {
        Intent i = new Intent(c, ReminderReceiver.class)
                .setAction(ACTION_REMIND)
                .setData(Uri.parse("abdtask://reminder/" + Uri.encode(id)))   // makes each intent unique
                .putExtra("id", id).putExtra("title", title).putExtra("body", body);
        return PendingIntent.getBroadcast(c, 0, i, flags | immutable());
    }

    private static void schedule(Context c, String id, long at, String title, String body) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        PendingIntent pi = alarmIntent(c, id, title, body, PendingIntent.FLAG_UPDATE_CURRENT);
        try {
            if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) {
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
            } else if (Build.VERSION.SDK_INT >= 23) {
                am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
            } else {
                am.setExact(AlarmManager.RTC_WAKEUP, at, pi);
            }
        } catch (SecurityException e) {
            am.set(AlarmManager.RTC_WAKEUP, at, pi);
        }
    }

    private static void cancel(Context c, String id) {
        PendingIntent pi = alarmIntent(c, id, "", "", PendingIntent.FLAG_NO_CREATE);
        if (pi == null) return;
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.cancel(pi);
        pi.cancel();
    }

    static boolean enabled(Context c) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        return nm == null || Build.VERSION.SDK_INT < 24 || nm.areNotificationsEnabled();
    }

    @SuppressWarnings("deprecation")
    static void show(Context c, String id, String title, String body) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(CHANNEL, "تذكير المهام", NotificationManager.IMPORTANCE_HIGH);
            ch.setDescription("تنبيه بوقت المهام");
            ch.enableVibration(true);
            nm.createNotificationChannel(ch);
            b = new Notification.Builder(c, CHANNEL);
        } else {
            b = new Notification.Builder(c)
                    .setPriority(Notification.PRIORITY_HIGH)
                    .setDefaults(Notification.DEFAULT_ALL);
        }
        Intent open = new Intent(c, MainActivity.class)
                .setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent content = PendingIntent.getActivity(c, id.hashCode(), open,
                PendingIntent.FLAG_UPDATE_CURRENT | immutable());
        b.setSmallIcon(R.drawable.ic_notify)
                .setColor(0xFF4F46E5)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setCategory(Notification.CATEGORY_REMINDER)
                .setWhen(System.currentTimeMillis())
                .setShowWhen(true)
                .setAutoCancel(true)
                .setContentIntent(content);
        try {
            nm.notify(id.hashCode(), b.build());
        } catch (SecurityException ignored) {
            // Notification permission was revoked; nothing to show.
        }
    }
}
