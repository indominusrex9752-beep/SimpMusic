#!/usr/bin/env python3
"""Port official 2.8 pending feedback for YouTube Liked without replacing custom player layouts."""
from pathlib import Path
import shutil

root = Path(".")
component = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/player/content"
glyph_source = root / "v21-overlay/YouTubeLikedGlyph.kt"
glyph_target = root / f"{component}/YouTubeLikedGlyph.kt"
if not glyph_source.is_file():
    raise SystemExit("Official YouTubeLikedGlyph.kt is missing")
shutil.copyfile(glyph_source, glyph_target)


def edit(path: str, replacements: list[tuple[str, str, str]]) -> None:
    file = root / path
    source = file.read_text()
    for old, new, label in replacements:
        count = source.count(old)
        if count != 1:
            raise SystemExit(f"{path}: {label} expected one anchor, found {count}")
        source = source.replace(old, new, 1)
    file.write_text(source)


shared = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt"
edit(shared, [
    (
        "    private var _likeStatus = MutableStateFlow(YouTubeLikeStatus.INDIFFERENT)\n"
        "    val likeStatus: StateFlow<YouTubeLikeStatus> = _likeStatus\n"
        "    private var likeStatusJob: Job? = null\n",
        """    private var _likeStatus = MutableStateFlow(YouTubeLikeStatus.INDIFFERENT)
    val likeStatus: StateFlow<YouTubeLikeStatus> = _likeStatus
    private var likeStatusJob: Job? = null

    // Track in-flight requests by video id so a track change cannot inherit another song's spinner.
    private val _youTubeLikingVideoIds = MutableStateFlow<Set<String>>(emptySet())
    val isYouTubeLikePending: StateFlow<Boolean> =
        combine(_youTubeLikingVideoIds, mediaPlayerHandler.nowPlaying) { pending, now ->
            now?.mediaId?.let { it in pending } == true
        }.stateIn(viewModelScope, SharingStarted.Eagerly, false)
""",
        "YouTube Liked pending state",
    ),
    (
        """    fun addToYouTubeLiked() {
        viewModelScope.launch {
            val videoId = mediaPlayerHandler.nowPlaying.first()?.mediaId
            if (videoId != null) {
                val like = likeStatus.value == YouTubeLikeStatus.LIKE
                if (!like) {
                    songRepository
                        .addToYouTubeLiked(
                            mediaPlayerHandler.nowPlaying.first()?.mediaId,
                        ).collect { response ->
                            if (response == 200) {
                                makeToast(getString(Res.string.added_to_youtube_liked))
                                getLikeStatus(videoId)
                            } else {
                                makeToast(getString(Res.string.error))
                            }
                        }
                } else {
                    songRepository
                        .removeFromYouTubeLiked(
                            mediaPlayerHandler.nowPlaying.first()?.mediaId,
                        ).collect {
                            if (it == 200) {
                                makeToast(getString(Res.string.removed_from_youtube_liked))
                                getLikeStatus(videoId)
                            } else {
                                makeToast(getString(Res.string.error))
                            }
                        }
                }
            }
        }
    }
""",
        """    fun addToYouTubeLiked() {
        val videoId = mediaPlayerHandler.nowPlaying.value?.mediaId
        if (videoId.isNullOrEmpty() || videoId in _youTubeLikingVideoIds.value) return
        _youTubeLikingVideoIds.update { it + videoId }
        viewModelScope.launch {
            try {
                val like = likeStatus.value == YouTubeLikeStatus.LIKE
                val request =
                    if (!like) songRepository.addToYouTubeLiked(videoId)
                    else songRepository.removeFromYouTubeLiked(videoId)
                request.collect { response ->
                    if (response == 200) {
                        setYouTubeLikeStatusFor(videoId, if (!like) YouTubeLikeStatus.LIKE else YouTubeLikeStatus.INDIFFERENT)
                        makeToast(getString(if (!like) Res.string.added_to_youtube_liked else Res.string.removed_from_youtube_liked))
                    } else {
                        makeToast(getString(Res.string.error))
                    }
                }
            } finally {
                _youTubeLikingVideoIds.update { it - videoId }
            }
        }
    }

    private fun setYouTubeLikeStatusFor(videoId: String, status: YouTubeLikeStatus) {
        if (mediaPlayerHandler.nowPlaying.value?.mediaId == videoId) {
            likeStatusJob?.cancel()
            _likeStatus.value = status
        }
    }
""",
        "YouTube Liked request handling",
    ),
])

state_path = f"{component}/NowPlayingContentState.kt"
edit(state_path, [
    (
        "    val likeStatus: Boolean,\n",
        "    val likeStatus: Boolean,\n    val youTubeLikePending: Boolean = false,\n",
        "NowPlayingContentState pending field",
    ),
])

screen_path = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/player/NowPlayingScreen.kt"
edit(screen_path, [
    (
        "    val likeStatus by sharedViewModel.likeStatus.collectAsStateWithLifecycle()\n",
        "    val likeStatus by sharedViewModel.likeStatus.collectAsStateWithLifecycle()\n"
        "    val isYouTubeLikePending by sharedViewModel.isYouTubeLikePending.collectAsStateWithLifecycle()\n",
        "NowPlayingScreen pending collection",
    ),
    (
        "            likeStatus = likeStatus == YouTubeLikeStatus.LIKE,\n",
        "            likeStatus = likeStatus == YouTubeLikeStatus.LIKE,\n"
        "            youTubeLikePending = isYouTubeLikePending,\n",
        "NowPlayingContentState pending binding",
    ),
])

spotify_path = f"{component}/NowPlayingContentSpotify.kt"
edit(spotify_path, [
    (
        """            Crossfade(
                targetState = state.likeStatus,
            ) {
                if (it) {
                    IconButton(
                        modifier =
                            Modifier
                                .size(24.dp)
                                .aspectRatio(1f)
                                .clip(
                                    CircleShape,
                                ),
                        onClick = {
                            actions.onAddToYouTubeLiked()
                        },
                    ) {
                        Icon(imageVector = SimpIcons.CheckCircle, tint = Color.White, contentDescription = "")
                    }
                } else {
                    IconButton(
                        modifier =
                            Modifier
                                .size(24.dp)
                                .aspectRatio(1f)
                                .clip(
                                    CircleShape,
                                ),
                        onClick = {
                            actions.onAddToYouTubeLiked()
                        },
                    ) {
                        Icon(
                            imageVector = SimpIcons.AddCircleOutline,
                            tint = Color.White,
                            contentDescription = "",
                        )
                    }
                }
            }
""",
        """            IconButton(
                modifier = Modifier.size(24.dp).aspectRatio(1f),
                onClick = { actions.onAddToYouTubeLiked() },
            ) {
                YouTubeLikedGlyph(
                    liked = state.likeStatus,
                    pending = state.youTubeLikePending,
                    videoId = state.videoId,
                    tint = Color.White,
                )
            }
""",
        "Spotify YouTube Liked button",
    ),
])

m3_path = f"{component}/NowPlayingContentM3Expressive.kt"
edit(m3_path, [
    (
        """                Crossfade(targetState = state.likeStatus) { liked ->
                    Icon(
                        imageVector = if (liked) SimpIcons.CheckCircle else SimpIcons.AddCircleOutline,
                        contentDescription = "",
                    )
                }
""",
        """                YouTubeLikedGlyph(
                    liked = state.likeStatus,
                    pending = state.youTubeLikePending,
                    videoId = state.videoId,
                )
""",
        "M3 YouTube Liked button",
    ),
])
print("Official YouTube Liked request state and animated feedback integrated into Spotify and M3 player styles.")
