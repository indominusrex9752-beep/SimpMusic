from pathlib import Path

path = Path("core/data/src/androidMain/kotlin/com/maxrave/data/mediaservice/MediaServiceHandlerImpl.kt")
source = path.read_text()

old = """            val trackingEnabled = dataStoreManager.localTrackingEnabled.first() == TRUE
            if (!trackingEnabled) {
                return@launch
            }
"""
new = """            // Playback events are the canonical local record used by both Insights and SimpCloud.
            // Local tracking is a separate preference and must not suppress cloud history uploads.
            val trackingEnabled = dataStoreManager.localTrackingEnabled.first() == TRUE
            Logger.d(TAG, "Recording playback event for local Insights/SimpCloud (localTrackingEnabled=$trackingEnabled)")
            val listenedSeconds = currentPositionMillis / 1000
            if (listenedSeconds < 30) {
                Logger.d(TAG, "Not enough listening time for ${song.title}; 30-second threshold not reached")
                return@launch
            }
"""
count = source.count(old)
if count != 1:
    raise SystemExit(f"Expected exactly one V21 playback tracking gate, found {count}; refusing an unsafe edit.")

source = source.replace(old, new, 1)

# V21 Insights and SimpCloud count a play after 30 seconds, not after 20% of track
# duration. The latter made long tracks require far more than the agreed threshold.
old_percent_gate = """            if (percent < 0.2f) {
                Logger.d(TAG, "Not enough listening time for ${song.title}, skipping tracking")
                return@launch
            }
"""
percent_gate_count = source.count(old_percent_gate)
if percent_gate_count > 1:
    raise SystemExit(f"Expected at most one legacy 20-percent play gate, found {percent_gate_count}")
if percent_gate_count == 1:
    source = source.replace(old_percent_gate, "", 1)
# Some V17 history-upsert patch revisions already removed the legacy percentage
# gate. In that case there is nothing to remove; the 30-second threshold below
# remains the single authoritative play-count threshold.
if "if (listenedSeconds < 30)" not in source:
    raise SystemExit("The 30-second play threshold is missing from the playback recorder.")
if "if (percent < 0.2f)" in source:
    raise SystemExit("The old 20-percent listening threshold remains in the playback recorder.")
if "if (!trackingEnabled)" in source:
    raise SystemExit("A localTrackingEnabled early-return gate remains in the playback recorder.")
if "Recording playback event for local Insights/SimpCloud" not in source:
    raise SystemExit("Independent SimpCloud playback tracking marker is missing.")

# Restoring/rebuilding the saved queue emits PLAYLIST_CHANGED transitions even though
# the previous paused item was not actually listened to again. Do not treat those
# structural player updates as completed listening sessions.
old_transition = """        if (currentState is SimpleMediaState.Progress &&
            lastPlayed != null &&"""
new_transition = """        if (reason != PlayerConstants.MEDIA_ITEM_TRANSITION_REASON_PLAYLIST_CHANGED &&
            currentState is SimpleMediaState.Progress &&
            lastPlayed != null &&"""
if source.count(old_transition) != 1:
    raise SystemExit("Could not uniquely locate the playback transition recorder guard.")
source = source.replace(old_transition, new_transition, 1)
if "reason != PlayerConstants.MEDIA_ITEM_TRANSITION_REASON_PLAYLIST_CHANGED" not in source:
    raise SystemExit("Playback restore transition guard verification failed.")

path.write_text(source)

# Keep the latest persisted-playback signal available to the Android upload observer.
# The launch sync already performs a catch-up, and replay=1 closes the small race where
# a playback event is committed just before the application collector starts observing.
signal_path = Path("core/data/src/commonMain/kotlin/com/maxrave/data/librarysync/PlaybackSyncSignal.kt")
signal_source = signal_path.read_text()
old_signal = "private val mutableEvents = MutableSharedFlow<Unit>(extraBufferCapacity = 1)"
new_signal = "private val mutableEvents = MutableSharedFlow<Unit>(replay = 1, extraBufferCapacity = 1)"
if new_signal not in signal_source:
    if signal_source.count(old_signal) != 1:
        raise SystemExit("Could not uniquely locate PlaybackSyncSignal buffer declaration.")
    signal_source = signal_source.replace(old_signal, new_signal, 1)
signal_path.write_text(signal_source)
if new_signal not in signal_path.read_text():
    raise SystemExit("PlaybackSyncSignal replay buffer verification failed.")

print("Restored V20-independent playback-event recording and reliable SimpCloud upload signaling.")
