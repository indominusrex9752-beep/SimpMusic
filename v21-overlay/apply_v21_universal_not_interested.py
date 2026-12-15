#!/usr/bin/env python3
"""Make Not Interested available on every eligible Home recommendation card."""
from pathlib import Path

# HomeContentCard confirmation dialog.

ROOT = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component")
adapter = ROOT / "AdapterItems.kt"
source = adapter.read_text()
if "import androidx.compose.material3.AlertDialog" not in source:
    source = source.replace(
        "import androidx.compose.material3.ButtonDefaults\n",
        "import androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.ButtonDefaults\n",
        1,
    )

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)

# Artist cards gain a long-press callback, without changing their normal tap action.
source = replace_once(
    source,
    """fun HomeItemArtist(
    onClick: () -> Unit,
    data: Content,""",
    """fun HomeItemArtist(
    onClick: () -> Unit,
    data: Content,
    onLongClick: (() -> Unit)? = null,""",
    "artist card signature",
)
artist_start = source.find("@Composable\nfun HomeItemArtist(")
artist_end = source.find("@Composable\nfun MoodMomentAndGenreHomeItem", artist_start)
if artist_start < 0 or artist_end < 0:
    raise SystemExit("Could not isolate HomeItemArtist.")
artist_block = source[artist_start:artist_end]
artist_block = replace_once(
    artist_block,
    """.clip(RoundedCornerShape(8.dp))
            .clickable {
                onClick()
            },
    ) {
        Column(""",
    """.clip(RoundedCornerShape(8.dp))
            .combinedClickable(
                onClick = onClick,
                onLongClick = { onLongClick?.invoke() },
            ),
    ) {
        Column(""",
    "artist card click handling",
)
source = source[:artist_start] + artist_block + source[artist_end:]

# Playlist and album cards use HomeItemContentPlaylist. Give that shared card
# an optional long-press callback while preserving its normal tap behavior.
source = replace_once(
    source,
    """fun HomeItemContentPlaylist(
    onClick: () -> Unit,
    data: HomeContentType,""",
    """fun HomeItemContentPlaylist(
    onClick: () -> Unit,
    data: HomeContentType,
    onLongClick: (() -> Unit)? = null,""",
    "playlist/album card signature",
)
playlist_card_start = source.find("@Composable\nfun HomeItemContentPlaylist(")
playlist_card_end = source.find("@Composable\nfun HomeItemArtist(", playlist_card_start)
if playlist_card_start < 0 or playlist_card_end < 0:
    raise SystemExit("Could not isolate HomeItemContentPlaylist.")
playlist_card_block = source[playlist_card_start:playlist_card_end]
playlist_card_block = replace_once(
    playlist_card_block,
    """.clip(RoundedCornerShape(8.dp))
            .clickable {
                onClick()
            },""",
    """.clip(RoundedCornerShape(8.dp))
            .combinedClickable(
                onClick = onClick,
                onLongClick = { onLongClick?.invoke() },
            ),""",
    "playlist/album card long-press handling",
)
source = source[:playlist_card_start] + playlist_card_block + source[playlist_card_end:]

