package com.bookofprivacy.monitor;

import android.content.Context;
import android.content.SharedPreferences;

final class Prefs {
    static final String NAME = "book_of_privacy_monitor";
    static final String DEFAULT_SERVER = "https://book-of-privacy-render.onrender.com";
    static final String DEFAULT_TUNNEL = "https://reoccupy-sequence-waking.ngrok-free.dev/json_rpc";
    static final int DEFAULT_INTERVAL = 60;

    private Prefs() {}

    static SharedPreferences get(Context context) {
        return context.getApplicationContext().getSharedPreferences(NAME, Context.MODE_PRIVATE);
    }

    static String serverUrl(Context context) {
        return trimSlash(get(context).getString("server_url", DEFAULT_SERVER));
    }

    static String tunnelUrl(Context context) {
        String value = get(context).getString("tunnel_url", DEFAULT_TUNNEL);
        return value == null || value.trim().isEmpty() ? DEFAULT_TUNNEL : value.trim();
    }

    static String monitorToken(Context context) {
        String value = get(context).getString("monitor_token", "");
        return value == null ? "" : value.trim();
    }

    static int pollIntervalSeconds(Context context) {
        int value = get(context).getInt("poll_interval", DEFAULT_INTERVAL);
        if (value < 15) {
            return 15;
        }
        if (value > 3600) {
            return 3600;
        }
        return value;
    }

    static boolean monitorEnabled(Context context) {
        return get(context).getBoolean("monitor_enabled", false);
    }

    static void setMonitorEnabled(Context context, boolean enabled) {
        get(context).edit().putBoolean("monitor_enabled", enabled).apply();
    }

    static void saveSettings(Context context, String server, String tunnel, String token, int interval) {
        get(context).edit()
                .putString("server_url", trimSlash(server))
                .putString("tunnel_url", tunnel == null ? DEFAULT_TUNNEL : tunnel.trim())
                .putString("monitor_token", token == null ? "" : token.trim())
                .putInt("poll_interval", interval)
                .apply();
    }

    static String trimSlash(String value) {
        if (value == null) {
            return DEFAULT_SERVER;
        }
        String trimmed = value.trim();
        while (trimmed.endsWith("/")) {
            trimmed = trimmed.substring(0, trimmed.length() - 1);
        }
        return trimmed.isEmpty() ? DEFAULT_SERVER : trimmed;
    }
}
