package com.engrahumi.tasks;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class ReminderReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        String action = intent.getAction();
        if (Reminders.ACTION_REMIND.equals(action)) {
            String id = intent.getStringExtra("id");
            if (id != null) Reminders.show(c, id, intent.getStringExtra("title"), intent.getStringExtra("body"));
        } else {
            // Boot or app update clears alarms: put them back.
            Reminders.scheduleAll(c);
        }
    }
}
