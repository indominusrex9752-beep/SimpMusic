from pathlib import Path

def edit(path, transform):
    file = Path(path)
    if not file.is_file():
        raise SystemExit(f"Required V20 integration file is missing: {path}")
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

def theme(source):
    if "val LocalSystemFont =" not in source:
        source = once(source,
            "val LocalTitleMarquee = staticCompositionLocalOf { true }\n",
            "val LocalTitleMarquee = staticCompositionLocalOf { true }\n\n/** Whether text uses the device's default font instead of Poppins. */\nval LocalSystemFont = staticCompositionLocalOf { false }\n",
            "system-font theme local")
    if "systemFont: Boolean = false" not in source:
        source = once(source, "    titleMarquee: Boolean = true,\n",
                      "    titleMarquee: Boolean = true,\n    systemFont: Boolean = false,\n",
                      "system-font theme parameter")
    if "CompositionLocalProvider(LocalSystemFont provides systemFont)" not in source:
        inner = """    MaterialExpressiveTheme(
        colorScheme = colorScheme,
        content = {
            CompositionLocalProvider(
                LocalRippleConfiguration provides SoftRippleConfiguration,
                LocalContentColor provides colorScheme.onSurfaceVariant,
                LocalAppColors provides if (isDark) DarkAppColors else LightAppColors,
                LocalIsDarkTheme provides isDark,
                LocalForcedDarkColorScheme provides forcedDarkScheme,
                LocalAppColorScheme provides colorScheme,
                LocalAppIsDark provides isDark,
                LocalLiquidGlassEnabled provides liquidGlassEnabled,
                LocalTitleMarquee provides titleMarquee,
                LocalIsAmoled provides isAmoled,
                content = content,
            )
        },
        typography = typo(colorScheme),
    )
"""
        wrapped = """    // Typography is built before the theme's content locals, so this provider must wrap the theme.
    CompositionLocalProvider(LocalSystemFont provides systemFont) {
        MaterialExpressiveTheme(
            colorScheme = colorScheme,
            content = {
                CompositionLocalProvider(
                    LocalRippleConfiguration provides SoftRippleConfiguration,
                    LocalContentColor provides colorScheme.onSurfaceVariant,
                    LocalAppColors provides if (isDark) DarkAppColors else LightAppColors,
                    LocalIsDarkTheme provides isDark,
                    LocalForcedDarkColorScheme provides forcedDarkScheme,
                    LocalAppColorScheme provides colorScheme,
                    LocalAppIsDark provides isDark,
                    LocalLiquidGlassEnabled provides liquidGlassEnabled,
                    LocalTitleMarquee provides titleMarquee,
                    LocalIsAmoled provides isAmoled,
                    content = content,
                )
            },
            typography = typo(colorScheme),
        )
    }
"""
        if inner not in source:
            raise SystemExit("Cannot safely wrap MaterialExpressiveTheme with the system-font provider.")
        source = source.replace(inner, wrapped, 1)
    return source

def typo(source):
    if "fun poppinsFontFamily()" in source:
        return source
    old = "@Composable\nfun fontFamily(): FontFamily =\n    FontFamily(\n        Font(Res.font.poppins_medium, FontWeight.Normal, FontStyle.Normal),\n    )"
    new = "@Composable\nfun fontFamily(): FontFamily = if (LocalSystemFont.current) FontFamily.Default else poppinsFontFamily()\n\n/** Poppins font for fixed visual designs that should not follow the system-font setting. */\n@Composable\nfun poppinsFontFamily(): FontFamily =\n    FontFamily(\n        Font(Res.font.poppins_medium, FontWeight.Normal, FontStyle.Normal),\n    )"
    return once(source, old, new, "system-font typography")

