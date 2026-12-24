package com.bookofprivacy.monitor;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

final class MonitorEngine {
    private static final String RPC_BODY = "{\"jsonrpc\":\"2.0\",\"id\":\"monitor\",\"method\":\"get_version\"}";

    private MonitorEngine() {}

    static MonitorSnapshot check(Context context) {
        MonitorSnapshot snapshot = new MonitorSnapshot();
        snapshot.checkedAtMs = System.currentTimeMillis();
        String token = Prefs.monitorToken(context);
        if (!token.isEmpty()) {
            HttpIo.Response monitor = HttpIo.get(Prefs.serverUrl(context) + "/api/monitor/status", token, 12000);
            if (!monitor.failed() && monitor.code == 200) {
                if (parseMonitor(monitor.body, snapshot)) {
                    snapshot.fullMode = true;
                    snapshot.paymentsAvailable = true;
                    snapshot.modeNote = "Full monitor mode: payments, server, and D: drive tunnel.";
                    return snapshot;
                }
            }
            if (!monitor.failed() && monitor.code == 401) {
                snapshot.modeNote = "Monitor Token was rejected. Using health checks until the token matches.";
            } else if (!monitor.failed() && monitor.code != 404) {
                snapshot.modeNote = "Monitor endpoint returned HTTP " + monitor.code + ". Using health checks.";
            }
        }
        fallback(context, snapshot);
        return snapshot;
    }

    private static void fallback(Context context, MonitorSnapshot snapshot) {
        snapshot.fullMode = false;
        snapshot.paymentsAvailable = false;
        if (snapshot.modeNote == null || snapshot.modeNote.isEmpty()) {
            snapshot.modeNote = "Health-check mode: server and D: drive tunnel only. Payment alerts need a Monitor Token.";
        }
        HttpIo.Response health = HttpIo.get(Prefs.serverUrl(context) + "/healthz", null, 12000);
        snapshot.serverOk = !health.failed() && health.code == 200;
        HttpIo.Response tunnel = HttpIo.postJson(Prefs.tunnelUrl(context), RPC_BODY, 8000);
        snapshot.tunnelOk = tunnelConnected(tunnel);
        if (!snapshot.tunnelOk) {
            snapshot.tunnelError = tunnel.failed()
                    ? tunnel.error
                    : ("HTTP " + tunnel.code);
        }
        snapshot.paidCount = -1;
        snapshot.confirmingCount = -1;
        snapshot.waitingCount = -1;
    }

    static boolean tunnelConnected(HttpIo.Response tunnel) {
        if (tunnel.failed()) {
            return false;
        }
        return tunnel.code == 200 || tunnel.code == 401 || tunnel.code == 405;
    }

    private static boolean parseMonitor(String body, MonitorSnapshot snapshot) {
        try {
            JSONObject json = new JSONObject(body);
            snapshot.serverOk = json.optBoolean("server_ok", true);
            snapshot.tunnelOk = json.optBoolean("tunnel_ok", false);
            snapshot.tunnelError = json.isNull("tunnel_error") ? "" : json.optString("tunnel_error", "");
            JSONObject summary = json.optJSONObject("summary");
            if (summary != null) {
                snapshot.paidCount = summary.optInt("paid_count", 0);
                snapshot.confirmingCount = summary.optInt("confirming_count", 0);
                snapshot.waitingCount = summary.optInt("waiting_count", 0);
            }
            JSONArray recent = json.optJSONArray("recent_invoices");
            if (recent != null) {
                for (int i = 0; i < recent.length(); i++) {
                    JSONObject item = recent.optJSONObject(i);
                    if (item == null) {
                        continue;
                    }
                    snapshot.invoices.add(new Invoice(
                            item.optString("id", ""),
                            item.optDouble("amount_xmr", 0),
                            item.optString("stage", "waiting"),
                            item.optInt("confirmations", 0),
                            item.optInt("required_confirmations", 10),
                            item.optBoolean("paid", false)
                    ));
                }
            }
            return true;
        } catch (Exception ignored) {
            return false;
        }
    }
}
