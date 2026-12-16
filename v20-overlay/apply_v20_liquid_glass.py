from pathlib import Path

def edit(path, transform):
    file = Path(path)
    if not file.is_file():
        raise SystemExit(f"Required V20 Liquid Glass integration file is missing: {path}")
    source = file.read_text()
    updated = transform(source)
    if updated != source:
        file.write_text(updated)

def once(source, old, new, label):
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"Cannot safely apply {label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)

def glass_container(source):
    if "object LiquidGlassLook" not in source:
        source = once(source, "import androidx.compose.runtime.getValue\n",
                      "import androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableFloatStateOf\n",
                      "Liquid Glass state import")
        source = once(source, "import androidx.compose.ui.graphics.Color\n",
                      "import androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.drawscope.DrawScope\n",
                      "Liquid Glass DrawScope import")
        anchor = "/**\n * Draws the liquid-glass effect with the same look as the legacy\n"
        block = """/**
 * Global look shared by every liquid-glass surface. The middle value preserves the previous look.
 */
object LiquidGlassLook {
    const val DEFAULT = 0.5f
    var tint by mutableFloatStateOf(DEFAULT)
    internal val clearing get() = ((DEFAULT - tint) / DEFAULT).coerceIn(0f, 1f)
    internal val frosting get() = ((tint - DEFAULT) / (1f - DEFAULT)).coerceIn(0f, 1f)
    val blurFactor: Float get() = lerp(1f, 0.25f, clearing) * lerp(1f, 4f, frosting)
}

/** Draw the adjustable veil shared by ordinary glass surfaces and the active tab pill. */
internal fun DrawScope.drawGlassVeil(
    isDark: Boolean,
    base: Float,
    color: Color = if (isDark) Color.Black else Color.White,
) {
    val clear = base * lerp(1f, 0.3f, LiquidGlassLook.clearing)
    val frost = LiquidGlassLook.frosting
    if (!isDark && color == Color.White) {
        drawRect(color.copy(alpha = lerp(clear, maxOf(base, 0.85f), frost)))
        return
    }
    drawRect(color.copy(alpha = clear * (1f - frost)))
    if (frost > 0f) {
        drawRect(if (isDark) Color(0xFF666666).copy(alpha = 0.3f * frost) else Color.White.copy(alpha = 0.85f * frost))
    }
}

"""
        source = once(source, anchor, block + anchor, "Liquid Glass rendering controls")
    blur = ") * blurScale + 2f.dp.toPx() * press,"
    if "LiquidGlassLook.blurFactor" not in source:
        source = once(source, blur, ") * blurScale * LiquidGlassLook.blurFactor + 2f.dp.toPx() * press,",
                      "Liquid Glass surface blur")
    scrim = "                drawRect((if (isDark) Color.Black else Color.White).copy(alpha = darken))"
    if "drawGlassVeil(isDark, darken)" not in source:
        source = once(source, scrim, "                drawGlassVeil(isDark, darken)",
                      "Liquid Glass surface veil")
    return source

def android_tab_bar(source):
    if "LiquidGlassLook.blurFactor" not in source:
        old = """                                    (if (l > 0f) lerp(8f.dp.toPx(), 16f.dp.toPx(), l) else lerp(8f.dp.toPx(), 2f.dp.toPx(), -l)) +
                                        20f.dp.toPx(),
"""
        new = """                                    ((if (l > 0f) lerp(8f.dp.toPx(), 16f.dp.toPx(), l) else lerp(8f.dp.toPx(), 2f.dp.toPx(), -l)) +
                                        20f.dp.toPx()) * LiquidGlassLook.blurFactor,
"""
        source = once(source, old, new, "Android tab pill blur")
    if "drawGlassVeil(isDark, darken, Color.Black)" not in source:
        source = once(source, "                                drawRect(Color.Black.copy(alpha = darken))\n",
                      "                                drawGlassVeil(isDark, darken, Color.Black)\n",
                      "Android tab pill veil")
    return source

