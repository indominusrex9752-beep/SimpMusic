#!/usr/bin/env python3
"""Route Home and Settings alert dialogs through the shared Liquid Glass surface."""
from pathlib import Path
import re

helper_path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/LiquidGlassAlertDialog.kt")
helper_path.parent.mkdir(parents=True, exist_ok=True)
helper_path.write_text("package com.maxrave.simpmusic.ui.component\n\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.width\nimport androidx.compose.foundation.layout.widthIn\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.material3.BasicAlertDialog\nimport androidx.compose.material3.ExperimentalMaterial3Api\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Surface\nimport androidx.compose.runtime.Composable\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.window.DialogProperties\nimport com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\nimport com.maxrave.simpmusic.ui.theme.LocalLiquidGlassEnabled\n\n/**\n * Alert dialog surface that uses the app's recorded backdrop when Liquid Glass is enabled.\n * Falls back to the regular themed surface when the backdrop is unavailable.\n */\n@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun LiquidGlassAlertDialog(\n    onDismissRequest: () -> Unit,\n    modifier: Modifier = Modifier,\n    properties: DialogProperties = DialogProperties(),\n    icon: (@Composable () -> Unit)? = null,\n    title: (@Composable () -> Unit)? = null,\n    text: (@Composable () -> Unit)? = null,\n    confirmButton: @Composable () -> Unit,\n    dismissButton: @Composable () -> Unit = {},\n) {\n    val backdrop = LocalAppBackdrop.current\n    BasicAlertDialog(\n        onDismissRequest = onDismissRequest,\n        modifier = modifier,\n        properties = properties,\n    ) {\n        val body: @Composable () -> Unit = {\n            Column(\n                modifier = Modifier.fillMaxWidth().padding(24.dp),\n                verticalArrangement = Arrangement.spacedBy(0.dp),\n            ) {\n                icon?.let {\n                    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { it() }\n                }\n                title?.let {\n                    Box(Modifier.fillMaxWidth().padding(top = if (icon == null) 0.dp else 16.dp)) { it() }\n                }\n                text?.let {\n                    Box(Modifier.fillMaxWidth().padding(top = if (title == null) 0.dp else 16.dp)) { it() }\n                }\n                Row(\n                    modifier = Modifier.fillMaxWidth().padding(top = 24.dp),\n                    horizontalArrangement = Arrangement.End,\n                    verticalAlignment = Alignment.CenterVertically,\n                ) {\n                    dismissButton()\n                    Spacer(Modifier.width(8.dp))\n                    confirmButton()\n                }\n            }\n        }\n        val dialogModifier = Modifier.widthIn(min = 280.dp, max = 560.dp)\n        if (LocalLiquidGlassEnabled.current && backdrop != null) {\n            LiquidGlassContainer(\n                backdrop = backdrop,\n                modifier = dialogModifier,\n                shape = RoundedCornerShape(28.dp),\n                interactive = false,\n            ) {\n                body()\n            }\n        } else {\n            Surface(\n                modifier = dialogModifier,\n                shape = RoundedCornerShape(28.dp),\n                color = MaterialTheme.colorScheme.surfaceContainerHigh,\n                tonalElevation = 6.dp,\n            ) {\n                body()\n            }\n        }\n    }\n}\n")

targets = [
    (
        Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt"),
        "import com.maxrave.simpmusic.ui.component.HomeItemContentPlaylist\n",
    ),
    (
        Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt"),
        "import com.maxrave.simpmusic.ui.component.LiquidGlassLook\n",
    ),
    (
        Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/ModalBottomSheet.kt"),
        None,
    ),
]
for path, import_anchor in targets:
    source = path.read_text()
    if path.name == "ModalBottomSheet.kt":
        queue_card = """            Card(
                modifier =
                    Modifier
                        .fillMaxWidth()
                        .fillMaxHeight(),
                shape = RectangleShape,
                colors = CardDefaults.cardColors().copy(containerColor = rememberSurfaceDarkColors().container),
            ) {
"""
        queue_glass = """            SheetSurface(
                sheetState = sheetState,
                modifier = Modifier.fillMaxSize(),
                flatShape = RectangleShape,
            ) {
"""
        occurrences = source.count(queue_card)
        if occurrences != 1:
            raise SystemExit(f"{path}: expected one full-height queue Card, found {occurrences}")
        source = source.replace(queue_card, queue_glass, 1)
    source = source.replace("import androidx.compose.material3.AlertDialog\n", "")
    if import_anchor is not None and "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\n" not in source:
        if import_anchor not in source:
            raise SystemExit(f"{path}: component import anchor not found")
        source = source.replace(import_anchor, import_anchor + "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\n", 1)
    source, count = re.subn(r"(?<!Basic)AlertDialog\(", "LiquidGlassAlertDialog(", source)
    if count < 1:
        raise SystemExit(f"{path}: no AlertDialog calls found to upgrade")
    path.write_text(source)
    print(f"{path}: upgraded {count} alert dialogs")
