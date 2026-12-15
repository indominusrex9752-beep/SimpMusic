#!/usr/bin/env python3
"""Three-way merge direct V21 Home changes onto the reconstructed V19 build tree."""
from pathlib import Path
import subprocess
import tempfile

FILES = (
    "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt",
    "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt",
    "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/AdapterItems.kt",
    "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/ModalBottomSheet.kt",
    "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt",
)

def git_show(ref, path):
    return subprocess.run(["git", "show", f"{ref}:{path}"], check=True, text=True, capture_output=True).stdout

for relative in FILES:
    if relative.endswith("/SettingScreen.kt") or relative.endswith("/ModalBottomSheet.kt") or relative.endswith("/SharedViewModel.kt"):
        continue
    target = Path(relative)
    current = target.read_text()
    base = git_show("origin/Cloud-Sync", relative)
    updated = git_show("origin/Version-Upgrade-2.8", relative)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        ours, ancestor, theirs = (root / name for name in ("reconstructed.kt", "cloud-sync.kt", "v21.kt"))
        ours.write_text(current)
        ancestor.write_text(base)
        theirs.write_text(updated)
        result = subprocess.run(["git", "merge-file", "-p", str(ours), str(ancestor), str(theirs)], text=True, capture_output=True)
        if result.returncode != 0:
            raise SystemExit(f"V21 three-way merge conflict in {relative}; source left unchanged.")
        target.write_text(result.stdout)

# The user's own YouTube playlist shelf must retain its edit/manage actions.
home_screen = Path(FILES[0])
home_source = home_screen.read_text()
personal_sheet_call = """            playlistName = selectedPlaylist.title,
            saveAs = PlaylistEntity("""
personal_sheet_call_new = """            playlistName = selectedPlaylist.title,
            isYourYouTubePlaylist = true,
            onSaveToLocal = {},
            saveAs = PlaylistEntity("""
if personal_sheet_call in home_source:
    home_source = home_source.replace(personal_sheet_call, personal_sheet_call_new, 1)
elif "isYourYouTubePlaylist = true" not in home_source:
    raise SystemExit("Could not locate the personal YouTube playlist options sheet call.")
home_screen.write_text(home_source)

# SettingScreen has accumulated independent V20/V21 edits, so merging the entire
# file creates broad conflicts. Port only the small Not Interested settings section.
settings = Path(FILES[1])
source = settings.read_text()
state_anchor = "    val uriHandler = LocalUriHandler.current\n    val coroutineScope = rememberCoroutineScope()\n"
state_line = "    val notInterestedItems by sharedViewModel.getNotInterestedItems().collectAsStateWithLifecycle(initialValue = emptyList())\n"
if state_line not in source:
    if source.count(state_anchor) != 1:
        raise SystemExit("Could not uniquely locate SettingScreen state insertion point.")
    source = source.replace(state_anchor, state_anchor + state_line, 1)
expanded_state = "    var showNotInterestedItems by rememberSaveable { mutableStateOf(false) }\n"
if expanded_state not in source:
    if source.count(state_line) != 1:
        raise SystemExit("Could not uniquely locate Not Interested expansion state insertion point.")
    source = source.replace(state_line, state_line + expanded_state, 1)

section_anchor = '        item(key = "listening_history") {'
section = """        item(key = "not_interested") {
            SettingGroup(title = "Not Interested") {
                SettingItem(
                    title = if (showNotInterestedItems) "Hide excluded recommendations" else "Manage excluded recommendations",
                    subtitle = if (showNotInterestedItems) "Tap an item below to restore it to Home." else "View or restore songs, albums, artists, videos and recommended playlists hidden from Home.",
                    onClick = { showNotInterestedItems = !showNotInterestedItems },
                )
                if (showNotInterestedItems) {
                    if (notInterestedItems.isEmpty()) {
                        SettingItem(
                            title = "No hidden recommendations",
                            subtitle = "Songs, albums, artists, videos and recommended playlists you hide from Home will appear here.",
                        )
                    } else {
                        notInterestedItems.forEach { excluded ->
                            SettingItem(
                                title = excluded.title.ifBlank { excluded.id },
                                subtitle = "${excluded.kind.replaceFirstChar { it.uppercase() }} · Tap to restore to recommendations",
                                onClick = { sharedViewModel.restoreNotInterestedItem(excluded.id) },
                            )
                        }
                    }
                }
            }
        }
"""
if 'item(key = "not_interested")' not in source:
    if source.count(section_anchor) != 1:
        raise SystemExit("Could not uniquely locate the listening-history settings section.")
    source = source.replace(section_anchor, section + section_anchor, 1)
