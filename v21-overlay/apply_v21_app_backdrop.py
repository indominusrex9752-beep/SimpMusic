#!/usr/bin/env python3
"""Expose the app's shared backdrop to screen-level glass surfaces."""
from pathlib import Path

root = Path(".")
liquid_path = root / "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/expect/ui/LiquidGlass.kt"
app_path = root / "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/App.kt"

liquid = liquid_path.read_text()
def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)

if "val LocalAppBackdrop" not in liquid:
    liquid = replace_once(
        liquid,
        "import androidx.compose.runtime.Composable\n",
        "import androidx.compose.runtime.Composable\nimport androidx.compose.runtime.compositionLocalOf\n",
        "backdrop composition local import",
    )
    liquid = replace_once(
        liquid,
        "typealias PlatformBackdrop = LayerBackdrop\n",
        "typealias PlatformBackdrop = LayerBackdrop\n\n"
        "/** The shared app backdrop sampled by sibling adaptive Liquid Glass surfaces. */\n"
        "val LocalAppBackdrop = compositionLocalOf<PlatformBackdrop?> { null }\n",
        "backdrop composition local declaration",
    )
liquid_path.write_text(liquid)

app = app_path.read_text()
if "import com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\\n" not in app:
    app = replace_once(
        app,
        "import com.maxrave.simpmusic.expect.ui.layerBackdrop\\n",
        "import com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\\n"
        "import com.maxrave.simpmusic.expect.ui.layerBackdrop\\n",
        "App backdrop local import",
    )
if "LocalAppBackdrop provides backdrop" not in app:
    app = replace_once(
        app,
        "                                        CompositionLocalProvider(\\n"
        "                                            LocalAppDialogOpen provides appDialogOpen,\\n",
        "                                        CompositionLocalProvider(\\n"
        "                                            LocalAppBackdrop provides backdrop,\\n"
        "                                            LocalAppDialogOpen provides appDialogOpen,\\n",
        "App backdrop local provider",
    )
app_path.write_text(app)
print("The shared app backdrop is now available to Home, Settings, Search and dialog glass surfaces.")
