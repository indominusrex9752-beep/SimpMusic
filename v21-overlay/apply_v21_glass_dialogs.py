#!/usr/bin/env python3
"""Keep dialogs and update-warning alerts in standard Material styling."""
from pathlib import Path

helper_path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/LiquidGlassAlertDialog.kt")
helper_path.parent.mkdir(parents=True, exist_ok=True)
helper_path.write_text("""package com.maxrave.simpmusic.ui.component

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.BasicAlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties

@Composable
fun LiquidGlassDialogSurface(
    modifier: Modifier = Modifier,
    shape: Shape = RoundedCornerShape(28.dp),
    containerColor: Color = Color.Unspecified,
    content: @Composable () -> Unit,
) {
    Surface(
        modifier = modifier,
        shape = shape,
        color = if (containerColor == Color.Unspecified) MaterialTheme.colorScheme.surfaceContainerHigh else containerColor,
        tonalElevation = 6.dp,
    ) { content() }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LiquidGlassAlertDialog(
    onDismissRequest: () -> Unit,
    modifier: Modifier = Modifier,
    properties: DialogProperties = DialogProperties(),
    containerColor: Color = Color.Unspecified,
    icon: (@Composable () -> Unit)? = null,
    title: (@Composable () -> Unit)? = null,
    text: (@Composable () -> Unit)? = null,
    confirmButton: @Composable () -> Unit = {},
    dismissButton: @Composable () -> Unit = {},
    content: (@Composable () -> Unit)? = null,
) {
    BasicAlertDialog(
        onDismissRequest = onDismissRequest,
        modifier = modifier,
        properties = properties,
    ) {
        Surface(
            modifier = Modifier.widthIn(max = 560.dp),
            shape = RoundedCornerShape(28.dp),
            color = if (containerColor == Color.Unspecified) MaterialTheme.colorScheme.surfaceContainerHigh else containerColor,
            tonalElevation = 6.dp,
        ) {
            if (content != null) {
                content()
            } else Column(Modifier.fillMaxWidth().padding(24.dp)) {
                icon?.let { Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { it() } }
                title?.let { Box(Modifier.fillMaxWidth().padding(top = if (icon == null) 0.dp else 16.dp)) { it() } }
                text?.let { Box(Modifier.fillMaxWidth().padding(top = if (title == null) 0.dp else 16.dp)) { it() } }
                Row(
                    modifier = Modifier.fillMaxWidth().padding(top = 24.dp),
                    horizontalArrangement = Arrangement.End,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    dismissButton()
                    Spacer(Modifier.width(8.dp))
                    confirmButton()
                }
            }
        }
    }
}
""")

targets = [
    (Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/HomeScreen.kt"), "import com.maxrave.simpmusic.ui.component.HomeItemContentPlaylist\\n"),
    (Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt"), "import com.maxrave.simpmusic.ui.component.LiquidGlassLook\\n"),
    (Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/ModalBottomSheet.kt"), None),
]
import re
for path, import_anchor in targets:
    source = path.read_text()
    if path.name == "ModalBottomSheet.kt":
        old = """            Card(
                modifier =
                    Modifier
                        .fillMaxWidth()
                        .fillMaxHeight(),
                shape = RectangleShape,
                colors = CardDefaults.cardColors().copy(containerColor = rememberSurfaceDarkColors().container),
            ) {
"""
        new = """            Card(
                modifier = Modifier.fillMaxWidth().fillMaxHeight(),
                shape = RectangleShape,
                colors = CardDefaults.cardColors().copy(containerColor = rememberSurfaceDarkColors().container),
            ) {
"""
        source = source.replace(old, new)
    source = source.replace("import androidx.compose.material3.AlertDialog\\n", "")
    if import_anchor is not None and "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\\n" not in source:
        source = source.replace(import_anchor, import_anchor + "import com.maxrave.simpmusic.ui.component.LiquidGlassAlertDialog\\n", 1)
    source = re.sub(r"(?<![A-Za-z0-9_])AlertDialog\\(", "LiquidGlassAlertDialog(", source)
    if path.name == "SettingScreen.kt":
        source = source.replace("import com.maxrave.simpmusic.ui.component.LiquidGlassDialogSurface\\n", "")
        source = source.replace("LiquidGlassDialogSurface(", "Surface(")
    if path.name == "ModalBottomSheet.kt":
        source = source.replace("LiquidGlassDialogSurface(", "Surface(")
    path.write_text(source)
print("Dialogs use standard Material surfaces; no dialog or update alert receives Liquid Glass.")