settings.write_text(source)

# ModalBottomSheet also contains unrelated V20 glass and playback changes. Port
# only the Home playlist pin and Not Interested callbacks into the reconstructed file.
sheet = Path(FILES[3])
source = sheet.read_text()
def replace_once(old, new, description):
    global source
    count = source.count(old)
    if count == 1:
        source = source.replace(old, new, 1)
    elif count != 0:
        raise SystemExit(f"Expected one {description} anchor, found {count}.")

playlist_import = "import com.maxrave.domain.data.entities.PlaylistEntity\n"
pin_import = "import com.maxrave.simpmusic.ui.icon.PushPin\n"
entity_anchor = "import com.maxrave.domain.data.entities.LocalPlaylistEntity\n"
if playlist_import not in source:
    replace_once(entity_anchor, entity_anchor + playlist_import, "PlaylistEntity import")
if pin_import not in source:
    icon_anchor = next((line for line in source.splitlines(True) if line.startswith("import com.maxrave.simpmusic.ui.icon.")), None)
    if icon_anchor is None:
        raise SystemExit("Could not locate icon imports for playlist pin action.")
    replace_once(icon_anchor, icon_anchor + pin_import, "PushPin icon import")

# Add only the parameters required by the V21 Home call. Preserve every
# parameter already present in the reconstructed V20/Cloud-Sync signature.
function_start = source.find("fun PlaylistBottomSheet(")
signature_end = source.find(") {", function_start)
if function_start < 0 or signature_end < 0:
    raise SystemExit("Could not locate PlaylistBottomSheet function signature.")
signature = source[function_start:signature_end]
missing_parameters = []
if "isPinnedOnHome:" not in signature:
    missing_parameters.append("    isPinnedOnHome: Boolean = false,\n")
if "onTogglePinOnHome:" not in signature:
    missing_parameters.append("    onTogglePinOnHome: (() -> Unit)? = null,\n")
if "saveAs:" not in signature and "saveAs =" in Path(FILES[0]).read_text():
    missing_parameters.append("    saveAs: PlaylistEntity? = null,\n")
# The reconstructed Cloud-Sync sheet predates V21's defaults. Keep callers
# source-compatible; the personal playlist shelf explicitly opts into its
# own-playlist actions below.
if "isYourYouTubePlaylist: Boolean," in signature:
    source = source.replace(
        "    isYourYouTubePlaylist: Boolean,",
        "    isYourYouTubePlaylist: Boolean = false,",
        1,
    )
if "onSaveToLocal: () -> Unit," in signature:
    source = source.replace(
        "    onSaveToLocal: () -> Unit,",
        "    onSaveToLocal: () -> Unit = {},",
        1,
    )
# Recalculate after the default-value substitutions changed signature length.
signature_end = source.find(") {", function_start)
if signature_end < 0:
    raise SystemExit("Could not recalculate PlaylistBottomSheet signature boundary.")
if missing_parameters:
    source = source[:signature_end] + "\n" + "".join(missing_parameters) + source[signature_end:]
signature_end = source.find(") {", function_start)
signature = source[function_start:signature_end]
for required in ("isPinnedOnHome:", "onTogglePinOnHome:"):
    if required not in signature:
        raise SystemExit(f"PlaylistBottomSheet signature missing {required}")
