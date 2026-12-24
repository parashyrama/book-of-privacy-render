package com.bookofprivacy.monitor;

import android.content.Context;
import android.content.SharedPreferences;

import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

final class AlertCenter {
    private AlertCenter() {}

    static void process(Context context, MonitorSnapshot snapshot) {
        SharedPreferences prefs = Prefs.get(context);
        boolean hadServer = prefs.contains("last_server_ok");
        boolean hadTunnel = prefs.contains("last_tunnel_ok");
        boolean lastServer = prefs.getBoolean("last_server_ok", true);
        boolean lastTunnel = prefs.getBoolean("last_tunnel_ok", true);

        if (!snapshot.serverOk && (!hadServer || lastServer)) {
            NotificationHelper.alert(
                    context,
                    2001,
                    "Book of Privacy server down",
                    "The Render server at " + Prefs.serverUrl(context) + " is down."
            );
        } else if (snapshot.serverOk && hadServer && !lastServer) {
            NotificationHelper.alert(
                    context,
                    2003,
                    "Book of Privacy server back online",
                    "The Render server is responding again."
            );
        }

        if (!snapshot.tunnelOk && (!hadTunnel || lastTunnel)) {
            String detail = snapshot.tunnelError == null || snapshot.tunnelError.isEmpty()
                    ? "The Windows D: drive / ngrok wallet RPC tunnel is disconnected."
                    : "The Windows D: drive / ngrok wallet RPC tunnel is disconnected (" + snapshot.tunnelError + ").";
            NotificationHelper.alert(
                    context,
                    2002,
                    "D: drive tunnel disconnected",
                    detail
            );
        } else if (snapshot.tunnelOk && hadTunnel && !lastTunnel) {
            NotificationHelper.alert(
                    context,
                    2004,
                    "D: drive tunnel back online",
                    "The Windows D: drive / BasicSwapFresh wallet RPC tunnel is connected again."
            );
        }

        SharedPreferences.Editor editor = prefs.edit()
                .putBoolean("last_server_ok", snapshot.serverOk)
                .putBoolean("last_tunnel_ok", snapshot.tunnelOk)
                .putLong("last_checked_ms", snapshot.checkedAtMs)
                .putBoolean("last_full_mode", snapshot.fullMode);

        if (snapshot.paymentsAvailable) {
            Set<String> seenConfirming = new HashSet<>(prefs.getStringSet("seen_confirming", new HashSet<String>()));
            Set<String> seenPaid = new HashSet<>(prefs.getStringSet("seen_paid", new HashSet<String>()));
            boolean seeded = prefs.getBoolean("payments_seeded", false);
            int alertIndex = 0;
            for (Invoice invoice : snapshot.invoices) {
                if (invoice.id.isEmpty()) {
                    continue;
                }
                boolean paid = invoice.paid || "paid".equals(invoice.stage);
                boolean confirming = !paid && invoice.isPaymentEvent();
                if (paid && !seenPaid.contains(invoice.id)) {
                    if (seeded) {
                        NotificationHelper.alert(
                                context,
                                3000 + Math.abs(invoice.id.hashCode() % 1000) + alertIndex,
                                "Payment confirmed",
                                formatPayment(invoice, "paid")
                        );
                    }
                    seenPaid.add(invoice.id);
                    seenConfirming.add(invoice.id);
                    alertIndex++;
                } else if (confirming && !seenConfirming.contains(invoice.id) && !seenPaid.contains(invoice.id)) {
                    if (seeded) {
                        NotificationHelper.alert(
                                context,
                                4000 + Math.abs(invoice.id.hashCode() % 1000) + alertIndex,
                                "New payment detected",
                                formatPayment(invoice, "confirming")
                        );
                    }
                    seenConfirming.add(invoice.id);
                    alertIndex++;
                }
            }
            editor.putStringSet("seen_confirming", seenConfirming)
                    .putStringSet("seen_paid", seenPaid)
                    .putBoolean("payments_seeded", true);
        }
        editor.apply();
        StatusStore.save(context, snapshot);
    }

    private static String formatPayment(Invoice invoice, String stage) {
        return String.format(
                Locale.US,
                "%.4f XMR  ·  invoice %s  ·  %s",
                invoice.amountXmr,
                invoice.shortId(),
                stage
        );
    }
}
