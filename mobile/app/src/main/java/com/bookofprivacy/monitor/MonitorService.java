package com.bookofprivacy.monitor;

import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

public class MonitorService extends Service {
    static final String ACTION_STOP = "com.bookofprivacy.monitor.STOP";
    static final String ACTION_CHECK = "com.bookofprivacy.monitor.CHECK";
    static final String BROADCAST_UPDATED = "com.bookofprivacy.monitor.UPDATED";

    private volatile boolean running;
    private Thread worker;
    private PowerManager.WakeLock wakeLock;

    @Override
    public void onCreate() {
        super.onCreate();
        NotificationHelper.ensureChannels(this);
        PowerManager power = (PowerManager) getSystemService(POWER_SERVICE);
        wakeLock = power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "BookOfPrivacyMonitor:poll");
        wakeLock.setReferenceCounted(false);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            Prefs.setMonitorEnabled(this, false);
            stopSelf();
            return START_NOT_STICKY;
        }
        startInForeground("Checking Book of Privacy…");
        Prefs.setMonitorEnabled(this, true);
        startWorker();
        if (intent != null && ACTION_CHECK.equals(intent.getAction()) && worker != null) {
            worker.interrupt();
        }
        return START_STICKY;
    }

    private void startInForeground(String text) {
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(
                    NotificationHelper.STATUS_ID,
                    NotificationHelper.statusNotification(this, text),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            );
        } else {
            startForeground(NotificationHelper.STATUS_ID, NotificationHelper.statusNotification(this, text));
        }
    }

    private synchronized void startWorker() {
        if (running) {
            return;
        }
        running = true;
        worker = new Thread(this::loop, "bop-monitor");
        worker.start();
    }

    private void loop() {
        while (running) {
            try {
                if (wakeLock != null && !wakeLock.isHeld()) {
                    wakeLock.acquire(60_000L);
                }
                MonitorSnapshot snapshot = MonitorEngine.check(this);
                AlertCenter.process(this, snapshot);
                String status = statusLine(snapshot);
                NotificationHelper.updateStatus(this, status);
                sendBroadcast(new Intent(BROADCAST_UPDATED).setPackage(getPackageName()));
            } catch (Exception ignored) {
            } finally {
                if (wakeLock != null && wakeLock.isHeld()) {
                    wakeLock.release();
                }
            }
            int sleepMs = Prefs.pollIntervalSeconds(this) * 1000;
            try {
                Thread.sleep(sleepMs);
            } catch (InterruptedException ignored) {
                // Check Now or settings change: poll immediately.
            }
        }
    }

    static String statusLine(MonitorSnapshot snapshot) {
        String server = snapshot.serverOk ? "Server online" : "Server down";
        String tunnel = snapshot.tunnelOk ? "D: drive connected" : "D: drive disconnected";
        return server + " · " + tunnel;
    }

    @Override
    public void onDestroy() {
        running = false;
        if (worker != null) {
            worker.interrupt();
        }
        if (wakeLock != null && wakeLock.isHeld()) {
            wakeLock.release();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
