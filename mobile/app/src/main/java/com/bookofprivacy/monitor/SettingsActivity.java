package com.bookofprivacy.monitor;

import android.app.Activity;
import android.os.Bundle;
import android.widget.EditText;
import android.widget.Toast;

public class SettingsActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_settings);
        EditText server = findViewById(R.id.server_url);
        EditText tunnel = findViewById(R.id.tunnel_url);
        EditText token = findViewById(R.id.monitor_token);
        EditText interval = findViewById(R.id.poll_interval);
        server.setText(Prefs.serverUrl(this));
        tunnel.setText(Prefs.tunnelUrl(this));
        token.setText(Prefs.monitorToken(this));
        interval.setText(String.valueOf(Prefs.pollIntervalSeconds(this)));
        findViewById(R.id.save_settings).setOnClickListener(v -> {
            String serverValue = server.getText().toString().trim();
            String tunnelValue = tunnel.getText().toString().trim();
            if (!serverValue.startsWith("https://") || !tunnelValue.startsWith("https://")) {
                Toast.makeText(this, "Server and tunnel URLs must start with https://", Toast.LENGTH_LONG).show();
                return;
            }
            int seconds = Prefs.DEFAULT_INTERVAL;
            try {
                seconds = Integer.parseInt(interval.getText().toString().trim());
            } catch (NumberFormatException ignored) {
            }
            if (seconds < 15) {
                seconds = 15;
            }
            Prefs.saveSettings(this, serverValue, tunnelValue, token.getText().toString(), seconds);
            Toast.makeText(this, "Settings saved", Toast.LENGTH_SHORT).show();
            finish();
        });
    }
}