def settings_vm(source):
    if "import com.maxrave.simpmusic.ui.component.LiquidGlassLook" not in source:
        source = once(source, "import com.maxrave.simpmusic.expect.isOnUnmeteredNetwork\n",
                      "import com.maxrave.simpmusic.expect.isOnUnmeteredNetwork\nimport com.maxrave.simpmusic.ui.component.LiquidGlassLook\n",
                      "Liquid Glass settings import")
    if 'const val LIQUID_GLASS_TINT_KEY = "liquid_glass_tint"' not in source:
        anchor = 'const val TITLE_MARQUEE_KEY = "title_marquee"\n'
        addition = '\n/** DataStore key for the adjustable Liquid Glass look. */\nconst val LIQUID_GLASS_TINT_KEY = "liquid_glass_tint"\n\nfun String?.toLiquidGlassTint(): Float = this?.toFloatOrNull()?.takeIf { it.isFinite() }?.coerceIn(0f, 1f) ?: LiquidGlassLook.DEFAULT\n'
        source = once(source, anchor, anchor + addition, "Liquid Glass preference key")
    if "val liquidGlassTint: StateFlow<Float>" not in source:
        anchor = "    val titleMarquee: StateFlow<Boolean> = _titleMarquee\n"
        addition = "\n    private val _liquidGlassTint = MutableStateFlow(LiquidGlassLook.DEFAULT)\n    val liquidGlassTint: StateFlow<Float> = _liquidGlassTint\n"
        source = once(source, anchor, anchor + addition, "Liquid Glass preference state")
    if "getString(LIQUID_GLASS_TINT_KEY)" not in source:
        anchor = '        viewModelScope.launch { dataStoreManager.getString("title_marquee").collect { _titleMarquee.value = it != DataStoreManager.FALSE } }\n'
        source = once(source, anchor, anchor + "        viewModelScope.launch { dataStoreManager.getString(LIQUID_GLASS_TINT_KEY).collect { _liquidGlassTint.value = it.toLiquidGlassTint() } }\n",
                      "Liquid Glass preference collector")
    if "fun setLiquidGlassTint(" not in source:
        anchor = '    fun setTitleMarquee(enabled: Boolean) {\n        viewModelScope.launch { dataStoreManager.putString("title_marquee", if (enabled) DataStoreManager.TRUE else DataStoreManager.FALSE) }\n    }\n'
        source = once(source, anchor, anchor + """
    fun setLiquidGlassTint(tint: Float) {
        viewModelScope.launch { dataStoreManager.putString(LIQUID_GLASS_TINT_KEY, tint.coerceIn(0f, 1f).toString()) }
    }
""", "Liquid Glass preference setter")
    return source

def shared_vm(source):
    if "fun getLiquidGlassTint(): Flow<Float>" not in source:
        anchor = '    fun getTitleMarquee(): Flow<Boolean> = dataStoreManager.getString("title_marquee").map { it != FALSE }\n'
        source = once(source, anchor, anchor + "    fun getLiquidGlassTint(): Flow<Float> = dataStoreManager.getString(LIQUID_GLASS_TINT_KEY).map { it.toLiquidGlassTint() }\n",
                      "Liquid Glass shared getter")
    return source

