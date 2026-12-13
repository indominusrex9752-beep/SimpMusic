#!/usr/bin/env python3
"""Keep newly added YouTube playlist entries first without rewriting existing manual order."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/PlaylistViewModel.kt")
source = path.read_text()

old_load = """            ).onSuccess { entries ->
                _tracks.value = entries.map { it.first }
                youtubePlaylistEntryIds = entries.map { it.second }
                _tracksListState.value = ListState.PAGINATION_EXHAUST
                _youtubePlaylistEditReady.value = true
"""
new_load = """            ).onSuccess { entries ->
                val orderedEntries = moveNewYouTubePlaylistEntriesFirst(playlistId, entries)
                _tracks.value = orderedEntries.map { it.first }
                youtubePlaylistEntryIds = orderedEntries.map { it.second }
                _tracksListState.value = ListState.PAGINATION_EXHAUST
                _youtubePlaylistEditReady.value = true
"""
if source.count(old_load) != 1:
    raise SystemExit(f"Editable playlist load anchor expected once, found {source.count(old_load)}")
source = source.replace(old_load, new_load, 1)

stale_comment = """    /**
     * Persists one reorder operation after the drag ends. A failed request reloads YouTube's displayed playlist order so the UI cannot silently drift.
     */"""
correct_comment = """    /**
     * Persists one reorder operation after the drag ends. The UI is updated only after success,
     * so a failed request leaves the displayed order unchanged.
     */"""
if source.count(stale_comment) != 1:
    raise SystemExit(f"Manual reorder comment anchor expected once, found {source.count(stale_comment)}")
source = source.replace(stale_comment, correct_comment, 1)

method_anchor = """    private suspend fun saveEditedPlaylistSnapshot(editedTracks: List<Track>) {
"""
method = """    /**
     * YouTube switches a playlist to manual ordering after a drag. Preserve that existing order,
     * but place entries that were added since our last snapshot before the first existing entry.
     * Count video IDs rather than using a set so duplicate copies remain distinct; setVideoId is
     * the remote identity used for each one-entry move.
     */
    private suspend fun moveNewYouTubePlaylistEntriesFirst(
        playlistId: String,
        entries: List<Pair<Track, String>>,
    ): List<Pair<Track, String>> {
        var snapshot = _playlistEntity.value
        var attempts = 0
        while (snapshot == null && attempts < 5) {
            snapshot =
                playlistRepository.getPlaylist(playlistId).firstOrNull()
                    ?: playlistRepository.getPlaylist(playlistId.removePrefix("VL")).firstOrNull()
            if (snapshot == null) delay(200)
            attempts++
        }
        val loadedSnapshot = snapshot ?: return entries
        _playlistEntity.value = loadedSnapshot
        val previousTracks = loadedSnapshot.tracks
        // Older snapshots may contain only the first continuation page. Establish a complete
        // baseline first; never mistake the rest of a large playlist for newly-added entries.
        if (
            previousTracks == null ||
            previousTracks.size < loadedSnapshot.trackCount ||
            (loadedSnapshot.trackCount <= 0 && previousTracks.size < entries.size)
        ) {
            runCatching { saveEditedPlaylistSnapshot(entries.map { it.first }) }
                .onFailure { error -> Logger.e(tag, "Unable to establish complete playlist snapshot: ${error.message}") }
            return entries
        }

        val remainingCounts = previousTracks.groupingBy { it }.eachCount().toMutableMap()
        val newEntries = mutableListOf<Pair<Track, String>>()
        entries.forEach { entry ->
            val videoId = entry.first.videoId
            val remaining = remainingCounts[videoId] ?: 0
            if (remaining > 0) {
                remainingCounts[videoId] = remaining - 1
            } else {
                newEntries += entry
            }
        }

        val newEntryIds = newEntries.map { it.second }.toSet()
        val firstExistingId = entries.firstOrNull { it.second !in newEntryIds }?.second
        val ordered = entries.toMutableList()
        var complete = true

        if (firstExistingId != null) {
            for (newEntry in newEntries) {
                val currentIndex = ordered.indexOfFirst { it.second == newEntry.second }
                val existingIndex = ordered.indexOfFirst { it.second == firstExistingId }
                // Already in the new-entry prefix: leave it in place to preserve relative order.
                if (currentIndex > existingIndex && existingIndex >= 0) {
                    val result = playlistRepository.moveYouTubePlaylistItem(
                        playlistId,
                        newEntry.second,
                        firstExistingId,
                    )
                    if (result.isFailure) {
                        val error = result.exceptionOrNull()
                        Logger.e(tag, "Unable to move newly added YouTube playlist entry: ${error?.message}")
                        makeToast("Couldn't move new songs to the top")
                        complete = false
                        break
                    }
                    val moved = ordered.removeAt(currentIndex)
                    val successorIndex = ordered.indexOfFirst { it.second == firstExistingId }
                    if (successorIndex >= 0) {
                        ordered.add(successorIndex, moved)
                    } else {
                        ordered.add(moved)
                    }
                }
            }
        }

        // Save only after every remote move succeeded. A partial failure can be retried next open.
        if (complete) {
            runCatching { saveEditedPlaylistSnapshot(ordered.map { it.first }) }
                .onFailure { error -> Logger.e(tag, "Unable to save YouTube playlist order snapshot: ${error.message}") }
        }
        return ordered
    }

"""
if source.count(method_anchor) != 1:
    raise SystemExit(f"Snapshot helper anchor expected once, found {source.count(method_anchor)}")
source = source.replace(method_anchor, method + method_anchor, 1)
path.write_text(source)
print("New YouTube playlist entries are promoted individually; existing manual order and duplicate entries are preserved.")
