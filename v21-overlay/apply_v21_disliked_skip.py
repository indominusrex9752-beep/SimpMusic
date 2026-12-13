#!/usr/bin/env python3
"""Tell the core disliked-song filter when the user explicitly dislikes the current song."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt")
source = path.read_text()
old = """    fun addToYouTubeDisliked(videoId: String) {
        if (videoId.isEmpty() || _dislikingVideoId.value == videoId) return
        _dislikingVideoId.value = videoId
"""
new = """    fun addToYouTubeDisliked(videoId: String) {
        if (videoId.isEmpty() || _dislikingVideoId.value == videoId) return
        // A song disliked manually should stop receiving the "user chose this" exemption.
        mediaPlayerHandler.onSongDisliked(videoId)
        _dislikingVideoId.value = videoId
"""
if source.count(old) != 1:
    raise SystemExit(f"SharedViewModel dislike handler anchor count: {source.count(old)}")
path.write_text(source.replace(old, new, 1))
print("Manual YouTube dislikes now notify the selected core skip-disliked feature.")
