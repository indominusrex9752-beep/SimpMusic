package com.maxrave.simpmusic.expect

import android.content.Context
import android.widget.Toast
import com.maxrave.simpmusic.cloudsync.CloudSyncManualSync
import org.koin.mp.KoinPlatform.getKoin

actual fun requestManualCloudSync() {
    val context: Context = getKoin().get()
    getKoin().get<CloudSyncManualSync>().syncManual { message ->
        Toast.makeText(context, message, Toast.LENGTH_LONG).show()
    }
}

