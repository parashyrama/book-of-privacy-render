package com.bookofprivacy.monitor;

import java.util.ArrayList;
import java.util.List;

final class MonitorSnapshot {
    boolean serverOk;
    boolean tunnelOk;
    boolean fullMode;
    boolean paymentsAvailable;
    String tunnelError = "";
    String modeNote = "";
    long checkedAtMs;
    int paidCount = -1;
    int confirmingCount = -1;
    int waitingCount = -1;
    final List<Invoice> invoices = new ArrayList<>();
}