def app(source):
    if "import com.maxrave.simpmusic.ui.component.LiquidGlassLook" not in source:
        anchor = "import com.maxrave.simpmusic.ui.component.LiquidGlassAppBottomNavigationBar\n"
        source = once(source, anchor, anchor + "import com.maxrave.simpmusic.ui.component.LiquidGlassLook\n",
                      "Liquid Glass app import")
    if "import androidx.compose.runtime.SideEffect" not in source:
        anchor = "import androidx.compose.runtime.LaunchedEffect\n"
        source = once(source, anchor, anchor + "import androidx.compose.runtime.SideEffect\n",
                      "Liquid Glass first-frame SideEffect import")
    if "initialLiquidGlassEnabled: String" not in source:
        anchor = """    onOpenDesktopNotificationSettings: (doNotShowAgain: Boolean) -> Unit = {},
) {"""
        addition = """    onOpenDesktopNotificationSettings: (doNotShowAgain: Boolean) -> Unit = {},
    initialLiquidGlassEnabled: String = DataStoreManager.FALSE,
    initialLiquidGlassTint: Float = LiquidGlassLook.DEFAULT,
) {"""
        source = once(source, anchor, addition, "Liquid Glass initial preference parameters")
    source = once(
        source,
        "val isLiquidGlassEnabled by viewModel.getEnableLiquidGlass().collectAsStateWithLifecycle(DataStoreManager.FALSE)",
        "val isLiquidGlassEnabled by viewModel.getEnableLiquidGlass().collectAsStateWithLifecycle(initialLiquidGlassEnabled)",
        "Liquid Glass enabled first-frame state",
    )
    if "val liquidGlassTint by viewModel.getLiquidGlassTint()" not in source:
        anchor = "    val titleMarquee by viewModel.getTitleMarquee().collectAsStateWithLifecycle(true)\n"
        addition = "    val liquidGlassTint by viewModel.getLiquidGlassTint().collectAsStateWithLifecycle(initialLiquidGlassTint)\n    SideEffect { LiquidGlassLook.tint = liquidGlassTint }\n"
        source = once(source, anchor, anchor + addition, "Liquid Glass tint first-frame state")
    return source

def main_activity(source):
    if "import com.maxrave.simpmusic.ui.component.LiquidGlassLook\n" not in source:
        anchor = "import com.maxrave.simpmusic.viewModel.SharedViewModel\n"
        source = once(source, anchor, anchor + "import com.maxrave.simpmusic.ui.component.LiquidGlassLook\n",
                      "MainActivity Liquid Glass initializer import")
    if "import kotlinx.coroutines.flow.first\n" not in source:
        anchor = "import kotlinx.coroutines.launch\n"
        source = once(source, anchor, anchor + "import kotlinx.coroutines.flow.first\n",
                      "MainActivity Flow first import")
    old = """        setContent {
            App(viewModel)
        }"""
    new = """        // Resolve the persisted appearance before Compose draws its first frame. This avoids
        // briefly rendering the flat interface while DataStore restores the Liquid Glass setting.
        val initialLiquidGlassEnabled = runBlocking { dataStoreManager.enableLiquidGlass.first() }
        val initialLiquidGlassTint = runBlocking { viewModel.getLiquidGlassTint().first() }
        LiquidGlassLook.tint = initialLiquidGlassTint
        setContent {
            App(
                viewModel,
                initialLiquidGlassEnabled = initialLiquidGlassEnabled,
                initialLiquidGlassTint = initialLiquidGlassTint,
            )
        }"""
    return once(source, old, new, "MainActivity pre-composition Liquid Glass hydration")

