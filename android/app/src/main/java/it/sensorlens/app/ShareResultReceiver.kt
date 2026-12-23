package it.sensorlens.app

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * The chooser writes EXTRA_CHOSEN_COMPONENT into this explicit, non-exported receiver.
 * That is the only signal that the user picked a share target.
 */
class ShareResultReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        ShareEvents.onChosen()
    }
}

object ShareEvents {
    @Volatile
    var onChosen: () -> Unit = {}
}
