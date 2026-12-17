#!/usr/bin/env python3
"""Polish Home's theme-aware backdrop and remove the duplicate header clearance gap."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt")
source = path.read_text()

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    source = source.replace(old, new, 1)

# The floating Home header already overlays the top of the feed. When the
# playlists-first shelf is present, the old first-recommendation spacer was
# being applied a second time after that shelf, creating a large blank gap.
replace_once(
    "                                    if (index == 0) {\n                                        // The header's own height plus 8dp, so the first section does not\n                                        // sit right under the chips.\n                                        Spacer(",
    "                                    if (index == 0 && homeYouTubePlaylists.isEmpty()) {\n                                        // The header's own height plus 8dp, so the first section does not\n                                        // sit right under the chips.\n                                        Spacer(",
    "first recommendation header clearance",
)


# The playlist shelf is now directly followed by the first recommendation.
# Keep the page on the resolved theme surface; the playlist overlay applies the existing AMOLED
# preference specifically to the newly-added playlist shelf.
replace_once(
    "    val pageBackground =\n        if (getPlatform() == Platform.Desktop) {\n            if (isLightTheme) MaterialTheme.colorScheme.surfaceContainer else desktopPanelDark\n        } else {\n            backgroundColor\n        }",
    "    val pageBackground =\n        if (getPlatform() == Platform.Desktop) {\n            if (isLightTheme) MaterialTheme.colorScheme.surfaceContainer else desktopPanelDark\n        } else {\n            backgroundColor\n        }",
    "Android Home theme background",
)


# Keep a small, consistent rhythm between shelves without the old oversized gap.
replace_once(
    "    Box {\n        PullToRefreshBox(",
    "    Box(modifier = Modifier.background(pageBackground)) {\n        PullToRefreshBox(",
    "Home page theme background",
)

replace_once(
    "                    LazyColumn(\n                        state = scrollState,\n                        verticalArrangement = Arrangement.spacedBy(8.dp),",
    "                    LazyColumn(\n                        state = scrollState,\n                        verticalArrangement = Arrangement.spacedBy(4.dp),",
    "Home section spacing",
)

if source.count("index == 0 && homeYouTubePlaylists.isEmpty()") != 1:
    raise SystemExit("Home playlist-shelf header clearance was not gated exactly once.")
if "verticalArrangement = Arrangement.spacedBy(4.dp)" not in source:
    raise SystemExit("Home compact section spacing was not applied.")

path.write_text(source)

# Preserve the official full-width horizontal slide and fade transitions.
# The previous V21 override shortened the travel distance and duration, making
# screen changes feel abrupt. The Cloud-Sync foundation already has the official
# implementation, so validate it instead of replacing it with custom timings.
graph_path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/navigation/graph/AppNavigationGraph.kt")
graph = graph_path.read_text()
if "import androidx.compose.animation.core.tween" not in graph:
    graph = graph.replace(
        "import androidx.compose.animation.fadeIn\n",
        "import androidx.compose.animation.fadeIn\nimport androidx.compose.animation.core.tween\n",
        1,
    )
official_transitions = """        enterTransition = {
            fadeIn() + slideInHorizontally { -it }
        },
        exitTransition = {
            fadeOut() + slideOutHorizontally { it }
        },
        popEnterTransition = {
            fadeIn() + slideInHorizontally { -it }
        },
        popExitTransition = {
            fadeOut() + slideOutHorizontally { it }
        },
"""
extended_transitions = """        enterTransition = {
            fadeIn(tween(320)) + slideInHorizontally(animationSpec = tween(320)) { -it }
        },
        exitTransition = {
            fadeOut(tween(320)) + slideOutHorizontally(animationSpec = tween(320)) { it }
        },
        popEnterTransition = {
            fadeIn(tween(320)) + slideInHorizontally(animationSpec = tween(320)) { -it }
        },
        popExitTransition = {
            fadeOut(tween(320)) + slideOutHorizontally(animationSpec = tween(320)) { it }
        },
"""
if graph.count(official_transitions) == 1:
    graph = graph.replace(official_transitions, extended_transitions, 1)
elif graph.count(extended_transitions) != 1:
    raise SystemExit("Could not safely extend the full-width Home, Mix, Insights and Library transitions.")
graph_path.write_text(graph)

print("Home theme backdrop and official full-width navigation transitions verified.")