def settings_vm(source):
    if 'const val SYSTEM_FONT_KEY = "system_font"' not in source:
        source = once(source, 'const val TITLE_MARQUEE_KEY = "title_marquee"\n',
            'const val TITLE_MARQUEE_KEY = "title_marquee"\n\n/** DataStore key for using the device system font instead of Poppins. */\nconst val SYSTEM_FONT_KEY = "system_font"\n',
            "system-font preference key")
    if "val systemFont: StateFlow<Boolean>" not in source:
        source = once(source, "    val titleMarquee: StateFlow<Boolean> = _titleMarquee\n",
            "    val titleMarquee: StateFlow<Boolean> = _titleMarquee\n\n    private val _systemFont = MutableStateFlow(false)\n    val systemFont: StateFlow<Boolean> = _systemFont\n",
            "system-font preference state")
    collector = "            dataStoreManager.getString(TITLE_MARQUEE_KEY).collect { _titleMarquee.value = it != DataStoreManager.FALSE }\n"
    if "getString(SYSTEM_FONT_KEY)" not in source:
        source = once(source, collector, collector + "            dataStoreManager.getString(SYSTEM_FONT_KEY).collect { _systemFont.value = it == DataStoreManager.TRUE }\n",
                      "system-font preference collector")
    setter = "    fun setTitleMarquee(enabled: Boolean) {\n        viewModelScope.launch {\n            dataStoreManager.putString(TITLE_MARQUEE_KEY, if (enabled) DataStoreManager.TRUE else DataStoreManager.FALSE)\n        }\n    }\n"
    if "fun setSystemFont(" not in source:
        source = once(source, setter, setter + "\n    fun setSystemFont(enabled: Boolean) {\n        viewModelScope.launch {\n            dataStoreManager.putString(SYSTEM_FONT_KEY, if (enabled) DataStoreManager.TRUE else DataStoreManager.FALSE)\n        }\n    }\n",
                      "system-font preference setter")
    return source

def shared_vm(source):
    if "fun getSystemFont(): Flow<Boolean>" not in source:
        anchor = "    fun getTitleMarquee(): Flow<Boolean> = dataStoreManager.getString(TITLE_MARQUEE_KEY).map { it != DataStoreManager.FALSE }\n"
        source = once(source, anchor, anchor + "    fun getSystemFont(): Flow<Boolean> = dataStoreManager.getString(SYSTEM_FONT_KEY).map { it == DataStoreManager.TRUE }\n",
                      "system-font shared getter")
    return source

def app(source):
    if "val systemFont by viewModel.getSystemFont()" not in source:
        anchor = "    val titleMarquee by viewModel.getTitleMarquee().collectAsStateWithLifecycle(true)\n"
        source = once(source, anchor, anchor + "    val systemFont by viewModel.getSystemFont().collectAsStateWithLifecycle(false)\n",
                      "system-font app state")
    if "systemFont = systemFont" not in source:
        source = once(source, "        titleMarquee = titleMarquee,\n",
                      "        titleMarquee = titleMarquee,\n        systemFont = systemFont,\n",
                      "system-font app theme argument")
    return source

def settings_screen(source):
    if "generated.resources.use_system_font" not in source:
        anchor = "import simpmusic.composeapp.generated.resources.scroll_long_text_description\n"
        source = once(source, anchor, anchor + "import simpmusic.composeapp.generated.resources.use_system_font\nimport simpmusic.composeapp.generated.resources.use_system_font_description\n",
                      "system-font resource imports")
    if "val useSystemFont by viewModel.systemFont" not in source:
        anchor = "    val scrollLongText by viewModel.titleMarquee.collectAsStateWithLifecycle()\n"
        source = once(source, anchor, anchor + "    val useSystemFont by viewModel.systemFont.collectAsStateWithLifecycle()\n",
                      "system-font settings state")
    if "viewModel.setSystemFont(it)" not in source:
        anchor = "                        SettingItem(\n                            title = stringResource(Res.string.scroll_long_text),\n                            subtitle = stringResource(Res.string.scroll_long_text_description),\n                            smallSubtitle = true,\n                            switch = (scrollLongText to { viewModel.setTitleMarquee(it) }),\n                        )\n"
        new = anchor + "                        SettingItem(\n                            title = stringResource(Res.string.use_system_font),\n                            subtitle = stringResource(Res.string.use_system_font_description),\n                            smallSubtitle = true,\n                            switch = (useSystemFont to { viewModel.setSystemFont(it) }),\n                        )\n"
        source = once(source, anchor, new, "system-font settings row")
    return source

