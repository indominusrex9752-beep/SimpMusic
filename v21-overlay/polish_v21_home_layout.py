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
    "                    LazyColumn(\n                        state = scrollState,\n                        verticalArrangement = Arrangement.spacedBy(8.dp),",
    "                    LazyColumn(\n                        state = scrollState,\n                        verticalArrangement = Arrangement.spacedBy(4.dp),",
    "Home section spacing",
)

if source.count("index == 0 && homeYouTubePlaylists.isEmpty()") != 1:
    raise SystemExit("Home playlist-shelf header clearance was not gated exactly once.")
if "verticalArrangement = Arrangement.spacedBy(4.dp)" not in source:
    raise SystemExit("Home compact section spacing was not applied.")

path.write_text(source)
print("Home AMOLED backdrop, duplicate header gap and shelf spacing updated.")
