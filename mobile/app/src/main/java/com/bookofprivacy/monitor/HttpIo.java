package com.bookofprivacy.monitor;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

final class HttpIo {
    static final class Response {
        final int code;
        final String body;
        final String error;

        Response(int code, String body, String error) {
            this.code = code;
            this.body = body == null ? "" : body;
            this.error = error;
        }

        boolean failed() {
            return error != null;
        }
    }

    private HttpIo() {}

    static Response get(String url, String monitorToken, int timeoutMs) {
        return request("GET", url, monitorToken, null, timeoutMs, false);
    }

    static Response postJson(String url, String json, int timeoutMs) {
        return request("POST", url, null, json, timeoutMs, true);
    }

    private static Response request(
            String method,
            String url,
            String monitorToken,
            String json,
            int timeoutMs,
            boolean tunnel
    ) {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(url).openConnection();
            connection.setConnectTimeout(timeoutMs);
            connection.setReadTimeout(timeoutMs);
            connection.setInstanceFollowRedirects(false);
            connection.setRequestMethod(method);
            connection.setRequestProperty("Accept", "application/json");
            connection.setRequestProperty("User-Agent", "BookOfPrivacyMonitor/1.0");
            if (monitorToken != null && !monitorToken.isEmpty()) {
                connection.setRequestProperty("X-Monitor-Token", monitorToken);
            }
            if (tunnel) {
                connection.setRequestProperty("ngrok-skip-browser-warning", "true");
                connection.setRequestProperty("Content-Type", "application/json");
                connection.setDoOutput(true);
                byte[] payload = (json == null ? "{}" : json).getBytes(StandardCharsets.UTF_8);
                try (OutputStream out = connection.getOutputStream()) {
                    out.write(payload);
                }
            }
            int code = connection.getResponseCode();
            InputStream stream = code >= 400 ? connection.getErrorStream() : connection.getInputStream();
            return new Response(code, readFully(stream), null);
        } catch (Exception error) {
            String message = error.getMessage();
            if (message == null || message.isEmpty()) {
                message = error.getClass().getSimpleName();
            }
            return new Response(-1, "", message);
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    private static String readFully(InputStream stream) throws Exception {
        if (stream == null) {
            return "";
        }
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[4096];
        int read;
        while ((read = stream.read(buffer)) != -1) {
            out.write(buffer, 0, read);
        }
        return out.toString(StandardCharsets.UTF_8.name());
    }
}