def strings(source):
    if 'name="use_system_font"' in source:
        return source
    anchor = '    <string name="scroll_long_text_description">Titles and names too long for their row scroll across it. Turn off to keep them still</string>\n'
    return once(source, anchor, anchor + '    <string name="use_system_font">Use system font</string>\n    <string name="use_system_font_description">Show text in your device&apos;s font instead of Poppins</string>\n',
                "system-font resources")

def desktop_mini_player(source):
    if "LocalSystemFont provides systemFont" in source:
        return source
    source = once(source, "import com.maxrave.simpmusic.ui.theme.LocalTitleMarquee\n",
                  "import com.maxrave.simpmusic.ui.theme.LocalTitleMarquee\nimport com.maxrave.simpmusic.ui.theme.LocalSystemFont\n",
                  "desktop system-font import")
    source = once(source, "        val titleMarquee by sharedViewModel.getTitleMarquee().collectAsState(true)\n",
                  "        val titleMarquee by sharedViewModel.getTitleMarquee().collectAsState(true)\n        val systemFont by sharedViewModel.getSystemFont().collectAsState(false)\n",
                  "desktop system-font state")
    return once(source, "        CompositionLocalProvider(LocalTitleMarquee provides titleMarquee) {\n",
                "        CompositionLocalProvider(\n            LocalTitleMarquee provides titleMarquee,\n            LocalSystemFont provides systemFont,\n        ) {\n",
                "desktop system-font provider")

edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/theme/Theme.kt", theme)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/theme/Typo.kt", typo)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SettingsViewModel.kt", settings_vm)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/viewModel/SharedViewModel.kt", shared_vm)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/App.kt", app)
edit("composeApp/src/commonMain/kotlin/com/maxrave/simpmusic/ui/screen/home/SettingScreen.kt", settings_screen)
edit("composeApp/src/commonMain/composeResources/values/strings.xml", strings)
edit("composeApp/src/jvmMain/kotlin/com/maxrave/simpmusic/ui/mini_player/MiniPlayerWindow.kt", desktop_mini_player)

def desktop_library_sync(source):
    if "systemFont = systemFont" in source:
        return source
    anchor = "    val customThemeColorHex by sharedViewModel.getCustomThemeColor().collectAsStateWithLifecycle(DataStoreManager.DEFAULT_THEME_COLOR_HEX)\n"
    source = once(source, anchor, anchor + "    val systemFont by sharedViewModel.getSystemFont().collectAsStateWithLifecycle(false)\n",
                  "desktop library-sync system-font state")
    return once(source, "        customThemeColor = parseThemeColorHex(customThemeColorHex),\n",
                "        customThemeColor = parseThemeColorHex(customThemeColorHex),\n        systemFont = systemFont,\n",
                "desktop library-sync system-font theme argument")

edit("composeApp/src/jvmMain/kotlin/com/maxrave/simpmusic/expect/ui/LibrarySync.jvm.kt", desktop_library_sync)

# Include the preference in SimpCloud's full settings snapshot when that V16 layer is present.
cloud = Path("androidApp/src/main/java/com/maxrave/simpmusic/cloudsync/CloudSyncSettingsSync.kt")
if cloud.is_file():
    source = cloud.read_text()
    if '"system_font"' not in source or '"liquid_glass_tint"' not in source:
        anchor = '"theme_mode", "theme_color_source", "custom_theme_color", "now_playing_style", "liquid_glass",'
        if source.count(anchor) == 1:
            replacement = '"theme_mode", "theme_color_source", "custom_theme_color", "now_playing_style", "liquid_glass", "liquid_glass_tint", "system_font",'
            source = source.replace(anchor, replacement, 1)
        else:
            partial = '"theme_mode", "theme_color_source", "custom_theme_color", "now_playing_style", "liquid_glass", "system_font",'
            if source.count(partial) != 1:
                raise SystemExit("Cannot safely add V20 appearance settings to SimpCloud.")
            source = source.replace(partial, partial.replace('"liquid_glass",', '"liquid_glass", "liquid_glass_tint",'), 1)
        cloud.write_text(source)

print("V20 system-font preference integrated for Android, shared UI, Desktop surfaces and SimpCloud settings.")
