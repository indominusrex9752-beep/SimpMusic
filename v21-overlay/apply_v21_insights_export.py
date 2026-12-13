#!/usr/bin/env python3
"""Add a shareable CSV export for the currently selected Insights period."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/analytics/AnalyticsScreen.kt")
source = path.read_text()

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    "import com.maxrave.simpmusic.expect.ui.DesktopMiniPlayerClearance\n",
    "import com.maxrave.simpmusic.expect.shareImage\n"
    "import com.maxrave.simpmusic.expect.ui.DesktopMiniPlayerClearance\n",
    "Insights CSV share import",
)
replace_once(
    "import com.maxrave.simpmusic.ui.component.LiquidGlassIconButton\n",
    "import com.maxrave.simpmusic.ui.component.LiquidGlassIconButton\n"
    "import com.maxrave.simpmusic.ui.component.LiquidGlassContainer\n",
    "Insights CSV glass button import",
)
replace_once(
    "import org.koin.compose.koinInject\n",
    "import kotlinx.coroutines.launch\n"
    "import androidx.compose.runtime.rememberCoroutineScope\n"
    "import org.koin.compose.koinInject\n",
    "Insights CSV coroutine imports",
)
replace_once(
    "    val accountName by analyticsViewModel.accountName.collectAsStateWithLifecycle()\n",
    "    val accountName by analyticsViewModel.accountName.collectAsStateWithLifecycle()\n"
    "    val exportScope = rememberCoroutineScope()\n",
    "Insights CSV coroutine scope",
)
replace_once(
    "            DayRangePill(\n",
    """            LiquidGlassContainer(
                backdrop = headerBackdrop,
                modifier = Modifier.size(48.dp),
                shape = RoundedCornerShape(24.dp),
                highlight = Highlight(width = 1.dp),
            ) {
                Box(
                    modifier = Modifier.fillMaxSize().clip(RoundedCornerShape(24.dp)).clickable {
                        exportScope.launch {
                            shareImage(
                                bytes = analyticsCsv(uiState, accountName).encodeToByteArray(),
                                fileName = "simpmusic-insights.csv",
                                chooserTitle = "Share listening report",
                                mimeType = "text/csv",
                            )
                        }
                    },
                    contentAlignment = Alignment.Center,
                ) {
                    Text("CSV", style = typo().labelMedium, color = Color.White)
                }
            }
            DayRangePill(
""",
    "Insights CSV export action",
)
replace_once(
    "@Composable\nprivate fun SectionHeader(",
    """private fun csvCell(value: Any?): String {
    val quote = 34.toChar()
    val escaped = value?.toString().orEmpty().replace(quote.toString(), "$quote$quote")
    return "$quote$escaped$quote"
}

private fun analyticsCsv(
    state: AnalyticsUiState,
    accountName: String?,
): String = buildString {
    appendLine("section,rank,title,artist_or_detail,id,plays,seconds")
    fun row(vararg values: Any?) {
        appendLine(values.joinToString(",") { csvCell(it) })
    }
    row("report", "", "account", accountName)
    row("report", "", "period_start", state.periodStart)
    row("report", "", "period_end", state.periodEnd)
    state.stats.data?.let { stats ->
        row("summary", "", "plays", "", "", stats.plays)
        row("summary", "", "listened_seconds", "", "", stats.listenedSeconds)
        row("summary", "", "distinct_tracks", "", "", stats.distinctTracks)
        row("summary", "", "distinct_albums", "", "", stats.distinctAlbums)
        row("summary", "", "distinct_artists", "", "", stats.distinctArtists)
        row("summary", "", "new_artists", "", "", stats.newArtists)
        row("summary", "", "active_days", "", "", stats.activeDays)
        row("summary", "", "busiest_day", stats.busiestDay, "", stats.busiestDayPlays)
    }
    state.topTracks.data.orEmpty().forEachIndexed { index, (plays, song) ->
        row("track", index + 1, song.title, song.artistName?.connectArtists(), song.videoId, plays.playCount, plays.totalListeningTime)
    }
    state.topArtists.data.orEmpty().forEachIndexed { index, (plays, artist) ->
        row("artist", index + 1, artist.name, "", artist.channelId, plays.playCount)
    }
    state.topAlbums.data.orEmpty().forEachIndexed { index, (plays, album) ->
        row("album", index + 1, album.title, album.artistName?.joinToString(" & "), album.browseId, plays.playCount)
    }
    state.listeningYear.data?.playsByDay?.toSortedMap()?.forEach { (day, plays) ->
        row("daily", "", day, "", "", plays)
    }
}

@Composable
private fun SectionHeader(""",
    "Insights CSV serializer",
)
path.write_text(source)
print("Insights can now export the selected period, summary, top tracks/artists/albums and listening-year daily counts as CSV.")
