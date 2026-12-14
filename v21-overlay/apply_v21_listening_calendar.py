#!/usr/bin/env python3
"""Integrate the official 2.8 listening calendar into the custom Insights V4 screen."""
from pathlib import Path
import re
import shutil

ROOT = Path(".")
VM_PATH = ROOT / "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/AnalyticsViewModel.kt"
SCREEN_PATH = ROOT / "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/analytics/AnalyticsScreen.kt"
STRINGS_PATH = ROOT / "composeApp/src/commonMain/composeResources/values/strings.xml"
CALENDAR_SOURCE = ROOT / "v21-overlay/ListeningCalendar.kt"
CALENDAR_TARGET = ROOT / "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/analytics/ListeningCalendar.kt"


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one insertion point, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, import_line: str, after_line: str) -> str:
    if import_line in source:
        return source
    if after_line not in source:
        raise SystemExit(f"Cannot add import {import_line}: anchor missing")
    return source.replace(after_line, after_line + "\n" + import_line, 1)


vm = VM_PATH.read_text()
vm = add_import(vm, "import com.maxrave.domain.data.model.analytics.ListeningYear",
                "import com.maxrave.domain.data.model.analytics.AnalyticsPeriodStats")
vm = replace_once(vm, "    private var topAlbumsJob: Job? = null",
                  "    private var topAlbumsJob: Job? = null\n    private var listeningYearJob: Job? = null",
                  "AnalyticsViewModel listening-year job")
vm = replace_once(vm, "        getPeriodStats(state.dayRange, state.periodOffset)",
                  "        getPeriodStats(state.dayRange, state.periodOffset)\n        getListeningYear(end.date.year)",
                  "AnalyticsViewModel listening-year load")
vm = replace_once(vm, "    private fun getPeriodStats(",
"""    private fun getListeningYear(year: Int) {
        if (_analyticsUIState.value.listeningYear.data?.year == year) return
        listeningYearJob?.cancel()
        listeningYearJob = viewModelScope.launch {
            runCatching { analyticsRepository.getListeningYear(year) }
                .onSuccess { loaded ->
                    _analyticsUIState.update { it.copy(listeningYear = LocalResource.Success(loaded)) }
                }
        }
    }

    private fun getPeriodStats(""", "AnalyticsViewModel listening-year loader")
vm = replace_once(vm, "        getTopAlbums(startTime, endTime)\n    }",
                  "        getTopAlbums(startTime, endTime)\n        getListeningYear(end.year)\n    }",
                  "AnalyticsViewModel fixed-range calendar")
state_match = re.search(r"(?m)^(\s*)val scrobblesLineChart: LocalResource<[^\n]+", vm)
if not state_match:
    raise SystemExit("AnalyticsUiState scrobblesLineChart field not found")
state_line = state_match.group(0)
if "val listeningYear:" not in vm:
    vm = replace_once(vm, state_line,
                      state_line + "\n" + state_match.group(1) +
                      "val listeningYear: LocalResource<ListeningYear> = LocalResource.Loading(),",
                      "AnalyticsUiState listening-year field")
VM_PATH.write_text(vm)

screen = SCREEN_PATH.read_text()
screen = add_import(screen, "import androidx.compose.foundation.layout.IntrinsicSize",
                    "import androidx.compose.foundation.layout.Column")
screen = add_import(screen, "import androidx.compose.foundation.layout.fillMaxHeight",
                    "import androidx.compose.foundation.layout.fillMaxSize")
screen = add_import(screen, "import com.maxrave.domain.extension.now",
                    "import com.maxrave.domain.data.entities.SongEntity")
screen = add_import(screen, "import kotlinx.datetime.LocalDate", "import com.maxrave.domain.data.entities.SongEntity")
screen = add_import(screen, "import kotlinx.datetime.DateTimeUnit", "import kotlinx.datetime.LocalDate")
screen = add_import(screen, "import kotlinx.datetime.minus", "import kotlinx.datetime.DateTimeUnit")
screen = add_import(screen, "import kotlinx.datetime.plus", "import kotlinx.datetime.minus")
for key in ("analytics_listening_calendar", "analytics_calendar_summary",
            "analytics_calendar_hint", "analytics_calendar_streak_summary",
            "analytics_milestones", "lower_plays"):
    line = f"import simpmusic.composeapp.generated.resources.{key}"
    if line not in screen:
        anchor = "import simpmusic.composeapp.generated.resources.analytics_fingerprint"
        screen = replace_once(screen, anchor, anchor + "\n" + line, f"AnalyticsScreen import {key}")

state_anchor = "    val uiState by analyticsViewModel.analyticsUIState.collectAsStateWithLifecycle()"
screen = replace_once(screen, state_anchor,
                      state_anchor + "\n    val hasListeningYear = uiState.listeningYear.data != null",
                      "AnalyticsScreen listening-year visibility")
portrait_anchor = "                item { QuickFactsSection(uiState, CONTENT_INSET, 2) }"
screen = replace_once(screen, portrait_anchor, portrait_anchor + """
                item { ListeningCalendarSection(uiState, CONTENT_INSET) }
                if (hasListeningYear) {
                    item { MilestonesSection(uiState, CONTENT_INSET) }
                }""", "AnalyticsScreen portrait calendar placement")
landscape_anchor = "                            MusicRatioSection(uiState, CONTENT_INSET)"
screen = replace_once(screen, landscape_anchor, landscape_anchor + """
                            ListeningCalendarSection(uiState, CONTENT_INSET)
                            if (hasListeningYear) {
                                MilestonesSection(uiState, CONTENT_INSET)
                            }""", "AnalyticsScreen landscape calendar placement")