start = source.find("@Composable\nfun HomeContentCard(")
end = source.find("/**\n * The card's hover play button", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate the complete HomeContentCard function.")

replacement = '''@Composable
fun HomeContentCard(
    temp: Content,
    navController: NavController,
    viewModel: BaseViewModel,
    onLongClick: (Content) -> Unit,
    onNotInterested: ((id: String, title: String, kind: String) -> Unit)? = null,
    fillMaxWidth: Boolean = false,
) {
    val browseId = temp.browseId
    val playlistId = temp.playlistId
    var notInterestedTarget by remember { mutableStateOf<Triple<String, String, String>?>(null) }

    if ((playlistId != null && temp.videoId == null) || (playlistId != null && temp.videoId == "")) {
        if (playlistId.startsWith("UC")) {
            HomeItemArtist(
                onClick = {
                    navController.navigate(ArtistDestination(channelId = playlistId))
                },
                onLongClick = {
                    if (onNotInterested != null) notInterestedTarget = Triple(playlistId, temp.title, "artist")
                },
                data = temp,
                fillMaxWidth = fillMaxWidth,
            )
        } else {
            var showMenu by remember { mutableStateOf(false) }
            HomeItemContentPlaylist(
                onClick = {
                    navController.navigate(PlaylistDestination(playlistId = playlistId))
                },
                onLongClick = { showMenu = true },
                data = temp,
                fillMaxWidth = fillMaxWidth,
                onPlay = temp.hoverPlay(viewModel),
            )
            if (showMenu) {
                PlaylistBottomSheet(
                    onDismiss = { showMenu = false },
                    playlistId = playlistId,
                    playlistName = temp.title,
                    isYourYouTubePlaylist = false,
                    onSaveToLocal = {},
                    saveAs = PlaylistEntity(
                        id = playlistId,
                        title = temp.title,
                        author = temp.description?.substringBefore(" • ")?.trim()?.takeIf { it.isNotEmpty() },
                        thumbnails = temp.thumbnails.lastOrNull()?.url ?: "",
                    ),
                    onNotInterested = if (onNotInterested != null) {
                        { id, title -> onNotInterested.invoke(id, title, "playlist") }
                    } else null,
                )
            }
        }
    } else if ((browseId != null && temp.videoId == null) || (browseId != null && temp.videoId == "")) {
        if (browseId.startsWith("UC")) {
            HomeItemArtist(
                onClick = {
                    navController.navigate(ArtistDestination(channelId = browseId))
                },
                onLongClick = {
                    if (onNotInterested != null) notInterestedTarget = Triple(browseId, temp.title, "artist")
                },
                data = temp,
                fillMaxWidth = fillMaxWidth,
            )
        } else if (browseId.startsWith("MPSP")) {
            HomeItemContentPlaylist(
                onClick = {
                    navController.navigate(PodcastDestination(podcastId = browseId))
                },
                data = temp,
                fillMaxWidth = fillMaxWidth,
                onPlay = temp.hoverPlay(viewModel),
            )
        } else {
            HomeItemContentPlaylist(
                onClick = {
                    navController.navigate(AlbumDestination(browseId = browseId))
                },
                onLongClick = {
                    if (onNotInterested != null) notInterestedTarget = Triple(browseId, temp.title, "album")
                },
                data = temp,
                fillMaxWidth = fillMaxWidth,
                onPlay = temp.hoverPlay(viewModel),
            )
        }
    } else if (temp.thumbnails.firstOrNull()?.width != temp.thumbnails.firstOrNull()?.height) {
        HomeItemVideo(
            onClick = { temp.playRadio(viewModel) },
            onLongClick = {
                if (onNotInterested != null) {
                    temp.videoId?.takeIf { it.isNotBlank() }?.let {
                        notInterestedTarget = Triple(it, temp.title, "video")
                    }
                } else onLongClick(temp)
            },
            data = temp,
            fillMaxWidth = fillMaxWidth,
            onPlay = temp.hoverPlay(viewModel),
        )
    } else {
        HomeItemSong(
            onClick = { temp.playRadio(viewModel) },
            onLongClick = {
                if (onNotInterested != null) {
                    temp.videoId?.takeIf { it.isNotBlank() }?.let {
                        notInterestedTarget = Triple(it, temp.title, "song")
                    }
                } else onLongClick(temp)
            },
            data = temp,
            fillMaxWidth = fillMaxWidth,
            onPlay = temp.hoverPlay(viewModel),
        )
    }

    notInterestedTarget?.let { target ->
        AlertDialog(
            onDismissRequest = { notInterestedTarget = null },
            title = { Text("Recommendation options") },
            text = { Text("Hide this ${target.third} from Home recommendations? It will remain in your library.") },
            confirmButton = {
                TextButton(
                    onClick = {
                        notInterestedTarget = null
                        onNotInterested?.invoke(target.first, target.second, target.third)
                    },
                ) { Text("Not interested") }
            },
            dismissButton = {
                TextButton(onClick = { notInterestedTarget = null }) { Text("Cancel") }
            },
        )
    }
}

'''
source = source[:start] + replacement + source[end:]
adapter.write_text(source)

# Guard the intended behavior before allowing the workflow to continue.
for marker in (
    "onLongClick: (() -> Unit)? = null",
    "onLongClick?.invoke()",
    "notInterestedTarget?.let { target ->",
    "content.videoId !in excludedRecommendationIds",
    "content.playlistId !in excludedRecommendationIds",
    "content.browseId?.takeIf { it.startsWith(\"UC\") }.orEmpty()",
):
    if marker not in source:
        raise SystemExit(f"Home recommendation exclusion validation failed: {marker}")

# Add the same action to the existing playlist options sheet. Home's own
# YouTube-playlist shelf never passes this callback, so personal playlists
# remain excluded from Not Interested.
sheet = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/ModalBottomSheet.kt")
s = sheet.read_text()
s = replace_once(
    s,
    """    onTogglePinOnHome: (() -> Unit)? = null,
) {""",
    """    onTogglePinOnHome: (() -> Unit)? = null,
    onNotInterested: ((id: String, title: String) -> Unit)? = null,
) {""",
    "playlist sheet callback",
)
pin_anchor = """                if (onTogglePinOnHome != null) {
                    ActionButton("""
not_interested_action = """                if (onNotInterested != null && !isYourYouTubePlaylist) {
                    ActionButton(
                        icon = SimpIcons.ThumbDownOutline,
                        text = null,
                        textString = "Not interested",
                    ) {
                        onNotInterested.invoke(playlistId, playlistName)
                        hideModalBottomSheet()
                    }
                }
"""
s = replace_once(s, pin_anchor, not_interested_action + pin_anchor, "playlist Not Interested action")
sheet.write_text(s)
if "if (onNotInterested != null && !isYourYouTubePlaylist)" not in s:
    raise SystemExit("Personal YouTube playlist exemption validation failed.")

# Apply exclusions by type. Videos are no longer exempt; artist ids are
# checked separately from albums and songs. HomeItem and HomeContentCard live
# together in AdapterItems.kt in the reconstructed V19 source tree.
video_old = """                !content.videoId.isNullOrBlank() ->
                    if (content.thumbnails.firstOrNull()?.width != content.thumbnails.firstOrNull()?.height) {
                        true // Keep video recommendations out of the song-exclusion filter.
                    } else {
                        content.videoId !in excludedRecommendationIds
                    }"""
video_new = """                !content.videoId.isNullOrBlank() ->
                    content.videoId !in excludedRecommendationIds"""
source = replace_once(source, video_old, video_new, "video recommendation filter")
artist_anchor = """                content.playlistId.isNullOrBlank() &&
                    !content.browseId.isNullOrBlank() &&
                    !content.browseId.startsWith("UC") &&
                    !content.browseId.startsWith("MPSP") ->"""
artist_new = """                (!content.playlistId.isNullOrBlank() && content.playlistId.startsWith("UC")) ||
                    (!content.browseId.isNullOrBlank() && content.browseId.startsWith("UC")) ->
                    (content.playlistId?.takeIf { it.startsWith("UC") } ?: content.browseId?.takeIf { it.startsWith("UC") }.orEmpty()) !in excludedRecommendationIds
                !content.playlistId.isNullOrBlank() && !content.playlistId.startsWith("UC") ->
                    content.playlistId !in excludedRecommendationIds
                content.playlistId.isNullOrBlank() &&
                    !content.browseId.isNullOrBlank() &&
                    !content.browseId.startsWith("UC") &&
                    !content.browseId.startsWith("MPSP") ->"""
source = replace_once(source, artist_anchor, artist_new, "artist recommendation filter")
adapter.write_text(source)

print("Not Interested actions and filtering added for Home songs, videos, albums, artists and recommended playlists; personal playlist shelf remains excluded.")
