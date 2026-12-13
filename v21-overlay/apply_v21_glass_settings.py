#!/usr/bin/env python3
"""Add adaptive backdrop glass to every grouped Settings card."""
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
    "Settings glass locals",
)
replace_once(
    "import com.maxrave.simpmusic.ui.theme.typo\n",
    "import com.maxrave.simpmusic.ui.theme.typo\n"
    "import com.maxrave.simpmusic.ui.component.liquidGlass\n",
    "Settings glass modifier import",
)
replace_once(
    "    val query = LocalSettingSearch.current\n",
    "    val query = LocalSettingSearch.current\n"
    "    val settingsBackdrop = LocalAppBackdrop.current\n",
    "Settings backdrop state",
)
replace_once(
    """                                Modifier
                                    .fillMaxWidth()
                                    .clip(SettingGroupShape)
                                    .background(settingGroupBackground())
""",
    """                                Modifier
                                    .fillMaxWidth()
                                    .then(
                                        if (LocalLiquidGlassEnabled.current && settingsBackdrop != null) {
                                            Modifier.liquidGlass(settingsBackdrop, SettingGroupShape, interactive = false)
                                        } else {
                                            Modifier
                                        },
                                    )
                                    .clip(SettingGroupShape)
                                    .background(settingGroupBackground())
""",
    "Settings group glass surface",
)
path.write_text(source)
print("All Settings groups now use adaptive Liquid Glass when enabled, with the existing surface fallback preserved.")
