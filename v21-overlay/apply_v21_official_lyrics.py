#!/usr/bin/env python3
"""Port the official 2.8 multiplatform lyric bidi handling without replacing custom lyric UI."""
from pathlib import Path
import shutil

root = Path(".")
component = "composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component"
platforms = {
    "LyricText.common.kt": f"{component}/LyricText.kt",
    "LyricText.android.kt": "composeApp/src/androidMain/kotlin/com/maxrave/simpmusic/ui/component/LyricText.android.kt",
    "LyricText.jvm.kt": "composeApp/src/jvmMain/kotlin/com/maxrave/simpmusic/ui/component/LyricText.jvm.kt",
    "LyricText.ios.kt": "composeApp/src/iosMain/kotlin/com/maxrave/simpmusic/ui/component/LyricText.ios.kt",
}
for source_name, destination in platforms.items():
    source = root / "v21-overlay" / source_name
    target = root / destination
    if not source.is_file():
        raise SystemExit(f"Official lyric source missing: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)

lyrics_path = root / f"{component}/LyricsView.kt"
lyrics = lyrics_path.read_text()
old_import = "import java.text.Bidi\n"
if old_import not in lyrics:
    raise SystemExit("LyricsView Bidi import anchor missing")
lyrics = lyrics.replace(old_import, "", 1)

old_word_bidi = """    val wordBidi =
        remember(word, lineDirection) {
            val fallback =
                if (lineDirection == LayoutDirection.Rtl) Bidi.DIRECTION_DEFAULT_RIGHT_TO_LEFT else Bidi.DIRECTION_DEFAULT_LEFT_TO_RIGHT
            Bidi(word, fallback)
        }
    val wordDirection = if (wordBidi.baseIsLeftToRight()) TextDirection.Ltr else TextDirection.Rtl
"""
new_word_bidi = """    val (wordDirection, wordIsLeftToRight) = rememberWordBidi(word, lineDirection)
"""
if lyrics.count(old_word_bidi) != 1:
    raise SystemExit("LyricsView word-level bidi implementation was not unique")
lyrics = lyrics.replace(old_word_bidi, new_word_bidi, 1)
if lyrics.count("wordBidi.isLeftToRight") != 1:
    raise SystemExit("LyricsView word bidi direction usage was not unique")
lyrics = lyrics.replace("wordBidi.isLeftToRight", "wordIsLeftToRight", 1)
lyrics_path.write_text(lyrics)
print("Official 2.8 Android, Desktop and iOS lyric direction handling integrated.")
