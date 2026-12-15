#!/usr/bin/env python3
"""Polish Home's AMOLED backdrop and remove the duplicate header clearance gap."""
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
# Keep a small, consistent rhythm between shelves without the old oversized gap.
replace_once(
    "    Box {\n        PullToRefreshBox(",
    "    Box(modifier = Modifier.background(pageBackground)) {\n        PullToRefreshBox(",
    "Home AMOLED base background",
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

# Keep app-wide destination changes polished but restrained. The previous full-width
# slide made navigation feel heavy, especially on narrower phones. A short, subtle
# directional movement with a quick fade is cheaper and preserves the existing graph.
graph_path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/navigation/graph/AppNavigationGraph.kt")
graph = graph_path.read_text()
if "import androidx.compose.animation.core.tween\n" not in graph:
    anchor = "import androidx.compose.animation.fadeOut\n"
    if graph.count(anchor) != 1:
        raise SystemExit("Navigation tween import anchor was not unique.")
    graph = graph.replace(anchor, anchor + "import androidx.compose.animation.core.tween\n", 1)

old_transitions = """        enterTransition = {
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
new_transitions = """        enterTransition = {
            fadeIn(animationSpec = tween(180)) +
                slideInHorizontally(animationSpec = tween(220)) { width -> width / 16 }
        },
        exitTransition = {
            fadeOut(animationSpec = tween(160)) +
                slideOutHorizontally(animationSpec = tween(180)) { width -> -width / 24 }
        },
        popEnterTransition = {
            fadeIn(animationSpec = tween(180)) +
                slideInHorizontally(animationSpec = tween(220)) { width -> -width / 16 }
        },
        popExitTransition = {
            fadeOut(animationSpec = tween(160)) +
                slideOutHorizontally(animationSpec = tween(180)) { width -> width / 24 }
        },
"""
if graph.count(old_transitions) != 1:
    raise SystemExit(f"App-wide navigation transitions: expected one anchor, found {graph.count(old_transitions)}.")
graph = graph.replace(old_transitions, new_transitions, 1)
if "slideInHorizontally(animationSpec = tween(220)) { width -> width / 16 }" not in graph:
    raise SystemExit("App-wide navigation transition verification failed.")
graph_path.write_text(graph)

print("Home layout/backdrop and restrained app-wide navigation transitions updated.")
