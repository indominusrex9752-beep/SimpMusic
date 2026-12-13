#!/usr/bin/env python3
"""Connect selected 2.8 playback controls to the existing SimpMusic UI."""
from pathlib import Path

root = Path(".")
def replace_once(path: str, old: str, new: str, label: str) -> None:
    file = root / path
    source = file.read_text()
    if source.count(old) != 1:
        raise SystemExit(f"{path}: {label} anchor count is {source.count(old)}")
    file.write_text(source.replace(old, new, 1))

vm = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/NowPlayingBottomSheetViewModel.kt"
replace_once(vm,
"""                is NowPlayingBottomSheetUIEvent.SetSleepTimer -> {
                    if (ev.cancel) {
                        mediaPlayerHandler.sleepStop()
                        makeToast(getString(Res.string.sleep_timer_off_done))
                    } else if (ev.minutes > 0) {
                        mediaPlayerHandler.sleepStart(ev.minutes)
                    }
                }
""",
"""                is NowPlayingBottomSheetUIEvent.SetSleepTimer -> {
                    when (val choice = ev.choice) {
                        null -> {
                            mediaPlayerHandler.sleepStop()
                            makeToast(getString(Res.string.sleep_timer_off_done))
                        }
                        is SleepTimerChoice.Minutes -> mediaPlayerHandler.sleepStart(choice.minutes)
                        is SleepTimerChoice.Songs -> mediaPlayerHandler.sleepAfterSongs(choice.count)
                        SleepTimerChoice.EndOfQueue -> mediaPlayerHandler.sleepAtQueueEnd()
                    }
                }
""", "sleep timer event handling")
replace_once(vm,
"""    data class SetSleepTimer(
        val cancel: Boolean = false,
        val minutes: Int = 0,
    ) : NowPlayingBottomSheetUIEvent()
""",
"""    data class SetSleepTimer(
        val choice: SleepTimerChoice?,
    ) : NowPlayingBottomSheetUIEvent()
""", "sleep timer event shape")
replace_once(vm, "sealed class NowPlayingBottomSheetUIEvent {\n",
"""sealed interface SleepTimerChoice {
    data class Minutes(val minutes: Int) : SleepTimerChoice
    data class Songs(val count: Int) : SleepTimerChoice
    data object EndOfQueue : SleepTimerChoice
}

sealed class NowPlayingBottomSheetUIEvent {
""", "sleep timer choice model")

shared = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt"
replace_once(
    shared,
    """        viewModelScope.launch {
            mediaPlayerHandler.clearMediaItems()
            songRepository.insertSong(track.toSongEntity()).lastOrNull()?.let {
""",
    """        viewModelScope.launch {
            mediaPlayerHandler.clearMediaItems()
            mediaPlayerHandler.onSongChosen(track.videoId)
            songRepository.insertSong(track.toSongEntity()).lastOrNull()?.let {
""",
    "manual track selection notification",
)
replace_once(
    shared,
    """        _dislikingVideoId.value = videoId
        viewModelScope.launch {
""",
    """        _dislikingVideoId.value = videoId
        mediaPlayerHandler.onSongDisliked(videoId)
        viewModelScope.launch {
""",
    "manual dislike notification",
)

sheet_path = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/ModalBottomSheet.kt"
sheet = (root / sheet_path).read_text()
def edit(old: str, new: str, label: str) -> None:
    global sheet
    if sheet.count(old) != 1:
        raise SystemExit(f"{sheet_path}: {label} anchor count is {sheet.count(old)}")
    sheet = sheet.replace(old, new, 1)

edit("import com.maxrave.domain.mediaservice.handler.MediaPlayerHandler\n",
     "import com.maxrave.domain.mediaservice.handler.MediaPlayerHandler\nimport com.maxrave.domain.mediaservice.handler.PlaylistType\nimport com.maxrave.domain.utils.isEndlessQueueId\n",
     "queue imports")
edit("import com.maxrave.simpmusic.viewModel.NowPlayingBottomSheetViewModel\n",
     "import com.maxrave.simpmusic.viewModel.NowPlayingBottomSheetViewModel\nimport com.maxrave.simpmusic.viewModel.SleepTimerChoice\n",
     "choice import")
edit("const val END_OF_SONG_SENTINEL = Int.MAX_VALUE\n",
     "const val END_OF_SONG_SENTINEL = Int.MAX_VALUE\nprivate const val END_OF_QUEUE_SENTINEL = Int.MAX_VALUE - 1\nprivate const val SONGS_SENTINEL = Int.MAX_VALUE - 2\n",
     "timer sentinels")
