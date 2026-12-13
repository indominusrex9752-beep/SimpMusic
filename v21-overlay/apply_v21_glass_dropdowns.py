#!/usr/bin/env python3
"""Apply adaptive Liquid Glass to the shared exposed dropdown control."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/DropdownButton.kt")
source = path.read_text()

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    "import com.maxrave.simpmusic.ui.theme.typo\n",
    "import com.maxrave.simpmusic.expect.ui.LocalAppBackdrop\n"
    "import com.maxrave.simpmusic.ui.theme.LocalLiquidGlassEnabled\n"
    "import com.maxrave.simpmusic.ui.theme.typo\n",
    "DropdownButton backdrop imports",
)
replace_once(
    "    var selected by rememberSaveable {\n"
    "        mutableStateOf(defaultSelected)\n"
    "    }\n",
    "    var selected by rememberSaveable {\n"
    "        mutableStateOf(defaultSelected)\n"
    "    }\n"
    "    val dropdownBackdrop = LocalAppBackdrop.current\n"
    "    val useGlass = LocalLiquidGlassEnabled.current && dropdownBackdrop != null\n",
    "DropdownButton glass state",
)
replace_once(
    "            ExposedDropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {\n",
    """            ExposedDropdownMenu(
                expanded = expanded,
                onDismissRequest = { expanded = false },
                modifier =
                    if (useGlass) {
                        Modifier.liquidGlass(dropdownBackdrop!!, RoundedCornerShape(16.dp), interactive = false)
                    } else {
                        Modifier
                    },
                containerColor = if (useGlass) Transparent else MaterialTheme.colorScheme.surfaceContainer,
            ) {
""",
    "DropdownButton glass popup",
)
path.write_text(source)
print("The shared ExposedDropdownMenu now uses the app backdrop when Liquid Glass is enabled.")
