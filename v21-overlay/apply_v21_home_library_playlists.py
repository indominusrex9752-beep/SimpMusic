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


replace_once(
    "import com.maxrave.simpmusic.viewModel.HomeViewModel\n",
    "import com.maxrave.simpmusic.viewModel.HomeViewModel\n"
    "import com.maxrave.simpmusic.viewModel.LibraryViewModel\n",
    "HomeScreen LibraryViewModel import",
)
replace_once(
    "import simpmusic.composeapp.generated.resources.top_artists\n",
    "import simpmusic.composeapp.generated.resources.top_artists\n"
    "import simpmusic.composeapp.generated.resources.your_youtube_playlists\n",
    "HomeScreen playlist title resource",
)
replace_once(
    "    val coroutineScope = rememberCoroutineScope()\n",
    "    val coroutineScope = rememberCoroutineScope()\n"
    "    val libraryViewModel: LibraryViewModel = koinViewModel()\n"
    "    val youTubeLibraryPlaylists by libraryViewModel.youTubePlaylist.collectAsStateWithLifecycle()\n"
    "    LaunchedEffect(libraryViewModel) { libraryViewModel.getYouTubePlaylist() }\n",
    "HomeScreen YouTube library state",
)
replace_once(
    "                    ) {\n"
    "                        itemsIndexed(homeShelves, key = { _, item ->\n",
    """                    ) {
                        if (!youTubeLibraryPlaylists.data.isNullOrEmpty()) {
                            item(key = "youtube_library_playlists") {
                                Column(modifier = Modifier.fillMaxWidth()) {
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
                                            youTubeLibraryPlaylists.data.orEmpty(),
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
path.write_text(source)
print("Home now renders the signed-in user's YouTube library playlists before recommendation shelves.")
