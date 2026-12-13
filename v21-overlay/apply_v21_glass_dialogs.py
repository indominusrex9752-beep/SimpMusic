#!/usr/bin/env python3
"""Route Home and Settings alert dialogs through the shared Liquid Glass surface."""
from pathlib import Path
import re

helper_path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/LiquidGlassAlertDialog.kt")
helper_path.parent.mkdir(parents=True, exist_ok=True)
helper_path.write_text("package com.maxrave.simpmusic.ui.component\n\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.width\nimport androidx.compose.foundation.layout.widthIn\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.material3.BasicAlertDialog\nimport androidx.compose.material3.ExperimentalMaterial3Api\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Surface\nimport androidx.compose.runtime.Composable\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.Shape\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.window.DialogProperties\nimport com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\nimport com.maxrave.simpmusic.ui.theme.LocalLiquidGlassEnabled\n\n@Composable\nfun LiquidGlassDialogSurface(\n    modifier: Modifier = Modifier,\n    shape: Shape = RoundedCornerShape(28.dp),\n    containerColor: Color = Color.Unspecified,\n    content: @Composable () -> Unit,\n) {\n    val backdrop = LocalAppBackdrop.current\n    if (LocalLiquidGlassEnabled.current && backdrop != null) {\n        LiquidGlassContainer(backdrop, modifier, shape, interactive = false) { content() }\n    } else {\n        Surface(\n            modifier = modifier,\n            shape = shape,\n            color = if (containerColor == Color.Unspecified) MaterialTheme.colorScheme.surfaceContainerHigh else containerColor,\n            tonalElevation = 6.dp,\n        ) { content() }\n    }\n}\n\n@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun LiquidGlassAlertDialog(\n    onDismissRequest: () -> Unit,\n    modifier: Modifier = Modifier,\n    properties: DialogProperties = DialogProperties(),\n    containerColor: Color = Color.Unspecified,\n    icon: (@Composable () -> Unit)? = null,\n    title: (@Composable () -> Unit)? = null,\n    text: (@Composable () -> Unit)? = null,\n    confirmButton: @Composable () -> Unit = {},\n    dismissButton: @Composable () -> Unit = {},\n    content: (@Composable () -> Unit)? = null,\n) {\n    val backdrop = LocalAppBackdrop.current\n    BasicAlertDialog(\n        onDismissRequest = onDismissRequest,\n        modifier = modifier,\n        properties = properties,\n    ) {\n        val body: @Composable () -> Unit = {\n            if (content != null) {\n                content()\n            } else Column(Modifier.fillMaxWidth().padding(24.dp)) {\n                icon?.let { Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { it() } }\n                title?.let { Box(Modifier.fillMaxWidth().padding(top = if (icon == null) 0.dp else 16.dp)) { it() } }\n                text?.let { Box(Modifier.fillMaxWidth().padding(top = if (title == null) 0.dp else 16.dp)) { it() } }\n                Row(\n                    modifier = Modifier.fillMaxWidth().padding(top = 24.dp),\n                    horizontalArrangement = Arrangement.End,\n                    verticalAlignment = Alignment.CenterVertically,\n                ) {\n                    dismissButton()\n                    Spacer(Modifier.width(8.dp))\n                    confirmButton()\n                }\n            }\n        }\n        if (content != null) {\n            // The custom content call sites provide their own LiquidGlassDialogSurface.\n            body()\n        } else {\n            val dialogModifier = Modifier.widthIn(max = 560.dp)\n            if (LocalLiquidGlassEnabled.current && backdrop != null) {\n                LiquidGlassContainer(backdrop, dialogModifier, RoundedCornerShape(28.dp), interactive = false) { body() }\n            } else {\n                Surface(\n                    modifier = dialogModifier,\n                    shape = RoundedCornerShape(28.dp),\n                    color = if (containerColor == Color.Unspecified) MaterialTheme.colorScheme.surfaceContainerHigh else containerColor,\n                    tonalElevation = 6.dp,\n                ) { body() }\n            }\n        }\n    }\n}\n")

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
        queue_glass = """            LiquidGlassDialogSurface(
                modifier = Modifier.fillMaxSize(),
                shape = RectangleShape,
                containerColor = rememberSurfaceDarkColors().container,
            ) {
"""
        occurrences = source.count(queue_card)
        if occurrences < 2:
            raise SystemExit(f"{path}: expected full-height Info and Queue Cards, found {occurrences}")
        source = source.replace(queue_card, queue_glass)
    source = source.replace("import androidx.compose.material3.AlertDialog\n", "")
    if import_anchor is not None and "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\n" not in source:
        if import_anchor not in source:
            raise SystemExit(f"{path}: component import anchor not found")
        source = source.replace(import_anchor, import_anchor + "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\n", 1)
    source, count = re.subn(r"(?<![A-Za-z0-9_])AlertDialog\(", "LiquidGlassAlertDialog(", source)
    if path.name == "SettingScreen.kt":
        old_surface = """            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = MaterialTheme.shapes.large,
                color = MaterialTheme.colorScheme.surfaceContainerHigh,
                tonalElevation = AlertDialogDefaults.TonalElevation,
                shadowElevation = 1.dp,
            ) {
"""
        new_surface = """            LiquidGlassDialogSurface(
                modifier = Modifier.fillMaxWidth(),
                shape = MaterialTheme.shapes.large,
                containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
            ) {
"""
        if source.count(old_surface) != 1:
            raise SystemExit("Settings account-selection dialog surface was not unique")
        source = source.replace(old_surface, new_surface, 1)
        source = source.replace(
            "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\n",
            "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\n"
            "import com.maxrave.simpmusic.ui.component.LiquidGlassDialogSurface\n",
            1,
        )
    if path.name == "ModalBottomSheet.kt":
        old_surface = """                    Surface(
                        modifier = Modifier.fillMaxWidth(),
                        shape = MaterialTheme.shapes.large,
                        color = rememberSurfaceDarkColors().container,
                        tonalElevation = AlertDialogDefaults.TonalElevation,
                        shadowElevation = 1.dp,
                    ) {
"""
        new_surface = """                    LiquidGlassDialogSurface(
                        modifier = Modifier.fillMaxWidth(),
                        shape = MaterialTheme.shapes.large,
                        containerColor = rememberSurfaceDarkColors().container,
                    ) {
"""
        if source.count(old_surface) != 1:
            raise SystemExit("Download-progress dialog surface was not unique")
        source = source.replace(old_surface, new_surface, 1)
    if count < 1:
        raise SystemExit(f"{path}: no AlertDialog calls found to upgrade")
    path.write_text(source)
    print(f"{path}: upgraded {count} alert dialogs")
