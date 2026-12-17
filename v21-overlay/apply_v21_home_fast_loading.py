#!/usr/bin/env python3
"""Make Home playlists independent, fast to appear, correctly inset and smoothly revealed."""
from pathlib import Path

def replace_once(path: Path, source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count} in {path}")
    return source.replace(old, new, 1)

# 1) Home ViewModel: do not wait for moods, charts and new releases before showing Home.
home_vm = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/HomeViewModel.kt")
source = home_vm.read_text()
source = replace_once(
    home_vm, source,
    """        if (runBlocking { dataStoreManager.cookie.first() }.isEmpty() &&
            runBlocking {
                dataStoreManager.shouldShowLogInRequiredAlert.first() == TRUE
            }
        ) {
            _showLogInAlert.update { true }
        }""",
    """        viewModelScope.launch {
            val cookie = dataStoreManager.cookie.first()
            val shouldShowLoginAlert = dataStoreManager.shouldShowLogInRequiredAlert.first() == TRUE
            if (cookie.isEmpty() && shouldShowLoginAlert) {
                _showLogInAlert.update { true }
            }
        }""",
    "Non-blocking Home login alert initialization",
)
source = source.replace("import kotlinx.coroutines.runBlocking\n", "")
source = replace_once(
    home_vm, source,
    "import kotlinx.coroutines.launch\n",
    "import kotlinx.coroutines.launch\nimport kotlinx.coroutines.sync.Mutex\nimport kotlinx.coroutines.sync.withLock\n",
    "Home request mutex imports",
)
source = replace_once(
    home_vm, source,
    "    private var homeJob: Job? = null\n",
    "    private var homeJob: Job? = null\n"
    "    private val homeRequestMutex = Mutex()\n"
    "    private var moodJob: Job? = null\n"
    "    private var newReleaseJob: Job? = null\n"
    "    private var activeHomeRequestKey: String? = null\n"
    "    private var successfulHomeRequestKey: String? = null\n",
    "Home independent request jobs",
)
start = source.find("    fun getHomeItemList(params: String? = null) {")
end = source.find("    /** A shelf's \"Play all\":", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate the Home request method boundaries.")
new_method = """    fun getHomeItemList(params: String? = null, force: Boolean = false) {
        viewModelScope.launch {
            homeRequestMutex.withLock {
                val selectedLanguage = dataStoreManager.getString(SELECTED_LANGUAGE).first()
                    ?: SUPPORTED_LANGUAGE.codes.first()
                val selectedRegion = dataStoreManager.location.first()
                val cookie = dataStoreManager.cookie.first()
                val requestKey = listOf(params.orEmpty(), selectedRegion, selectedLanguage, cookie).joinToString("|")
                if (activeHomeRequestKey == requestKey && homeJob?.isActive == true) return@withLock
                if (!force && successfulHomeRequestKey == requestKey) return@withLock
                val hasMatchingCachedHome =
                    successfulHomeRequestKey == requestKey && _homeItemList.value.isNotEmpty()
                language = selectedLanguage
                regionCode = selectedRegion
                activeHomeRequestKey = requestKey
                loading.value = true
                if (!hasMatchingCachedHome) _homeListState.value = ListState.LOADING
                homeJob?.cancel()
                moodJob?.cancel()
                newReleaseJob?.cancel()
                homeJob = viewModelScope.launch {
                    try {
                        homeRepository.getHomeData(
                            params,
                            getString(Res.string.view_count),
                            getString(Res.string.song),
                        ).collect { home ->
                            when (home) {
                                is Resource.Success -> {
                                    _continuation.value = home.data?.first
                                    _homeItemList.value = home.data?.second ?: emptyList()
                                    _homeBackground.value = home.data?.third
                                    successfulHomeRequestKey = requestKey
                                    _homeListState.value =
                                        if (_continuation.value.isNullOrEmpty()) ListState.PAGINATION_EXHAUST else ListState.IDLE
                                }
                                is Resource.Error -> {
                                    if (!hasMatchingCachedHome) {
                                        _continuation.value = null
                                        _homeItemList.value = emptyList()
                                        _homeBackground.value = null
                                        _homeListState.value = ListState.PAGINATION_EXHAUST
                                    }
                                    home.message?.let { showSnackBarErrorState.emit(it) }
                                }
                                else -> Unit
                            }
                            regionCodeChart.value = dataStoreManager.chartKey.first()
                            if (cookie.isNotEmpty()) {
                                _accountInfo.emit(
                                    Pair(
                                        dataStoreManager.getString("AccountName").first(),
                                        dataStoreManager.getString("AccountThumbUrl").first(),
                                    ),
                                )
                            }
                        }
                    } finally {
                        if (activeHomeRequestKey == requestKey) loading.value = false
                    }
                }
                moodJob = viewModelScope.launch {
                    homeRepository.getMoodAndMomentsData().collect { result ->
                        when (result) {
                            is Resource.Success -> _exploreMoodItem.value = result.data
                            is Resource.Error -> _exploreMoodItem.value = null
                            else -> Unit
                        }
                    }
                }
                newReleaseJob = viewModelScope.launch {
                    homeRepository.getNewRelease(
                        getString(Res.string.new_release),
                        getString(Res.string.music_video),
                    ).collect { result ->
                        when (result) {
                            is Resource.Success -> _newRelease.value = result.data ?: emptyList()
                            is Resource.Error -> _newRelease.value = emptyList()
                            else -> Unit
                        }
                    }
                }
            }
        }
    }
"""
source = source[:start] + new_method + source[end:]
source = replace_once(
    home_vm, source,
    """    override fun onCleared() {
        super.onCleared()
        homeJob?.cancel()
    }""",
    """    override fun onCleared() {
        super.onCleared()
        homeJob?.cancel()
    }""",
    "Home request setup cleanup",
)
home_vm.write_text(source)

# 2) Library ViewModel: one in-flight request, retain successful results on Home re-entry.
library_vm = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/LibraryViewModel.kt")
source = library_vm.read_text()
if "import kotlinx.coroutines.Job\n" not in source:
    anchor = "import kotlinx.coroutines.ExperimentalCoroutinesApi\n"
    source = replace_once(library_vm, source, anchor, anchor + "import kotlinx.coroutines.Job\n", "LibraryViewModel Job import")
source = replace_once(
    library_vm, source,
    "    private val _youTubePlaylist: MutableStateFlow<LocalResource<List<PlaylistsResult>>> =\n        MutableStateFlow(LocalResource.Loading())\n",
    "    private val _youTubePlaylist: MutableStateFlow<LocalResource<List<PlaylistsResult>>> =\n        MutableStateFlow(LocalResource.Loading())\n"
    "    private var youTubePlaylistJob: Job? = null\n"
    "    private var youTubePlaylistLoaded = false\n"
    "    private var youTubePlaylistRefreshPending = false\n",
    "YouTube playlist request state",
)
source = replace_once(library_vm, source, "                    dataStoreManager.cookie.distinctUntilChanged().collect {\n                        _accountThumbnail.value = dataStoreManager.getString(\"AccountThumbUrl\").first().takeIf { !it.isNullOrEmpty() }\n                    }", "                    dataStoreManager.cookie.distinctUntilChanged().collect { cookie ->\n                        _accountThumbnail.value = dataStoreManager.getString(\"AccountThumbUrl\").first().takeIf { !it.isNullOrEmpty() }\n                        // The Home shelf may have requested playlists before the YouTube cookie\n                        // was restored. Retry as soon as an authenticated cookie is available.\n                        if (cookie.isNotEmpty()) getYouTubePlaylist(forceRefresh = true)\n                    }", "YouTube playlist retry after cookie restoration")

old_method = """    fun getYouTubePlaylist() {
        _youTubePlaylist.value = LocalResource.Loading()
        viewModelScope.launch {
            playlistRepository.getLibraryPlaylist().collect { data ->
                _youTubePlaylist.value = LocalResource.Success(data ?: emptyList())
            }
        }
    }
"""
new_method = """    fun getYouTubePlaylist(forceRefresh: Boolean = false) {
        if (youTubePlaylistJob?.isActive == true) {
            if (forceRefresh) youTubePlaylistRefreshPending = true
            return
        }
        if (!forceRefresh && youTubePlaylistLoaded) return
        youTubePlaylistJob =
            viewModelScope.launch {
                try {
                    playlistRepository.getLibraryPlaylist().collect { data ->
                        if (data != null) {
                            _youTubePlaylist.value = LocalResource.Success(data)
                            youTubePlaylistLoaded = true
                        } else if (!youTubePlaylistLoaded) {
                            _youTubePlaylist.value = LocalResource.Success(emptyList())
                        }
                    }
                } finally {
                    if (youTubePlaylistRefreshPending) {
                        youTubePlaylistRefreshPending = false
                        // Release the completed request slot before starting the queued retry.
                        // This avoids joining the current Job from its own completion path.
                        youTubePlaylistJob = null
                        getYouTubePlaylist(forceRefresh = true)
                    } else {
                        youTubePlaylistJob = null
                    }
                }
            }
    }
"""
source = replace_once(library_vm, source, old_method, new_method, "YouTube playlist single-flight loader")
library_vm.write_text(source)

# 3) Home screen: show the YouTube shelf during the primary Home shimmer, inset cards,
#    and keep the shelf available even if the main feed has no content.
home_screen = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt")
source = home_screen.read_text()
source = replace_once(
    home_screen, source,
    "    LaunchedEffect(libraryViewModel) { libraryViewModel.getYouTubePlaylist() }",
    "",
    "Remove playlist-only entry effect",
)
source = replace_once(
    home_screen, source,
    "    val params by viewModel.params.collectAsStateWithLifecycle()",
    """    // Declare lifecycle before the effect that observes it.
    val homeLifecycle by LocalLifecycleOwner.current.lifecycle.currentStateAsState()
    val params by viewModel.params.collectAsStateWithLifecycle()
    // Official Home entry behaviour: refresh immediately while cached content remains visible.
    LaunchedEffect(homeLifecycle, params) {
        val activeState =
            if (getPlatform() == Platform.Desktop) Lifecycle.State.STARTED else Lifecycle.State.RESUMED
        if (homeLifecycle.isAtLeast(activeState)) {
            viewModel.getHomeItemList(params, force = true)
            libraryViewModel.getYouTubePlaylist(forceRefresh = true)
        }
    }""",
    "Home entry automatic refresh",
)
lifecycle_declaration = "    val homeLifecycle by LocalLifecycleOwner.current.lifecycle.currentStateAsState()\\n"
first_lifecycle = source.find(lifecycle_declaration)
last_lifecycle = source.rfind(lifecycle_declaration)
if first_lifecycle < 0:
    raise SystemExit("Home lifecycle declaration was not found.")
if last_lifecycle != first_lifecycle:
    source = source[:last_lifecycle] + source[last_lifecycle + len(lifecycle_declaration):]
source = replace_once(
    home_screen, source,
    "        viewModel.getHomeItemList(params)\n        Logger.w(\"HomeScreen\", \"onRefresh\")",
    "        viewModel.getHomeItemList(params, force = true)\n"
    "        libraryViewModel.getYouTubePlaylist(forceRefresh = true)\n"
    "        Logger.w(\"HomeScreen\", \"onRefresh\")",
    "Home pull-to-refresh force reload",
)
source = replace_once(
    home_screen, source,
    'Crossfade(targetState = loading, label = "Home Shimmer")',
    'Crossfade(targetState = loading && homeData.isEmpty(), animationSpec = tween(320), label = "Home Shimmer")',
    "Home loading crossfade timing",
)
source = replace_once(
    home_screen, source,
    "                    if (homeData.isEmpty()) {",
    "                    if (homeData.isEmpty() && homeYouTubePlaylists.isEmpty()) {",
    "Home offline fallback condition",
)
source = replace_once(
    home_screen, source,
    "                                    LazyRow(\n"
    "                                        modifier = Modifier.fillMaxWidth(),\n"
    "                                        horizontalArrangement = Arrangement.spacedBy(12.dp),",
    "                                    LazyRow(\n"
    "                                        modifier = Modifier.fillMaxWidth(),\n"
    "                                        contentPadding = PaddingValues(horizontal = 16.dp),\n"
    "                                        horizontalArrangement = Arrangement.spacedBy(12.dp),",
    "Home playlist shelf horizontal inset",
)
source = replace_once(
    home_screen, source,
    "                                Column(\n"
    "                                    modifier = Modifier.fillMaxWidth().background(\n"
    "                                        if (LocalIsAmoled.current) Color.Black else MaterialTheme.colorScheme.background,\n"
    "                                    ),\n"
    "                                ) {",
    """                                Column(
                                    modifier = Modifier.fillMaxWidth(),
                                ) {""",
    "Home normal playlist shelf gradient",
)
# When the main feed is still loading, render the user's playlist shelf before the shimmer.
old_else = """                } else {
                    Column {
                        Spacer(
                            Modifier.height(
                                with(LocalDensity.current) {
                                    topAppBarHeightPx.toDp()
                                } + 8.dp,
                            ),
                        )
                        HomeShimmer()
                    }
                }
"""
new_else = """                } else {
                    Column {
                        Spacer(
                            Modifier.height(
                                with(LocalDensity.current) {
                                    topAppBarHeightPx.toDp()
                                } + 8.dp,
                            ),
                        )
                        AnimatedVisibility(
                            visible = homeYouTubePlaylists.isNotEmpty(),
                            enter = fadeIn(tween(320)) + expandVertically(tween(320)),
                        ) {
                            Column(
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                Text(
                                    text = stringResource(Res.string.your_youtube_playlists),
                                    style = typo().headlineMedium,
                                    color = MaterialTheme.colorScheme.onBackground,
                                    maxLines = 1,
                                    modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
                                )
                                LazyRow(
                                    modifier = Modifier.fillMaxWidth(),
                                    contentPadding = PaddingValues(horizontal = 16.dp),
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    items(homeYouTubePlaylists, key = { playlist -> playlist.browseId }) { playlist ->
                                        HomeItemContentPlaylist(
                                            onClick = {
                                                navController.navigate(
                                                    PlaylistDestination(
                                                        playlistId = playlist.browseId,
                                                        isYourYouTubePlaylist = true,
                                                    ),
                                                )
                                            },
                                            onLongClick = { homePlaylistMenu = playlist },
                                            data = playlist,
                                        )
                                    }
                                }
                            }
                        }
                        HomeShimmer()
                    }
                }
"""
source = replace_once(home_screen, source, old_else, new_else, "Home loading playlist shelf")
home_screen.write_text(source)
source = replace_once(
    home_screen, source,
    "    Box(modifier = Modifier.background(pageBackground)) {",
    """    Box(
        modifier = Modifier.background(
            Brush.verticalGradient(
                colorStops = arrayOf(
                    0f to Color(0xFF211523),
                    0.28f to Color(0xFF100D13),
                    0.62f to if (LocalIsAmoled.current) Color.Black else pageBackground,
                    1f to if (LocalIsAmoled.current) Color.Black else pageBackground,
                ),
            ),
        ),
    ) {""",
    "Unified Home plum-to-black backdrop",
)
# Remove the previous first-recommendation-only artwork background.
feed_anchor = source.find("                        itemsIndexed(homeShelves")
background_start = source.find("                                if (index == 0) {", feed_anchor)
content_start = source.find("                                Column(\n                                    modifier =", background_start)
if feed_anchor < 0 or background_start < 0 or content_start < 0:
    raise SystemExit("Could not locate the old per-shelf Home artwork background.")
source = source[:background_start] + source[content_start:]
gradient_marker = ".angledGradientBackground(listOf(animatedColor, pageBackground), 25f)"
if gradient_marker in source:
    raise SystemExit("A separate Home shelf gradient remains.")
if "Brush.verticalGradient(" not in source or "0.28f to Color(0xFF100D13)" not in source:
    raise SystemExit("The shared Home background is missing.")
if "LaunchedEffect(homeLifecycle, params)" not in source:
    raise SystemExit("Home foreground refresh is missing.")
if "visible = homeYouTubePlaylists.isNotEmpty()" not in source:
    raise SystemExit("The YouTube playlist shelf is not available during Home loading.")
if "onLongClick = { homePlaylistMenu = playlist }" not in source:
    raise SystemExit("The loading-state playlist shelf lost its playlist management action.")

home_screen.write_text(source)
print("V22 unified Home backdrop, lifecycle refresh, cached-feed retention and loading cleanup applied.")
