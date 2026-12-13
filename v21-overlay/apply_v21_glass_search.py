#!/usr/bin/env python3
"""Give the SearchBar its own adaptive Liquid Glass surface."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/other/SearchScreen.kt")
source = path.read_text()


def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    source = source.replace(old, new, 1)


replace_once(
    "import com.maxrave.simpmusic.ui.component.SongFullWidthItems\n",
    "import com.maxrave.simpmusic.ui.component.SongFullWidthItems\n"
    "import com.maxrave.simpmusic.ui.component.liquidGlass\n",
    "SearchScreen liquid glass import",
)
replace_once(
    "                    .onFocusChanged {\n"
    "                        isFocused = it.isFocused\n"
    "                    }.padding(horizontal = 16.dp),\n"
    "            shape = RoundedCornerShape(8.dp),\n",
    "                    .onFocusChanged {\n"
    "                        isFocused = it.isFocused\n"
    "                    }.padding(horizontal = 16.dp)\n"
    "                    .then(if (LocalLiquidGlassEnabled.current) Modifier.liquidGlass(chipBackdrop, RoundedCornerShape(8.dp), interactive = false) else Modifier),\n"
    "            shape = RoundedCornerShape(8.dp),\n"
    "            colors = SearchBarDefaults.colors(containerColor = Color.Transparent),\n",
    "SearchBar glass surface",
)
old_recognition = """                        } else if (getPlatform() == Platform.Android) {
                            // An empty field offers song recognition instead (Android only).
"""
new_recognition = """                        } else if (getPlatform() == Platform.Android || getPlatform() == Platform.iOS) {
                            // An empty field offers song recognition instead (Android and iOS).
"""
if source.count(old_recognition) != 1:
    raise SystemExit("Official song recognition platform condition was not unique")
source = source.replace(old_recognition, new_recognition, 1)

path.write_text(source)
print("SearchBar now uses the app backdrop when Liquid Glass is enabled.")
