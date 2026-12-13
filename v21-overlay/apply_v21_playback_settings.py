#!/usr/bin/env python3
"""Expose pause-on-mute, long-track resume and disliked-song filtering in Android Settings."""
from pathlib import Path

root = Path(".")
def replace_once(path: str, old: str, new: str, label: str) -> None:
    file = root / path
    source = file.read_text()
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{path}: {label} expected one anchor, found {count}")
    file.write_text(source.replace(old, new, 1))

vm = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SettingsViewModel.kt"
replace_once(vm,
"""    private var _autoCheckUpdate = MutableStateFlow(false)
    val autoCheckUpdate: StateFlow<Boolean> = _autoCheckUpdate
""",
"""    private var _autoCheckUpdate = MutableStateFlow(false)
    val autoCheckUpdate: StateFlow<Boolean> = _autoCheckUpdate
    private val _pauseWhenMuted = MutableStateFlow(false)
    val pauseWhenMuted: StateFlow<Boolean> = _pauseWhenMuted
    private val _resumeLongTracks = MutableStateFlow(true)
    val resumeLongTracks: StateFlow<Boolean> = _resumeLongTracks
    private val _skipDislikedSongs = MutableStateFlow(false)
    val skipDislikedSongs: StateFlow<Boolean> = _skipDislikedSongs
""", "playback preference state")
replace_once(vm,
"""        getUsageStatistics()
        getAIProvider()
""",
"""        getUsageStatistics()
        getPauseWhenMuted()
        getResumeLongTracks()
        getSkipDislikedSongs()
        getAIProvider()
""", "playback preference initialization")
replace_once(vm,
"""    private fun getCanvasCache() {
""",
"""    private fun getPauseWhenMuted() {
        viewModelScope.launch { dataStoreManager.pauseWhenMuted.collect { _pauseWhenMuted.value = it } }
    }

    fun setPauseWhenMuted(enabled: Boolean) {
        viewModelScope.launch { dataStoreManager.setPauseWhenMuted(enabled) }
    }

    private fun getResumeLongTracks() {
        viewModelScope.launch { dataStoreManager.resumeLongTracks.collect { _resumeLongTracks.value = it } }
    }

    fun setResumeLongTracks(enabled: Boolean) {
        viewModelScope.launch { dataStoreManager.setResumeLongTracks(enabled) }
    }

    private fun getSkipDislikedSongs() {
        viewModelScope.launch { dataStoreManager.skipDislikedSongs.collect { _skipDislikedSongs.value = it } }
    }

    fun setSkipDislikedSongs(enabled: Boolean) {
        viewModelScope.launch { dataStoreManager.setSkipDislikedSongs(enabled) }
    }

    private fun getCanvasCache() {
""", "playback preference methods")

screen = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt"
replace_once(screen,
"""import simpmusic.composeapp.generated.resources.skip_silent
""",
"""import simpmusic.composeapp.generated.resources.skip_silent
import simpmusic.composeapp.generated.resources.pause_when_muted
import simpmusic.composeapp.generated.resources.pause_when_muted_description
import simpmusic.composeapp.generated.resources.resume_long_tracks
import simpmusic.composeapp.generated.resources.resume_long_tracks_description
import simpmusic.composeapp.generated.resources.skip_disliked_songs
import simpmusic.composeapp.generated.resources.skip_disliked_songs_description
""", "playback preference string imports")
replace_once(screen,
"""    val autoCheckUpdate by viewModel.autoCheckUpdate.collectAsStateWithLifecycle()
""",
"""    val autoCheckUpdate by viewModel.autoCheckUpdate.collectAsStateWithLifecycle()
    val pauseWhenMuted by viewModel.pauseWhenMuted.collectAsStateWithLifecycle()
    val resumeLongTracks by viewModel.resumeLongTracks.collectAsStateWithLifecycle()
    val skipDislikedSongs by viewModel.skipDislikedSongs.collectAsStateWithLifecycle()
""", "playback preference UI state")
replace_once(screen,
"""                        SettingItem(
                            title = stringResource(Res.string.skip_silent),
                            subtitle = stringResource(Res.string.skip_no_music_part),
                            switch = (skipSilent to { viewModel.setSkipSilent(it) }),
                        )
""",
"""                        SettingItem(
                            title = stringResource(Res.string.skip_silent),
                            subtitle = stringResource(Res.string.skip_no_music_part),
                            switch = (skipSilent to { viewModel.setSkipSilent(it) }),
                        )
                        SettingItem(
                            title = stringResource(Res.string.pause_when_muted),
                            subtitle = stringResource(Res.string.pause_when_muted_description),
                            switch = (pauseWhenMuted to { viewModel.setPauseWhenMuted(it) }),
                        )
                        SettingItem(
                            title = stringResource(Res.string.resume_long_tracks),
                            subtitle = stringResource(Res.string.resume_long_tracks_description),
                            switch = (resumeLongTracks to { viewModel.setResumeLongTracks(it) }),
                        )
                        SettingItem(
                            title = stringResource(Res.string.skip_disliked_songs),
                            subtitle = stringResource(Res.string.skip_disliked_songs_description),
                            switch = (skipDislikedSongs to { viewModel.setSkipDislikedSongs(it) }),
                        )
""", "playback preference Settings rows")

strings = root / "composeApp/src/commonMain/composeResources/values/strings.xml"
xml = strings.read_text()
resources = {
    "pause_when_muted": "Pause when muted",
    "pause_when_muted_description": "Pause playback when device volume reaches zero and resume when it is raised.",
    "resume_long_tracks": "Resume long tracks",
    "resume_long_tracks_description": "Remember the position of podcasts and long tracks and continue where you stopped.",
    "skip_disliked_songs": "Skip disliked songs",
    "skip_disliked_songs_description": "Automatically move past songs marked as disliked when they are reached in a queue.",
}
for name, value in resources.items():
    if f'name="{name}"' not in xml:
        xml = xml.replace("</resources>", f'    <string name="{name}">{value}</string>\n</resources>', 1)
strings.write_text(xml)
print("Playback preferences are exposed in the Android Audio settings group.")
