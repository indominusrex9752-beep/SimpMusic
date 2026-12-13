package com.maxrave.simpmusic.cloudsync

interface CloudSyncManualSync {
    fun scheduleManualSync()
    fun syncManual(onStatus: (String) -> Unit)
}

