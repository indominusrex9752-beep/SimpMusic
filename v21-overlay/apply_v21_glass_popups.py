#!/usr/bin/env python3
"""Give the Insights date-range popup the same adaptive glass treatment as its trigger."""
from pathlib import Path

path = Path("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/analytics/AnalyticsScreen.kt")
source = path.read_text()
old = "        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {\n"
new = """        DropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false },
            modifier = Modifier.liquidGlass(backdrop, RoundedCornerShape(16.dp), interactive = false),
            shape = RoundedCornerShape(16.dp),
            containerColor = Color.Transparent,
        ) {
"""
if source.count(old) == 0:
    if "modifier = Modifier.liquidGlass(backdrop, RoundedCornerShape(16.dp), interactive = false)" in source:
        print("Insights date-range popup already uses Liquid Glass.")
    else:
        raise SystemExit("Insights date-range DropdownMenu anchor was not found exactly once.")
elif source.count(old) != 1:
    raise SystemExit(f"Insights date-range DropdownMenu anchor count: {source.count(old)}")
else:
    source = source.replace(old, new, 1)
    path.write_text(source)
    print("Insights date-range popup now shares its trigger's Liquid Glass backdrop.")
