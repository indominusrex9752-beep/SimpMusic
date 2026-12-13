package com.maxrave.simpmusic.cloudsync

import android.content.Context
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import java.util.concurrent.atomic.AtomicBoolean
import org.koin.core.component.KoinComponent
import org.koin.core.component.inject

class CloudSyncWorker(
    context: Context,
    parameters: WorkerParameters,
) : CoroutineWorker(context, parameters), KoinComponent {
    private val playbackSync: CloudSyncPlaybackSync by inject()
    private val settingsSync: CloudSyncSettingsSync by inject()

    override suspend fun doWork(): Result =
        try {
            playbackSync.syncNow()
            settingsSync.syncNow()
            Result.success()
        } catch (error: Exception) {
            if (runAttemptCount < 5) Result.retry() else Result.failure()
        }
}

class CloudSyncAutoSync(context: Context) : CloudSyncManualSync, KoinComponent {
    private val playbackSync: CloudSyncPlaybackSync by inject()
    private val settingsSync: CloudSyncSettingsSync by inject()
    private val workManager = WorkManager.getInstance(context.applicationContext)
    private val manualSyncInProgress = AtomicBoolean(false)
    private val manualSyncScope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val network = Constraints.Builder()
        .setRequiredNetworkType(NetworkType.CONNECTED)
        .build()

    fun scheduleLaunchSync() = enqueueSync()

    fun schedulePlaybackSync() = enqueueSync()

    fun scheduleRealtimeSync() = enqueueSync()

    override fun scheduleManualSync() = enqueueSync()

    override fun syncManual(onStatus: (String) -> Unit) {
        if (!manualSyncInProgress.compareAndSet(false, true)) {
            onStatus("A SimpCloud sync is already running.")
            return
        }
        onStatus("SimpCloud: Syncing now…")
        manualSyncScope.launch {
            try {
                val result = playbackSync.syncNow()
                settingsSync.syncNow()
                onStatus("SimpCloud sync complete: ${result.uploaded} uploaded, ${result.downloaded} downloaded.")
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                val message = error.message?.take(150) ?: "Please try again."
                onStatus("SimpCloud sync failed: $message")
            } finally {
                manualSyncInProgress.set(false)
            }
        }
    }

    fun observeSettings(scope: CoroutineScope) {
        settingsSync.observeChanges(scope) { enqueueSync() }
    }

    private fun enqueueSync() {
        val request = OneTimeWorkRequestBuilder<CloudSyncWorker>()
            .setConstraints(network)
            .build()
        workManager.enqueueUniqueWork(
            SYNC_WORK,
            ExistingWorkPolicy.APPEND_OR_REPLACE,
            request,
        )
    }

    private companion object {
        const val SYNC_WORK = "simpcloud_sync"
    }
}