def settings_screen(source):
    if "import androidx.compose.material3.Slider" not in source:
        source = once(source, "import androidx.compose.material3.RadioButton\n",
                      "import androidx.compose.material3.RadioButton\nimport androidx.compose.material3.Slider\n",
                      "Liquid Glass slider import")
    if "import com.maxrave.simpmusic.ui.component.LiquidGlassLook" not in source:
        source = once(source, "import com.maxrave.simpmusic.ui.component.searchKey\n",
                      "import com.maxrave.simpmusic.ui.component.searchKey\nimport com.maxrave.simpmusic.ui.component.LiquidGlassLook\n",
                      "Liquid Glass look import")
    if "generated.resources.liquid_glass_look" not in source:
        anchor = "import simpmusic.composeapp.generated.resources.enable_liquid_glass_effect_description\n"
        addition = "import simpmusic.composeapp.generated.resources.liquid_glass_look\nimport simpmusic.composeapp.generated.resources.liquid_glass_look_description\nimport simpmusic.composeapp.generated.resources.liquid_glass_clear\nimport simpmusic.composeapp.generated.resources.liquid_glass_tinted\n"
        source = once(source, anchor, anchor + addition, "Liquid Glass slider resources")
    if "val liquidGlassTint by viewModel.liquidGlassTint" not in source:
        anchor = "    val enableLiquidGlass by viewModel.enableLiquidGlass.collectAsStateWithLifecycle()\n"
        source = once(source, anchor, anchor + "    val liquidGlassTint by viewModel.liquidGlassTint.collectAsStateWithLifecycle()\n",
                      "Liquid Glass settings state")
    if "LiquidGlassLookSlider(stored = liquidGlassTint" not in source:
        anchor = """                    SettingItem(
                        title = stringResource(Res.string.enable_liquid_glass_effect),
                        subtitle = stringResource(Res.string.enable_liquid_glass_effect_description),
                        smallSubtitle = true,
                        switch = (enableLiquidGlass to { viewModel.setEnableLiquidGlass(it) }),
                    )"""
        addition = """
                    AnimatedVisibility(
                        visible = enableLiquidGlass,
                    ) {
                        Column {
                            SettingItem(
                                title = stringResource(Res.string.liquid_glass_look),
                                subtitle = stringResource(Res.string.liquid_glass_look_description),
                                smallSubtitle = true,
                            )
                            LiquidGlassLookSlider(stored = liquidGlassTint, onCommit = viewModel::setLiquidGlassTint)
                        }
                    }
"""
        source = once(source, anchor, anchor + addition, "Liquid Glass slider Settings row")
    if "private fun LiquidGlassLookSlider(" not in source:
        source += """
/** Snap the slider to the original middle look so it can be restored precisely. */
private const val LIQUID_GLASS_SNAP = 0.04f

@Composable
private fun LiquidGlassLookSlider(
    stored: Float,
    onCommit: (Float) -> Unit,
) {
    var draft by remember { mutableStateOf<Float?>(null) }
    LaunchedEffect(stored) { draft = null }
    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp)) {
        Slider(
            value = draft ?: stored,
            onValueChange = {
                val snapped = if (kotlin.math.abs(it - LiquidGlassLook.DEFAULT) < LIQUID_GLASS_SNAP) LiquidGlassLook.DEFAULT else it
                draft = snapped
                LiquidGlassLook.tint = snapped
            },
            onValueChangeFinished = { draft?.let(onCommit) },
        )
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(stringResource(Res.string.liquid_glass_clear), style = typo().bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(stringResource(Res.string.liquid_glass_tinted), style = typo().bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
"""
    return source

def strings(source):
    if 'name="liquid_glass_look"' in source:
        return source
    anchor = "    <string name=\"enable_liquid_glass_effect_description\">Enable iOS's liquid glass effect in some position (Android 13+)</string>\n"
    addition = '    <string name="liquid_glass_look">Liquid glass look</string>\n    <string name="liquid_glass_look_description">Make the glass clearer or more tinted</string>\n    <string name="liquid_glass_clear">Clear</string>\n    <string name="liquid_glass_tinted">Tinted</string>\n'
    return once(source, anchor, anchor + addition, "Liquid Glass slider strings")

edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/component/LiquidGlassContainer.kt", glass_container)
edit("composeApp/src/androidMain/kotlin/com/maxrave/simpmusic/ui/component/LiquidGlassTabBar.android.kt", android_tab_bar)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SettingsViewModel.kt", settings_vm)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt", shared_vm)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/App.kt", app)
edit("androidApp/src/main/java/com/maxrave/simpmusic/MainActivity.kt", main_activity)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt", settings_screen)
edit("composeApp/src/commonMain/composeResources/values/strings.xml", strings)

cloud = Path("androidApp/src/main/java/com/maxrave/simpmusic/cloudsync/CloudSyncSettingsSync.kt")
if cloud.is_file():
    source = cloud.read_text()
    if '"liquid_glass_tint"' not in source:
        with_title = '"liquid_glass", "title_marquee",'
        without_title = '"liquid_glass",'
        if source.count(with_title) == 1:
            source = source.replace(with_title, '"liquid_glass", "liquid_glass_tint", "title_marquee",', 1)
        elif source.count(without_title) == 1:
            source = source.replace(without_title, '"liquid_glass", "liquid_glass_tint",', 1)
        else:
            raise SystemExit("Cannot safely add liquid_glass_tint to SimpCloud appearance settings.")
        cloud.write_text(source)

print("V20 Liquid Glass look slider integrated into shared rendering, Android tab bar, Settings and SimpCloud.")
