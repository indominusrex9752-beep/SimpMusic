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
if "if (!trackingEnabled)" in source:
    raise SystemExit("A localTrackingEnabled early-return gate remains in the playback recorder.")
if "Recording playback event for local Insights/SimpCloud" not in source:
    raise SystemExit("Independent SimpCloud playback tracking marker is missing.")

path.write_text(source)
print("Restored V20-independent playback-event recording for Insights and SimpCloud.")