sections = r'''
private fun currentListeningStreak(
    playsByDay: Map<LocalDate, Int>,
    today: LocalDate,
): Int {
    var day = if (today in playsByDay) today else today.minus(1, DateTimeUnit.DAY)
    var streak = 0
    while (day in playsByDay) {
        streak++
        day = day.minus(1, DateTimeUnit.DAY)
    }
    return streak
}

private fun longestListeningStreak(playsByDay: Map<LocalDate, Int>): Int {
    var longest = 0
    var streak = 0
    var previous: LocalDate? = null
    playsByDay.keys.sorted().forEach { day ->
        streak = if (previous?.plus(1, DateTimeUnit.DAY) == day) streak + 1 else 1
        longest = maxOf(longest, streak)
        previous = day
    }
    return longest
}

@Composable
private fun ListeningCalendarSection(
    uiState: AnalyticsUiState,
    gutter: Dp,
) {
    val year = uiState.listeningYear.data
    if (year == null) {
        Column {
            Text(
                text = stringResource(Res.string.analytics_listening_calendar),
                style = typo().labelMedium,
                color = MaterialTheme.colorScheme.onSurface,
                modifier = Modifier.fillMaxWidth().padding(horizontal = gutter),
            )
            Text(
                text = "Loading listening activity…",
                style = typo().bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.fillMaxWidth().padding(horizontal = gutter, vertical = 8.dp),
            )
        }
        return
    }
    val today = remember { now().date }
    val currentStreak = currentListeningStreak(year.playsByDay, today)
    val longestStreak = longestListeningStreak(year.playsByDay)
    var selected by remember(year.year) { mutableStateOf<LocalDate?>(null) }
    val plays = stringResource(Res.string.lower_plays)
    Column {
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = gutter),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = stringResource(Res.string.analytics_listening_calendar),
                style = typo().labelMedium,
                color = MaterialTheme.colorScheme.onSurface,
                modifier = Modifier.weight(1f),
            )
            Text(
                text = stringResource(Res.string.analytics_calendar_summary, "${year.plays}", "${year.activeDays}"),
                style = typo().bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        Text(
            text = stringResource(Res.string.analytics_calendar_streak_summary, "$currentStreak", "$longestStreak"),
            style = typo().bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.fillMaxWidth().padding(horizontal = gutter),
        )
        Spacer(Modifier.height(12.dp))
        ListeningCalendarGrid(
            year = year,
            today = today,
            selected = selected,
            onSelect = { selected = it },
            modifier = Modifier.fillMaxWidth().padding(horizontal = gutter),
        )
        Spacer(Modifier.height(10.dp))
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = gutter),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = selected?.let { day ->
                    "${year.playsByDay[day] ?: 0} $plays · ${formatChartDay(day)}"
                } ?: stringResource(Res.string.analytics_calendar_hint),
                style = typo().bodySmall,
                color = if (selected != null) Color.White else Color.Unspecified,
                maxLines = 1,
                modifier = Modifier.weight(1f),
            )
            ListeningCalendarLegend()
        }
    }
}

@Composable
private fun MilestonesSection(
    uiState: AnalyticsUiState,
    gutter: Dp,
) {
    val year = uiState.listeningYear.data ?: return
    Column {
        Text(
            text = stringResource(Res.string.analytics_milestones, "${year.year}"),
            style = typo().labelMedium,
            color = MaterialTheme.colorScheme.onSurface,
            modifier = Modifier.fillMaxWidth().padding(horizontal = gutter),
        )
        Spacer(Modifier.height(12.dp))
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = gutter).height(IntrinsicSize.Min),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            year.milestones.forEach { milestone ->
                MilestoneCard(milestone, Modifier.weight(1f).fillMaxHeight())
            }
        }
    }
}

'''
screen = replace_once(screen, "@Composable\nprivate fun SectionHeader(",
                      sections + "@Composable\nprivate fun SectionHeader(",
                      "AnalyticsScreen calendar composables")
SCREEN_PATH.write_text(screen)

strings = STRINGS_PATH.read_text()
resources = {
    "analytics_listening_calendar": "Listening calendar",
    "analytics_calendar_summary": "%1$s plays · %2$s days",
    "analytics_calendar_hint": "Tap a day to see its plays",
    "analytics_calendar_streak_summary": "Current streak: %1$s days · longest: %2$s days",
    "analytics_calendar_less": "Less",
    "analytics_calendar_more": "More",
    "analytics_calendar_mon": "Mon",
    "analytics_calendar_wed": "Wed",
    "analytics_calendar_fri": "Fri",
    "analytics_milestones": "Milestones in %1$s",
    "analytics_milestone_minutes": "minutes listened",
    "analytics_milestone_songs": "songs played",
    "analytics_milestone_artists": "artists played",
    "analytics_milestone_next": "Next %1$s",
}
missing = []
for name, value in resources.items():
    if f'name="{name}"' not in strings:
        missing.append(f'    <string name="{name}">{value}</string>')
if missing:
    strings = replace_once(strings, "</resources>",
                           "\n".join(missing) + "\n</resources>",
                           "default strings insertion")
STRINGS_PATH.write_text(strings)

if not CALENDAR_SOURCE.is_file():
    raise SystemExit("Official V2.8 ListeningCalendar.kt overlay is missing.")
CALENDAR_TARGET.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(CALENDAR_SOURCE, CALENDAR_TARGET)
print("V21 listening calendar UI, ViewModel state, resources and official calendar component integrated.")
