#!/usr/bin/env python3
"""Add the official usage-statistics opt-out with a minimal, non-content telemetry surface."""
from pathlib import Path
import shutil

root = Path(".")
def replace_once(path: str, old: str, new: str, label: str) -> None:
    file = root / path
    source = file.read_text()
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{path}: {label} expected one anchor, found {count}")
    file.write_text(source.replace(old, new, 1))

# Android Sentry sink: no default PII. Crash reports remain independent of the usage-statistics switch.
crash_source = root / "v21-overlay/Crashlytics.telemetry.kt"
crash_target = root / "crashlytics/src/main/java/org/simpmusic/crashlytics/Crashlytics.kt"
if not crash_source.is_file():
    raise SystemExit("Android telemetry sink source is missing")
shutil.copyfile(crash_source, crash_target)

settings_vm = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SettingsViewModel.kt"
replace_once(
    settings_vm,
    'const val LYRICS_BACKGROUND_PULSE_KEY = "lyrics_background_pulse"\n',
    'const val LYRICS_BACKGROUND_PULSE_KEY = "lyrics_background_pulse"\n'
    'const val USAGE_STATISTICS_KEY = "usage_statistics"\n',
    "usage statistics key",
)
replace_once(
    settings_vm,
    "    private var _autoCheckUpdate = MutableStateFlow(false)\n    val autoCheckUpdate: StateFlow<Boolean> = _autoCheckUpdate\n",
    "    private var _autoCheckUpdate = MutableStateFlow(false)\n"
    "    val autoCheckUpdate: StateFlow<Boolean> = _autoCheckUpdate\n"
    "    private val _usageStatistics = MutableStateFlow(true)\n"
    "    val usageStatistics: StateFlow<Boolean> = _usageStatistics\n",
    "usage statistics state",
)
replace_once(
    settings_vm,
    "        getCanvasCache()\n        getAutoCheckUpdate()\n        getAIProvider()\n",
    "        getCanvasCache()\n        getAutoCheckUpdate()\n        getUsageStatistics()\n        getAIProvider()\n",
    "usage statistics initialization",
)
replace_once(
    settings_vm,
    "    private fun getAutoCheckUpdate() {\n",
    """    private fun getUsageStatistics() {
        viewModelScope.launch {
            dataStoreManager.getString(USAGE_STATISTICS_KEY).collect { enabled ->
                _usageStatistics.value = enabled != DataStoreManager.FALSE
            }
        }
    }

    fun setUsageStatistics(enabled: Boolean) {
        viewModelScope.launch {
            dataStoreManager.putString(USAGE_STATISTICS_KEY, if (enabled) DataStoreManager.TRUE else DataStoreManager.FALSE)
        }
    }

    private fun getAutoCheckUpdate() {
""",
    "usage statistics setter",
)

settings_screen = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt"
replace_once(
    settings_screen,
    "    val autoCheckUpdate by viewModel.autoCheckUpdate.collectAsStateWithLifecycle()\n",
    "    val autoCheckUpdate by viewModel.autoCheckUpdate.collectAsStateWithLifecycle()\n"
    "    val usageStatistics by viewModel.usageStatistics.collectAsStateWithLifecycle()\n",
    "usage statistics UI state",
)
replace_once(
    settings_screen,
    "import simpmusic.composeapp.generated.resources.theme_mode_light\n",
    "import simpmusic.composeapp.generated.resources.theme_mode_light\n"
    "import simpmusic.composeapp.generated.resources.usage_statistics\n"
    "import simpmusic.composeapp.generated.resources.usage_statistics_description\n"
    "import com.maxrave.domain.utils.Telemetry\n",
    "usage statistics UI strings",
)
replace_once(
    settings_screen,
    """                        SettingItem(
                            title = stringResource(Res.string.use_system_font),
                            subtitle = stringResource(Res.string.use_system_font_description),
                            smallSubtitle = true,
                            switch = (useSystemFont to { viewModel.setSystemFont(it) }),
                        )
""",
    """                        SettingItem(
                            title = stringResource(Res.string.use_system_font),
                            subtitle = stringResource(Res.string.use_system_font_description),
                            smallSubtitle = true,
                            switch = (useSystemFont to { viewModel.setSystemFont(it) }),
                        )
                        if (Telemetry.isAvailable) {
                            SettingItem(
                                title = stringResource(Res.string.usage_statistics),
                                subtitle = stringResource(Res.string.usage_statistics_description),
                                switch = (usageStatistics to { viewModel.setUsageStatistics(it) }),
                            )
                        }
""",
    "usage statistics privacy control",
)

strings = root / "composeApp/src/commonMain/composeResources/values/strings.xml"
xml = strings.read_text()
resources = {
    "usage_statistics": "Share usage statistics",
    "usage_statistics_description": "Counts such as feature use and whether playback works. Never song titles, searches or account details. Crash reports are separate and remain enabled.",
}
for name, value in resources.items():
    if f'name="{name}"' not in xml:
        anchor = "</resources>"
        if xml.count(anchor) != 1:
            raise SystemExit("Default strings resource insertion point is not unique")
        xml = xml.replace(anchor, f'    <string name="{name}">{value}</string>\n</resources>', 1)
strings.write_text(xml)

shared_vm = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt"
replace_once(
    shared_vm,
    "import com.maxrave.domain.manager.DataStoreManager\n",
    "import com.maxrave.domain.manager.DataStoreManager\nimport com.maxrave.domain.utils.Telemetry\n",
    "Telemetry import",
)
replace_once(
    shared_vm,
    "    fun addToYouTubeLiked() {\n        val videoId = mediaPlayerHandler.nowPlaying.value?.mediaId\n",
    "    fun addToYouTubeLiked() {\n        Telemetry.event(\"feature\", \"name\" to \"youtube_liked\")\n        val videoId = mediaPlayerHandler.nowPlaying.value?.mediaId\n",
    "YouTube Liked usage event",
)

replace_once(
    shared_vm,
    "    init {\n",
    """    init {
        viewModelScope.launch {
            dataStoreManager.getString(USAGE_STATISTICS_KEY).collect { enabled ->
                Telemetry.enabled = enabled != DataStoreManager.FALSE
            }
        }
""",
    "Telemetry preference activation",
)

home = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt"
replace_once(
    home,
    "import com.maxrave.domain.utils.toTrack\n",
    "import com.maxrave.domain.utils.toTrack\nimport com.maxrave.domain.utils.Telemetry\n",
    "Home telemetry import",
)
replace_once(
    home,
    "    val coroutineScope = rememberCoroutineScope()\n",
    "    val coroutineScope = rememberCoroutineScope()\n"
    "    LaunchedEffect(Unit) { Telemetry.event(\"screen\", \"screen\" to \"home\") }\n",
    "Home usage event",
)
print("Usage statistics toggle, privacy description and Android telemetry sink integrated.")
