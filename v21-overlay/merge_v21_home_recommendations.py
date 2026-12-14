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

checks = {
    FILES[0]: ("setYouTubePlaylistPinned",),
    FILES[1]: ("restoreNotInterestedItem",),
    FILES[2]: ("onNotInterested",),
    FILES[3]: ("onNotInterested",),
    FILES[4]: ("addNotInterestedItem", "PINNED_YOUTUBE_PLAYLISTS_KEY"),
}
for relative, markers in checks.items():
    content = Path(relative).read_text()
    for marker in markers:
        if marker not in content:
            raise SystemExit(f"V21 merge verification missing {marker!r} in {relative}")
print("V21 Home playlist pinning and Not Interested changes merged and verified.")