pin_anchor = """                if (isYourYouTubePlaylist) {
                    ActionButton(icon = SimpIcons.Edit, text = Res.string.edit_title) {"""
pin_block = """                if (onTogglePinOnHome != null) {
                    ActionButton(
                        icon = SimpIcons.PushPin,
                        text = null,
                        textString = if (isPinnedOnHome) "Unpin from Home" else "Pin to Home",
                    ) {
                        onTogglePinOnHome.invoke()
                        hideModalBottomSheet()
                    }
                }
"""
if "textString = if (isPinnedOnHome)" not in source:
    replace_once(pin_anchor, pin_block + pin_anchor, "playlist pin action")

now_signature = """    onYouTubeDislike: (videoId: String) -> Unit = {},
    dataStoreManager: DataStoreManager = koinInject<DataStoreManager>(),
) {"""
now_signature_new = """    onYouTubeDislike: (videoId: String) -> Unit = {},
    dataStoreManager: DataStoreManager = koinInject<DataStoreManager>(),
    onNotInterested: ((videoId: String, title: String) -> Unit)? = null,
) {"""
if "onNotInterested:" not in source:
    replace_once(now_signature, now_signature_new, "NowPlayingBottomSheet parameter")
not_interested_anchor = """                    CheckBoxActionButton(
                        defaultChecked = uiState.songUIState.liked,"""
not_interested_block = """                    if (onNotInterested != null) {
                        ActionButton(
                            icon = SimpIcons.ThumbDownOutline,
                            text = null,
                            textString = "Not interested",
                        ) {
                            val videoId = uiState.songUIState.videoId
                            if (videoId.isNotBlank()) {
                                hideModalBottomSheet()
                                onNotInterested.invoke(videoId, uiState.songUIState.title)
                            }
                        }
                    }
"""
if "textString = \"Not interested\"" not in source:
    replace_once(not_interested_anchor, not_interested_block + not_interested_anchor, "Not Interested action")
sheet.write_text(source)

# Keep nullable browseId from another module in a stable local value before
# prefix checks, so Kotlin can smart-cast it safely.
adapter = Path(FILES[2])
source = adapter.read_text()
filter_anchor = "        data.contents.filter { content ->\n            content == null || when {"
filter_replacement = "        data.contents.filter { content ->\n            val stableBrowseId = content?.browseId\n            content == null || when {"
if filter_anchor in source:
    source = source.replace(filter_anchor, filter_replacement, 1)
old_filter = '''!content.browseId.isNullOrBlank() &&
                    !content.browseId.startsWith("UC") &&
                    !content.browseId.startsWith("MPSP") ->
                    content.browseId !in excludedRecommendationIds'''
new_filter = '''!stableBrowseId.isNullOrBlank() &&
                    !stableBrowseId.startsWith("UC") &&
                    !stableBrowseId.startsWith("MPSP") ->
                    stableBrowseId !in excludedRecommendationIds'''
if old_filter in source:
    source = source.replace(old_filter, new_filter, 1)
# Song recommendations get their own explicit Not Interested action on long press,
# matching the album-card behavior instead of opening the generic playback sheet.
song_anchor = """    } else {
        HomeItemSong(
            onClick = { temp.playRadio(viewModel) },
            onLongClick = { onLongClick(temp) },
            data = temp,
            fillMaxWidth = fillMaxWidth,
            onPlay = temp.hoverPlay(viewModel),
        )
    }
}"""
song_replacement = """    } else {
        var showSongMenu by remember { mutableStateOf(false) }
        HomeItemSong(
            onClick = { temp.playRadio(viewModel) },
            onLongClick = { if (onNotInterested != null) showSongMenu = true else onLongClick(temp) },
            data = temp,
            fillMaxWidth = fillMaxWidth,
            onPlay = temp.hoverPlay(viewModel),
        )
        if (showSongMenu && onNotInterested != null) {
            AlertDialog(
                onDismissRequest = { showSongMenu = false },
                title = { Text("Song options") },
                text = { Text("Hide this song from Home recommendations? It will remain in your library.") },
                confirmButton = {
                    TextButton(
                        onClick = {
                            showSongMenu = false
                            temp.videoId?.takeIf { it.isNotBlank() }?.let { onNotInterested.invoke(it, temp.title, "song") }
                        },
                    ) { Text("Not interested") }
                },
                dismissButton = {
                    TextButton(onClick = { showSongMenu = false }) { Text("Cancel") }
                },
            )
        }
    }
}"""
if source.count(song_anchor) != 1:
    raise SystemExit(f"Expected one Home song-card long-press block, found {source.count(song_anchor)}")
