package com.bookofprivacy.monitor;

import android.Manifest;
import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.text.DateFormat;
import java.util.Date;
import java.util.Locale;

public class MainActivity extends Activity {
    private static final int REQ_NOTIFY = 41;

    private TextView modeLabel;
    private TextView serverStatus;
    private TextView tunnelStatus;
    private TextView tunnelDetail;
    private TextView lastChecked;
    private TextView paidCount;
    private TextView confirmingCount;
    private TextView waitingCount;
    private TextView invoiceEmpty;
    private LinearLayout invoiceList;
    private Button toggleMonitor;
    private Button checkNow;
    private boolean checking;

    private final BroadcastReceiver updates = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            render(StatusStore.load(MainActivity.this));
            refreshToggle();
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        NotificationHelper.ensureChannels(this);
        bindViews();
        checkNow.setOnClickListener(v -> runCheck());
        findViewById(R.id.settings).setOnClickListener(v ->
                startActivity(new Intent(this, SettingsActivity.class)));
        toggleMonitor.setOnClickListener(v -> toggleMonitor());
        requestNotificationPermission();
        render(StatusStore.load(this));
        refreshToggle();
        if (Prefs.monitorEnabled(this)) {
            startMonitorService(false);
        }
        runCheck();
    }

    @Override
    protected void onResume() {
        super.onResume();
        IntentFilter filter = new IntentFilter(MonitorService.BROADCAST_UPDATED);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(updates, filter, Context.RECEIVER_NOT_EXPORTED);
        } else {
            registerReceiver(updates, filter);
        }
        render(StatusStore.load(this));
        refreshToggle();
    }

    @Override
    protected void onPause() {
        super.onPause();
        try {
            unregisterReceiver(updates);
        } catch (IllegalArgumentException ignored) {
        }
    }

    private void bindViews() {
        modeLabel = findViewById(R.id.mode_label);
        serverStatus = findViewById(R.id.server_status);
        tunnelStatus = findViewById(R.id.tunnel_status);
        tunnelDetail = findViewById(R.id.tunnel_detail);
        lastChecked = findViewById(R.id.last_checked);
        paidCount = findViewById(R.id.paid_count);
        confirmingCount = findViewById(R.id.confirming_count);
        waitingCount = findViewById(R.id.waiting_count);
        invoiceEmpty = findViewById(R.id.invoice_empty);
        invoiceList = findViewById(R.id.invoice_list);
        toggleMonitor = findViewById(R.id.toggle_monitor);
        checkNow = findViewById(R.id.check_now);
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFY);
        }
    }

    private void toggleMonitor() {
        if (Prefs.monitorEnabled(this)) {
            Prefs.setMonitorEnabled(this, false);
            Intent stop = new Intent(this, MonitorService.class);
            stop.setAction(MonitorService.ACTION_STOP);
            startService(stop);
            stopService(new Intent(this, MonitorService.class));
        } else {
            requestNotificationPermission();
            Prefs.setMonitorEnabled(this, true);
            startMonitorService(false);
        }
        refreshToggle();
    }

    private void startMonitorService(boolean checkNow) {
        Intent service = new Intent(this, MonitorService.class);
        if (checkNow) {
            service.setAction(MonitorService.ACTION_CHECK);
        }
        if (Build.VERSION.SDK_INT >= 26) {
            startForegroundService(service);
        } else {
            startService(service);
        }
    }

    private void refreshToggle() {
        toggleMonitor.setText(Prefs.monitorEnabled(this)
                ? R.string.stop_monitor
                : R.string.start_monitor);
    }

    private void runCheck() {
        if (checking) {
            return;
        }
        checking = true;
        checkNow.setEnabled(false);
        checkNow.setText("Checking…");
        new Thread(() -> {
            MonitorSnapshot snapshot = MonitorEngine.check(this);
            AlertCenter.process(this, snapshot);
            runOnUiThread(() -> {
                checking = false;
                checkNow.setEnabled(true);
                checkNow.setText(R.string.check_now);
                render(snapshot);
            });
        }, "bop-check").start();
    }

    private void render(MonitorSnapshot snapshot) {
        if (snapshot == null) {
            return;
        }
        modeLabel.setText(snapshot.modeNote);
        setStatus(serverStatus, snapshot.serverOk, getString(R.string.online), getString(R.string.down));
        setStatus(tunnelStatus, snapshot.tunnelOk, getString(R.string.connected), getString(R.string.disconnected));
        if (snapshot.tunnelOk) {
            tunnelDetail.setText("Windows D: drive / BasicSwapFresh ngrok RPC is reachable.");
        } else {
            String detail = snapshot.tunnelError == null || snapshot.tunnelError.isEmpty()
                    ? "Windows D: drive / ngrok wallet RPC tunnel is disconnected."
                    : snapshot.tunnelError;
            tunnelDetail.setText(detail);
        }
        if (snapshot.checkedAtMs > 0) {
            lastChecked.setText(getString(R.string.last_checked) + ": "
                    + DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.MEDIUM)
                    .format(new Date(snapshot.checkedAtMs)));
        }
        paidCount.setText(countText(snapshot.paidCount));
        confirmingCount.setText(countText(snapshot.confirmingCount));
        waitingCount.setText(countText(snapshot.waitingCount));
        invoiceList.removeAllViews();
        if (snapshot.invoices.isEmpty()) {
            invoiceEmpty.setVisibility(View.VISIBLE);
            invoiceEmpty.setText(snapshot.paymentsAvailable
                    ? "No invoices recorded yet."
                    : getString(R.string.no_invoices));
        } else {
            invoiceEmpty.setVisibility(View.GONE);
            for (Invoice invoice : snapshot.invoices) {
                invoiceList.addView(invoiceRow(invoice));
            }
        }
    }

    private View invoiceRow(Invoice invoice) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.VERTICAL);
        row.setBackgroundResource(R.drawable.card_bg);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        );
        params.bottomMargin = dp(8);
        row.setLayoutParams(params);

        TextView title = new TextView(this);
        title.setTextColor(Color.parseColor("#E8EEF7"));
        title.setTextSize(16);
        title.setText(String.format(Locale.US, "%.4f XMR   %s", invoice.amountXmr, invoice.stage));

        TextView meta = new TextView(this);
        meta.setTextColor(Color.parseColor("#9AA6B2"));
        meta.setTextSize(13);
        meta.setText(invoice.shortId() + "  ·  " + invoice.confirmations + "/"
                + invoice.requiredConfirmations + " confirmations");

        row.addView(title);
        row.addView(meta);
        return row;
    }

    private void setStatus(TextView view, boolean ok, String good, String bad) {
        view.setText(ok ? good : bad);
        view.setTextColor(Color.parseColor(ok ? "#3DDC97" : "#FF6B6B"));
    }

    private String countText(int value) {
        return value < 0 ? "—" : String.valueOf(value);
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