edit("""        SleepTimerBottomSheet(onDismiss = { sleepTimer = false }) { minutes: Int ->
            if (setSleepTimerEnable) {
                viewModel.onUIEvent(
                    NowPlayingBottomSheetUIEvent.SetSleepTimer(
                        cancel = false,
                        minutes = minutes,
                    ),
                )
            }
        }
""",
"""        SleepTimerBottomSheet(onDismiss = { sleepTimer = false }) { choice ->
            if (setSleepTimerEnable) viewModel.onUIEvent(NowPlayingBottomSheetUIEvent.SetSleepTimer(choice))
        }
""", "timer choice callback")
edit("""                            NowPlayingBottomSheetUIEvent.SetSleepTimer(
                                cancel = true,
                            ),
""",
"""                            NowPlayingBottomSheetUIEvent.SetSleepTimer(choice = null),
""", "timer cancellation")
edit("""                            // timeRemaining > 0 → countdown mode, -1 → end-of-song mode, 0 → off
                            val isEndOfSong = sleepTimerState.timeRemaining == -1
                            val isRunning = sleepTimerState.timeRemaining > 0 || isEndOfSong
""",
"""                            val isRunning =
                                sleepTimerState.timeRemaining > 0 ||
                                    sleepTimerState.songsLeft > 0 ||
                                    sleepTimerState.atQueueEnd
""", "timer active state")
edit("""                                        textString =
                                            if (isEndOfSong) {
                                                stringResource(Res.string.sleep_timer_end_of_song)
                                            } else {
                                                stringResource(Res.string.sleep_timer, sleepTimerState.timeRemaining.toString())
                                            },
""",
"""                                        textString =
                                            when {
                                                sleepTimerState.atQueueEnd -> "End of queue"
                                                sleepTimerState.songsLeft == 1 -> stringResource(Res.string.sleep_timer_end_of_song)
                                                sleepTimerState.songsLeft > 1 -> "\${sleepTimerState.songsLeft} songs left"
                                                else -> stringResource(Res.string.sleep_timer, sleepTimerState.timeRemaining.toString())
                                            },
""", "timer active label")

start = sheet.index("fun SleepTimerBottomSheet(")
start = sheet.rfind("@OptIn(ExperimentalMaterial3Api::class)", 0, start)
candidates = [p for p in (sheet.find("\n@OptIn(", start + 20), sheet.find("\n@Composable\nfun ", start + 20)) if p >= 0]
if start < 0 or not candidates:
    raise SystemExit("Could not locate SleepTimerBottomSheet function boundaries")
