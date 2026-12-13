#!/usr/bin/env python3
"""Apply Settings-card glass with a per-card sibling backdrop source."""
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
    "import com.maxrave.simpmusic.expect.ui.layerBackdrop\n"
    "import com.maxrave.simpmusic.expect.ui.rememberBackdrop\n"
    "import com.maxrave.simpmusic.ui.theme.LocalIsDarkTheme\n"
    "import com.maxrave.simpmusic.ui.theme.LocalLiquidGlassEnabled\n",
    "Settings glass imports",
)

replace_once(
    "    val cardColor = settingGroupColor()\n",
    "    val cardColor = settingGroupColor()\n"
    "    val useGlass = LocalLiquidGlassEnabled.current\n"
    "    val settingsBackdrop = rememberBackdrop(cardColor.copy(alpha = 0.5f))\n",
    "Settings group glass state",
)

replace_once(
    """        Column(
            modifier =
                Modifier
                    .fillMaxWidth()
                    .clip(SettingGroupShape)
                    .background(cardColor.copy(alpha = 0.5f))
                    .drawWithContent {
                        // The first row's hairline would sit on the card's own edge, so that strip is
                        // left undrawn. Clipped rather than painted over: the card is translucent.
                        clipRect(top = SettingDividerThickness.toPx()) { this@drawWithContent.drawContent() }
                    },
            content = content,
        )
""",
    """        Box(Modifier.fillMaxWidth()) {
            if (useGlass) {
                // A sibling source avoids recording the glass card into its own backdrop layer.
                Box(Modifier.matchParentSize().layerBackdrop(settingsBackdrop))
            }
            Column(
                modifier =
                    Modifier
                        .fillMaxWidth()
                        .then(
                            if (useGlass) {
                                Modifier.liquidGlass(settingsBackdrop, SettingGroupShape, interactive = false)
                            } else {
                                Modifier.clip(SettingGroupShape).background(cardColor.copy(alpha = 0.5f))
                            },
                        )
                        .drawWithContent {
                            // The first row's hairline would sit on the card's own edge, so that strip is
                            // left undrawn. Clipped rather than painted over: the card is translucent.
                            clipRect(top = SettingDividerThickness.toPx()) { this@drawWithContent.drawContent() }
                        },
                content = content,
            )
        }
""",
    "Settings group sibling glass surface",
)

path.write_text(source)
print("Settings cards use a dedicated sibling backdrop, avoiding recursive glass rendering.")
