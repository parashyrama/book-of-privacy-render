package com.bookofprivacy.monitor;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

final class StatusStore {
    private StatusStore() {}

    static void save(Context context, MonitorSnapshot snapshot) {
        try {
            JSONObject json = new JSONObject();
            json.put("server_ok", snapshot.serverOk);
            json.put("tunnel_ok", snapshot.tunnelOk);
            json.put("full_mode", snapshot.fullMode);
            json.put("payments_available", snapshot.paymentsAvailable);
            json.put("tunnel_error", snapshot.tunnelError);
            json.put("mode_note", snapshot.modeNote);
            json.put("checked_at_ms", snapshot.checkedAtMs);
            json.put("paid_count", snapshot.paidCount);
            json.put("confirming_count", snapshot.confirmingCount);
            json.put("waiting_count", snapshot.waitingCount);
            JSONArray invoices = new JSONArray();
            for (Invoice invoice : snapshot.invoices) {
                JSONObject item = new JSONObject();
                item.put("id", invoice.id);
                item.put("amount_xmr", invoice.amountXmr);
                item.put("stage", invoice.stage);
                item.put("confirmations", invoice.confirmations);
                item.put("required_confirmations", invoice.requiredConfirmations);
                item.put("paid", invoice.paid);
                invoices.put(item);
            }
            json.put("invoices", invoices);
            Prefs.get(context).edit().putString("last_snapshot", json.toString()).apply();
        } catch (Exception ignored) {
        }
    }

    static MonitorSnapshot load(Context context) {
        SharedPreferences prefs = Prefs.get(context);
        String raw = prefs.getString("last_snapshot", "");
        if (raw == null || raw.isEmpty()) {
            return null;
        }
        try {
            JSONObject json = new JSONObject(raw);
            MonitorSnapshot snapshot = new MonitorSnapshot();
            snapshot.serverOk = json.optBoolean("server_ok");
            snapshot.tunnelOk = json.optBoolean("tunnel_ok");
            snapshot.fullMode = json.optBoolean("full_mode");
            snapshot.paymentsAvailable = json.optBoolean("payments_available");
            snapshot.tunnelError = json.optString("tunnel_error", "");
            snapshot.modeNote = json.optString("mode_note", "");
            snapshot.checkedAtMs = json.optLong("checked_at_ms", 0);
            snapshot.paidCount = json.optInt("paid_count", -1);
            snapshot.confirmingCount = json.optInt("confirming_count", -1);
            snapshot.waitingCount = json.optInt("waiting_count", -1);
            JSONArray invoices = json.optJSONArray("invoices");
            if (invoices != null) {
                for (int i = 0; i < invoices.length(); i++) {
                    JSONObject item = invoices.optJSONObject(i);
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
            return snapshot;
        } catch (Exception ignored) {
            return null;
        }
    }
}