end = min(candidates)
fn = """@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SleepTimerBottomSheet(
    onDismiss: () -> Unit,
    mediaPlayerHandler: MediaPlayerHandler = koinInject(),
    onSetTimer: (SleepTimerChoice) -> Unit,
) {
    val scope = rememberCoroutineScope()
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val queueData by mediaPlayerHandler.queueData.collectAsState()
    val queueNeverEnds = queueData?.data?.playlistId?.isEndlessQueueId() == true
    val albumQueue = queueData?.data?.playlistType == PlaylistType.ALBUM
    var selected by rememberSaveable { mutableIntStateOf(-1) }
    var songCount by rememberSaveable { mutableIntStateOf(3) }
    var custom by rememberSaveable { mutableStateOf(false) }
    var customMinutes by rememberSaveable { mutableStateOf("") }
    data class Preset(val label: String, val minutes: Int)
    val presets = listOf(Preset("5 min", 5), Preset("10 min", 10), Preset("15 min", 15), Preset("30 min", 30), Preset("45 min", 45), Preset("1 hour", 60))
    val enabled = (selected > 0 && !custom) || (custom && (customMinutes.toIntOrNull() ?: 0) > 0)

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = sheetState,
        containerColor = Color.Transparent,
        contentColor = Color.Transparent,
        dragHandle = null,
        scrimColor = Color.Black.copy(alpha = .5f),
        contentWindowInsets = { WindowInsets(0, 0, 0, 0) },
    ) {
        SheetSurface(flatShape = RoundedCornerShape(topStart = 16.dp, topEnd = 16.dp)) {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 16.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Spacer(Modifier.height(8.dp))
                Card(
                    modifier = Modifier.width(40.dp).height(4.dp),
                    colors = CardDefaults.cardColors().copy(containerColor = rememberSurfaceDarkColors().disabled),
                    shape = RoundedCornerShape(50),
                ) {}
                Spacer(Modifier.height(16.dp))
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Image(imageVector = SimpIcons.AccessAlarm, contentDescription = null, colorFilter = ColorFilter.tint(seed), modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("Sleep timer", style = typo().titleMedium, color = rememberSurfaceDarkColors().content)
                }
                Spacer(Modifier.height(16.dp))
                presets.chunked(3).forEach { row ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        row.forEach { preset ->
                            val active = selected == preset.minutes && !custom
                            OutlinedButton(
                                onClick = { selected = preset.minutes; custom = false; customMinutes = "" },
                                modifier = Modifier.weight(1f),
                                shape = RoundedCornerShape(12.dp),
                                colors = ButtonDefaults.outlinedButtonColors(containerColor = if (active) seed.copy(alpha = .15f) else Color.Transparent),
                                border = BorderStroke(if (active) 1.5.dp else 1.dp, if (active) seed else rememberSurfaceDarkColors().disabled),
                                contentPadding = PaddingValues(vertical = 10.dp, horizontal = 4.dp),
                            ) {
                                Text(preset.label, style = typo().bodySmall, color = if (active) seed else rememberSurfaceDarkColors().subtitle)
                            }
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    val endSong = selected == END_OF_SONG_SENTINEL
                    OutlinedButton(
                        onClick = { selected = END_OF_SONG_SENTINEL; custom = false },
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = if (endSong) seed.copy(alpha = .15f) else Color.Transparent),
                        border = BorderStroke(if (endSong) 1.5.dp else 1.dp, if (endSong) seed else rememberSurfaceDarkColors().disabled),
                    ) { Text("End of song", color = if (endSong) seed else rememberSurfaceDarkColors().subtitle) }
                    val endQueue = selected == END_OF_QUEUE_SENTINEL
                    OutlinedButton(
                        onClick = { selected = END_OF_QUEUE_SENTINEL; custom = false },
                        modifier = Modifier.weight(1f),
                        enabled = !queueNeverEnds,
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = if (endQueue) seed.copy(alpha = .15f) else Color.Transparent),
                        border = BorderStroke(if (endQueue) 1.5.dp else 1.dp, if (endQueue) seed else rememberSurfaceDarkColors().disabled),
                    ) { Text(if (albumQueue) "End of album" else "End of queue", color = if (endQueue) seed else rememberSurfaceDarkColors().subtitle) }
                }
                Spacer(Modifier.height(8.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    val songs = selected == SONGS_SENTINEL
                    OutlinedButton(
                        onClick = { selected = SONGS_SENTINEL; custom = false },
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = if (songs) seed.copy(alpha = .15f) else Color.Transparent),
                        border = BorderStroke(if (songs) 1.5.dp else 1.dp, if (songs) seed else rememberSurfaceDarkColors().disabled),
                    ) { Text("Songs", color = if (songs) seed else rememberSurfaceDarkColors().subtitle) }
                    OutlinedButton(
                        onClick = { custom = true; selected = -1 },
                        modifier = Modifier.weight(1f),
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = if (custom) seed.copy(alpha = .15f) else Color.Transparent),
                        border = BorderStroke(if (custom) 1.5.dp else 1.dp, if (custom) seed else rememberSurfaceDarkColors().disabled),
                    ) { Text("Custom", color = if (custom) seed else rememberSurfaceDarkColors().subtitle) }
                }
                AnimatedVisibility(visible = selected == SONGS_SENTINEL) {
                    Row(Modifier.fillMaxWidth().padding(top = 12.dp), horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically) {
                        TextButton(onClick = { if (songCount > 2) songCount-- }, enabled = songCount > 2) { Text("−") }
                        Text("$songCount songs", style = typo().titleMedium, color = rememberSurfaceDarkColors().content)
                        TextButton(onClick = { if (songCount < 99) songCount++ }, enabled = songCount < 99) { Text("+") }
                    }
                }
                AnimatedVisibility(visible = custom) {
                    OutlinedTextField(
                        value = customMinutes,
                        onValueChange = { value -> if (value.all { it.isDigit() } && value.length <= 4) customMinutes = value },
                        label = { Text("Minutes", style = typo().bodySmall) },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().padding(top = 12.dp),
                        shape = RoundedCornerShape(12.dp),
                    )
                }
                Spacer(Modifier.height(16.dp))
                Button(
                    onClick = {
                        val choice = when {
                            custom -> customMinutes.toIntOrNull()?.takeIf { it > 0 }?.let { SleepTimerChoice.Minutes(it) }
                            selected == END_OF_SONG_SENTINEL -> SleepTimerChoice.Songs(1)
                            selected == END_OF_QUEUE_SENTINEL -> SleepTimerChoice.EndOfQueue
                            selected == SONGS_SENTINEL -> SleepTimerChoice.Songs(songCount)
                            selected > 0 -> SleepTimerChoice.Minutes(selected)
                            else -> null
                        }
                        if (choice != null) {
                            onSetTimer(choice)
                            scope.launch { sheetState.hide(); onDismiss() }
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp),
                    enabled = enabled,
                    colors = ButtonDefaults.buttonColors(containerColor = seed, disabledContainerColor = seed.copy(alpha = .3f)),
                ) {
                    Text("Set", style = typo().labelSmall, color = rememberSurfaceDarkColors().content, modifier = Modifier.padding(vertical = 4.dp))
                }
                Spacer(Modifier.height(8.dp))
                EndOfModalBottomSheet()
            }
        }
    }
}
"""
sheet = sheet[:start] + fn + sheet[end:]
(root / sheet_path).write_text(sheet)
print("Song-count, end-of-song and end-of-queue sleep timer choices connected.")
