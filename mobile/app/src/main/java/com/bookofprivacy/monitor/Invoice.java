package com.bookofprivacy.monitor;

final class Invoice {
    final String id;
    final double amountXmr;
    final String stage;
    final int confirmations;
    final int requiredConfirmations;
    final boolean paid;

    Invoice(String id, double amountXmr, String stage, int confirmations, int requiredConfirmations, boolean paid) {
        this.id = id == null ? "" : id;
        this.amountXmr = amountXmr;
        this.stage = stage == null ? "waiting" : stage;
        this.confirmations = confirmations;
        this.requiredConfirmations = requiredConfirmations;
        this.paid = paid;
    }

    String shortId() {
        if (id.length() <= 10) {
            return id;
        }
        return id.substring(0, 6) + "…" + id.substring(id.length() - 4);
    }

    boolean isPaymentEvent() {
        return paid || "paid".equals(stage) || "confirming".equals(stage) || "detected".equals(stage);
    }
}
