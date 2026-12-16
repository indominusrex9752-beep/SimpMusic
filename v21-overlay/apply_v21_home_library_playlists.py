#!/usr/bin/env python3
"""Put the authenticated user's YouTube Music library playlists first on Home."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt")
source = path.read_text()


def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    source = source.replace(old, new, 1)


home_extra_imports = ""
for import_line in (
    "import androidx.compose.foundation.layout.PaddingValues\n",
    "import com.maxrave.simpmusic.viewModel.LibraryViewModel\n",
    "import com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\n",
    "import com.maxrave.simpmusic.ui.theme.LocalLiquidGlassEnabled\n",
    "import com.maxrave.simpmusic.ui.theme.LocalIsAmoled\n",
    "import com.maxrave.simpmusic.ui.component.liquidGlass\n",
):
    if import_line.strip() not in source:
        home_extra_imports += import_line
if home_extra_imports:
    replace_once(
        "import com.maxrave.simpmusic.viewModel.HomeViewModel\n",
        "import com.maxrave.simpmusic.viewModel.HomeViewModel\n" + home_extra_imports,
        "HomeScreen LibraryViewModel import",
    )

if "import simpmusic.composeapp.generated.resources.your_youtube_playlists" not in source:
    replace_once(
        "import simpmusic.composeapp.generated.resources.top_artists\n",
        "import simpmusic.composeapp.generated.resources.top_artists\n"
        "import simpmusic.composeapp.generated.resources.your_youtube_playlists\n",
        "HomeScreen playlist title resource",
    )

if "val libraryViewModel: LibraryViewModel" not in source:
    replace_once(
        "    val coroutineScope = rememberCoroutineScope()\n",
        "    val coroutineScope = rememberCoroutineScope()\n"
        "    val libraryViewModel: LibraryViewModel = koinViewModel()\n"
        "    val youTubeLibraryPlaylists by libraryViewModel.youTubePlaylist.collectAsStateWithLifecycle()\n"
        "    LaunchedEffect(libraryViewModel) { libraryViewModel.getYouTubePlaylist() }\n",
        "HomeScreen YouTube library state",
    )

# The Home header is an overlay measured in topAppBarHeightPx. Reserve that
# exact space in the scrolling content so the first playlist heading cannot render
# underneath the status bar/avatar/chip row on initial composition.
if "contentPadding = PaddingValues(top = with(LocalDensity.current) { topAppBarHeightPx.toDp() })" not in source:
    lazy_anchor = "                    LazyColumn(\n                        state = scrollState,\n"
    spacing = next(
        (
            value
            for value in ("8.dp", "4.dp")
            if source.count(
                lazy_anchor
                + f"                        verticalArrangement = Arrangement.spacedBy({value}),\n                    ) {{"
            ) == 1
        ),
        None,
    )
    if spacing is None:
        raise SystemExit("Could not locate Home LazyColumn spacing for the playlist shelf inset.")
    replace_once(
        lazy_anchor
        + f"                        verticalArrangement = Arrangement.spacedBy({spacing}),\n                    ) {{",
        lazy_anchor
        + "                        contentPadding = PaddingValues(top = with(LocalDensity.current) { topAppBarHeightPx.toDp() }),\n"
        + f"                        verticalArrangement = Arrangement.spacedBy({spacing}),\n                    ) {{",
        "Home playlist content top inset",
    )

if 'item(key = "youtube_library_playlists")' not in source:
    replace_once(
        "                    ) {\n"
        "                        itemsIndexed(homeShelves, key = { _, item ->\n",
        """                    ) {
                        if (!youTubeLibraryPlaylists.data.isNullOrEmpty()) {
                            item(key = "youtube_library_playlists") {
                                Column(
                                    modifier = Modifier.fillMaxWidth().background(
                                        if (LocalIsAmoled.current) Color.Black else MaterialTheme.colorScheme.background,
                                    ),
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
                                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                                    ) {
                                        items(
                                            homeYouTubePlaylists,
                                            key = { playlist -> playlist.browseId },
                                        ) { playlist ->
                                            HomeItemContentPlaylist(
                                                onClick = {
                                                    navController.navigate(
                                                        PlaylistDestination(
                                                            playlistId = playlist.browseId,
                                                            isYourYouTubePlaylist = true,
                                                        ),
                                                    )
                                                },
                                                data = playlist,
                                            )
                                        }
                                    }
                                }
                            }
                        }
                        itemsIndexed(homeShelves, key = { _, item ->
""",
        "HomeScreen first YouTube playlist shelf",
    )

# The V21 branch already contains this shelf, so apply the theme-aware surface
# to the merged shelf too (the insertion template above is only for older bases).
amoled_shelf_color = "if (LocalIsAmoled.current) Color.Black else MaterialTheme.colorScheme.background"
if amoled_shelf_color not in source:
    replace_once(
        '                            item(key = "youtube_library_playlists") {\n'
        '                                Column(modifier = Modifier.fillMaxWidth()) {',
        '                            item(key = "youtube_library_playlists") {\n'
        '                                Column(\n'
        '                                    modifier = Modifier.fillMaxWidth().background(\n'
        '                                        if (LocalIsAmoled.current) Color.Black else MaterialTheme.colorScheme.background,\n'
        '                                    ),\n'
        '                                ) {',
        "existing YouTube playlist shelf AMOLED surface",
    )

if "val homeBackdrop = LocalAppBackdrop.current" not in source:
    replace_once(
        "private fun HomeAccountButton(\n"
        "    accountName: String?,\n"
        "    thumbnailUrl: String?,\n"
        "    navController: NavController,\n"
        ") {\n"
        "    var menuOpen by remember { mutableStateOf(false) }\n",
        "private fun HomeAccountButton(\n"
        "    accountName: String?,\n"
        "    thumbnailUrl: String?,\n"
        "    navController: NavController,\n"
        ") {\n"
        "    var menuOpen by remember { mutableStateOf(false) }\n"
        "    val homeBackdrop = LocalAppBackdrop.current\n",
        "Home account backdrop",
    )

if "Modifier.liquidGlass(homeBackdrop" not in source:
    replace_once(
        "            modifier =\n"
        "                Modifier\n"
        "                    .widthIn(max = 280.dp)\n"
        "                    .fillMaxWidth(),\n"
        "            shape = RoundedCornerShape(16.dp),\n",
        "            modifier =\n"
        "                Modifier\n"
        "                    .widthIn(max = 280.dp)\n"
        "                    .fillMaxWidth()\n"
        "                    .then(if (LocalLiquidGlassEnabled.current && homeBackdrop != null) Modifier.liquidGlass(homeBackdrop, RoundedCornerShape(16.dp), interactive = false) else Modifier),\n"
        "            shape = RoundedCornerShape(16.dp),\n"
        "            containerColor = Color.Transparent,\n",
        "Home account dropdown glass",
    )

# The library endpoint is a grid of MusicTwoRowItemRenderer cards. Keep only actual
# music-playlist cards here; this excludes video cards, albums, artists and podcasts before
# they ever reach Home's playlist shelf.
parser_path = Path("core/data/src/commonMain/kotlin/com/maxrave/data/parser/LibraryPlaylistParser.kt")
parser_source = parser_path.read_text()
parser_old = "if (it.navigationEndpoint?.browseEndpoint?.browseId != null) {"
parser_new = "if (it.isPlaylist && it.navigationEndpoint?.browseEndpoint?.browseId != null) {"
if parser_new not in parser_source:
    if parser_source.count(parser_old) != 1:
        raise SystemExit(f"Library playlist parser first-page anchor count: {parser_source.count(parser_old)}")
    parser_source = parser_source.replace(parser_old, parser_new, 1)
continuation_old = "internal fun parseNextLibraryPlaylist(input: List<MusicTwoRowItemRenderer>): List<PlaylistsResult> =\n    input.map {"
continuation_new = "internal fun parseNextLibraryPlaylist(input: List<MusicTwoRowItemRenderer>): List<PlaylistsResult> =\n    input.filter { it.isPlaylist }.map {"
if continuation_new not in parser_source:
    if parser_source.count(continuation_old) != 1:
        raise SystemExit(f"Library playlist parser continuation anchor count: {parser_source.count(continuation_old)}")
    parser_source = parser_source.replace(continuation_old, continuation_new, 1)
parser_path.write_text(parser_source)

path.write_text(source)
if "contentPadding = PaddingValues(top = with(LocalDensity.current) { topAppBarHeightPx.toDp() })" not in source:
    raise SystemExit("Home playlist shelf is not inset beneath the overlay header.")
if "items(\n                                            homeYouTubePlaylists," not in source:
    raise SystemExit("Home playlist shelf is not using the pinned, filtered playlist order.")
if "import androidx.compose.foundation.layout.PaddingValues" not in source:
    raise SystemExit("Home playlist top-inset import is missing.")
print("Home playlist overlay applied and verified; top inset and non-playlist filtering are active.")