source = source.replace(song_anchor, song_replacement, 1)
adapter.write_text(source)

# SharedViewModel has substantial V20/V21 divergence. Port only the three
# isolated V21 state blocks rather than merging the entire view-model file.
view_model = Path(FILES[4])
source = view_model.read_text()
updated_view_model = git_show("origin/Version-Upgrade-2.8", FILES[4])

def extract_block(text, start_marker, end_marker, description):
    start = text.find(start_marker)
    end = text.find(end_marker, start + len(start_marker))
    if start < 0 or end < 0:
        raise SystemExit(f"Could not extract {description} from V21 SharedViewModel.")
    return text[start:end]

model_block = extract_block(
    updated_view_model,
    "data class NotInterestedItem(",
    "// DataStore key for the kotlin-footguns star prompt.",
    "Home exclusion model and keys",
)
model_anchor = "// DataStore key for the kotlin-footguns star prompt."
if "data class NotInterestedItem(" not in source:
    if source.count(model_anchor) != 1:
        raise SystemExit("Could not uniquely locate SharedViewModel model insertion point.")
    source = source.replace(model_anchor, model_block + model_anchor, 1)

flow_block = extract_block(
    updated_view_model,
    "    private val notInterestedItemsFlow:",
    "    private val _isCheckingUpdate",
    "Home exclusion DataStore flows",
)
flow_anchor = "    private val appIdentity: AppIdentity by inject()\n"
if "private val notInterestedItemsFlow:" not in source:
    if source.count(flow_anchor) != 1:
        raise SystemExit("Could not uniquely locate SharedViewModel flow insertion point.")
    source = source.replace(flow_anchor, flow_anchor + flow_block, 1)

methods_block = extract_block(
    updated_view_model,
    "    /** Persist Home recommendation exclusions independently",
    "    fun cachedPromos(): Flow<List<Promo>> =",
    "Home exclusion and playlist pin methods",
)
methods_anchor = "    fun getString(key: String)"
if "fun addNotInterestedItem(" not in source:
    if source.count(methods_anchor) != 1:
        raise SystemExit("Could not uniquely locate SharedViewModel method insertion point.")
    source = source.replace(methods_anchor, methods_block + methods_anchor, 1)

view_model.write_text(source)

checks = {
    FILES[0]: ("setYouTubePlaylistPinned",),
    FILES[1]: ("restoreNotInterestedItem", "showNotInterestedItems", "Manage excluded recommendations"),
    FILES[2]: ("onNotInterested", "Song options", "Hide this song from Home recommendations?", "stableBrowseId !in excludedRecommendationIds", "content.videoId !in excludedRecommendationIds"),
    FILES[3]: ("onNotInterested", "onTogglePinOnHome", "textString = if (isPinnedOnHome)", "saveAs: PlaylistEntity?"),
    FILES[4]: ("addNotInterestedItem", "PINNED_YOUTUBE_PLAYLISTS_KEY"),
}
for relative, markers in checks.items():
    content = Path(relative).read_text()
    for marker in markers:
        if marker not in content:
            raise SystemExit(f"V21 merge verification missing {marker!r} in {relative}")
print("V21 Home playlist pinning and Not Interested changes merged and verified.")
