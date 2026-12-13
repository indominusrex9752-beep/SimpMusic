#!/usr/bin/env python3
"""Apply adaptive Liquid Glass to grouped Settings cards without painting over the glass."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/SettingItem.kt")
source = path.read_text()


def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    source = source.replace(old, new, 1)


replace_once(
    "import com.maxrave.simpmusic.ui.theme.LocalIsDarkTheme\n",
    "import com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\n"
    "import com.maxrave.simpmusic.ui.theme.LocalIsDarkTheme\n"
    "import com.maxrave.simpmusic.ui.theme.LocalLiquidGlassEnabled\n",
    "Settings glass composition locals",
)

replace_once(
    "    val cardColor = settingGroupColor()\n",
    "    val cardColor = settingGroupColor()\n"
    "    val settingsBackdrop = LocalAppBackdrop.current\n"
    "    val useGlass = LocalLiquidGlassEnabled.current && settingsBackdrop != null\n",
    "Settings group glass state",
)

replace_once(
    """                Modifier
                    .fillMaxWidth()
                    .clip(SettingGroupShape)
                    .background(cardColor.copy(alpha = 0.5f))
                    .drawWithContent {
""",
    """                Modifier
                    .fillMaxWidth()
                    .then(
                        if (useGlass) {
                            Modifier.liquidGlass(settingsBackdrop!!, SettingGroupShape, interactive = false)
                        } else {
                            Modifier.background(cardColor.copy(alpha = 0.5f))
                        },
                    )
                    .clip(SettingGroupShape)
                    .drawWithContent {
""",
    "Settings group adaptive glass surface",
)

path.write_text(source)
print("Settings groups now use adaptive Liquid Glass without an opaque overlay.")
