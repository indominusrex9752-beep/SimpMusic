# SimpMusic V21 Source Audit

## Target

- App repository: `indominusrex9752-beep/SimpMusic`
- Target branch: `Version-Upgrade-2.8` (current default branch)
- Release name: `SimpMusic Debug Apk V21 (Ultimate SimpMusic 2.8)`
- Official reference: `maxrave-dev/SimpMusic`, release tag `v2.8.0`
- Official comparison baseline: `v2.7.0...v2.8.0` (65 commits)
- Custom core pinned by the current V21 workflow: `026cae27e353c93a493c9606622d691e519bbe01`

## Confirmed V21 decisions

- Do not integrate ListenBrainz.
- Do not integrate AI artist filtering.
- Do not redesign SimpCloud. Keep the current Google authentication, automatic upload/download, realtime/manual sync, playback history and settings sync. Only accept small, low-risk improvements after review.
- Preserve all V19/V20 custom features.
- Add a Home-screen section that puts the user's YouTube Music Library playlists before recommendation shelves. This is presentation-only and must not mutate YouTube playlist order.
- Preserve ARM64-only APK output and the `android.injected.testOnly=false` installability guard.

## Verified official 2.8 gaps

### Listening-year calendar and milestones

The pinned custom core does not contain the official 2.8 listening-year model or builder. Its `AnalyticsRepository` interface and implementation also lack `getListeningYear(year)`. The official core adds:

- `ListeningYear` and `ListeningMilestone` models.
- `ListeningYearBuilder` to aggregate daily plays, minutes, distinct songs and artists.
- Analytics datasource queries for dated song plays and first artist plays.
- `AnalyticsRepository.getListeningYear(year)`.
- UI in `ListeningCalendar.kt`, plus calendar and milestone sections in `AnalyticsScreen.kt`.
- Year loading in `AnalyticsViewModel.kt`.

This is a confirmed missing feature and a selected V21 integration. It must be merged into the existing custom Insights V4 rather than replacing its date-range selectors or November 2026 epoch.

### Telemetry and privacy controls

The custom core now contains the official telemetry sink abstraction, and the Android Sentry integration has a separate metrics sink. V21 adds a Settings switch for usage statistics and keeps crash reporting independent of that switch. Default PII transmission is disabled in the Android Sentry setup. The current event set is deliberately small (Home screen use and YouTube Liked feature use); the full official settings-reporting repository and broad usage taxonomy are not yet ported.

## Liquid Glass

V20 already contains the custom Clear/Tinted appearance slider, persisted tint state and SimpCloud allowlist entry. The current user-reported defect is incomplete visual coverage. V21 must compare the official 2.8 glass implementation across:

- `LiquidGlassContainer.kt`
- `LiquidGlassTabBar.android.kt`
- `ModalBottomSheet.kt`
- `App.kt` and `Theme.kt`
- Home, Settings, Search, Album, Artist, Playlist, Queue and player surfaces.

Port the official visual/behavioural changes selectively. Retain the V20 slider, persistence and cloud setting key. Use adaptive fallbacks and avoid blanket blur on every child component.

## Selected official 2.8 refinements still requiring file-level audit

The following were selected, but have not yet been certified as missing or present in the reconstructed V20 build:

- Lyrics improvements.
- Playback improvements.
- Search improvements.
- Queue improvements.
- Remaining official 2.8 UI refinements.

The official 2.7-to-2.8 comparison shows relevant changes in `LyricsView.kt`, `LyricText.kt`, `SearchScreen.kt`, `ModalBottomSheet.kt`, player screens/content, `HomeScreen.kt`, `LibraryScreen.kt`, `PlaylistScreen.kt`, and related view models. Each must be reviewed and selectively ported without overwriting V19/V20 custom behaviour.

## V21 custom work

- Home: YouTube Library playlists first, while preserving recommendation shelves and playlist order.
- SimpCloud: only low-risk, demonstrably safe improvements; otherwise leave the working sync unchanged.
- Insights: calendar integration plus selected charts, streaks, milestones, artist/album breakdown, custom reports and export.
- Playlist management: fix Home reordering, preserve hybrid newly-added/manual ordering, newest-first additions, hold-to-drag, removal, editing and large-list handling.
- Playback: pause-on-mute where supported, song-count timer, long-track resume, disliked-song filtering, shuffle, AutoMix, crossfade, pulse-beat lyrics and recovery.
- UI/performance: loading states, errors, empty states, accessibility, battery, settings organisation, icon fixes and Android 9/15 compatibility.

## Preservation checklist

- SimpCloud Google authentication and automatic upload/download.
- Full settings sync and playback-history sync.
- Insights V4, existing charts and specific day/month/year selectors.
- Fast shuffle.
- Animated Lyrics.
- AutoMix and crossfade.
- System font toggle.
- 16 GB and 32 GB cache options.
- App icon chooser and Settings search.
- V19 playlist management and every other V19/V20 custom feature.

## V21 implementation progress

### Workflow identity

- GitHub Actions display name is now `SimpMusic Debug Apk V21 (Ultimate SimpMusic 2.8)`.
- Artifact name is `SimpMusic Debug Apk V21 (Ultimate SimpMusic 2.8)`, matching the requested release label.
- App version remains 2.8.0 with Android version code 66.
- The workflow still targets the current default branch `Version-Upgrade-2.8`, builds ARM64 only, and retains `android.injected.testOnly=false`.

### Listening calendar source integration

- The custom core now contains `ListeningYear` and `ListeningMilestone` models, a chronological aggregation builder, DAO queries, datasource methods and `AnalyticsRepository.getListeningYear(year)`.
- Added unit tests for daily play counts, distinct-song counting and milestone dates.
- The app repository contains the official 2.8 `ListeningCalendar.kt` component and a V21 overlay that adds calendar state/loading and portrait/landscape Insights sections after the custom Insights archive is applied.
- The V21 workflow pins the core commit containing these additions and runs Python syntax validation for the overlay before applying it.
- This integration has not yet been compiled or runtime-tested. It is source work only; no V21 build has been triggered.

## Additional V21 source integrations

- Home playlist shelf: loads the signed-in user's YouTube Music library and places it before recommendation shelves. Playlist navigation marks these as the user's own playlists; no playlist order mutation is performed.
- YouTube playlist ordering: the V21 overlay compares the complete remote entry list with the last local playlist snapshot, identifies genuinely new entries by video-ID occurrence counts, and moves only those new entries ahead of the first existing entry using individual setVideoId moves. Existing manual order and duplicate entries are retained; the snapshot is saved only after all remote moves succeed. This is source-integrated but not yet runtime-tested.
- Liquid Glass: added a shared glass alert-dialog surface for Home, Settings and music sheets; converted the full-screen Info and Queue sheets to the adaptive sheet surface; added glass to every Settings group, the Home account dropdown, SearchBar and shared ExposedDropdownMenu control. Existing bottom navigation, mini-player, detail-screen surfaces, Clear/Tinted slider and SimpCloud tint setting are retained. Context-menu and other popup coverage still needs review, and all new surfaces require compilation/runtime verification.
- Lyrics: ported official 2.8 common expect plus Android, Desktop and iOS actual bidi direction helpers, replacing Java Bidi usage from commonMain while preserving the custom lyric rendering.
- Playback: ported official YouTube Liked pending-state handling and animated feedback to Spotify and M3 player styles. Requests are tracked by video id to prevent a pending indicator leaking across track changes.
- Insights: added current and longest listening streak summaries to the listening-year calendar alongside the calendar and milestone cards.
- Telemetry: added a user-facing usage-statistics switch. It controls metrics only; crash reports remain separate. The Android metrics sink disables Sentry default PII.

These are source integrations only. They have not yet been compiled or runtime-tested.


## Follow-up source audit corrections

The first pass exposed several integration defects. They have been corrected in the V21 overlays/workflow, but are not yet build-verified:

- Repaired the Listening Calendar overlay's malformed import block.
- Added the missing shared LocalAppBackdrop composition local and provided it from App.kt; Home dropdowns and dialog surfaces now have a real backdrop source.
- Reworked Settings glass against the actual V17 searchable SettingGroup implementation copied by the workflow. Its glass card uses a sibling backdrop layer, preserves Settings search filtering, and does not paint an opaque fill over the glass.
- Updated the dialog wrapper to support both standard AlertDialog content and custom-content call sites. Full-screen Info/Queue cards now use the existing LiquidGlassDialogSurface helper rather than an undefined SheetSurface.
- Corrected telemetry overlay anchors to match the reconstructed V17 SettingsScreen and SharedViewModel, and added the missing Crashlytics telemetry source to the workflow fetch list.
- Updated the workflow core pin to 026cae27e353c93a493c9606622d691e519bbe01, which includes the selected Android playback port and YouTube rating persistence. The compare against the previous telemetry pin contains no library/login-sync changes.
- Added workflow assertions for the shared backdrop provider and the Settings sibling backdrop.
- Added core workflow guards that reject any V21 change to library/login sync paths and verify that the ListenBrainz module and AI artist-filter source remain absent.

These corrections still require a full reconstruction run and compilation. The GitHub Actions workflow remains manually disabled, and no V21 build has been started.


### Official playback port boundary

The official 2.8 playback commit was inspected in the separate core history. Its selected Android playback subset is now ported file-by-file: pause-on-mute, long-track resume, song-count and queue-end sleep timers, disliked-song filtering, YouTube rating persistence, and playback-position storage. ListenBrainz, AI artist filtering, blocked-content/recognition-history tables, and library/login-sync changes were excluded. SimpCloud repository code remains untouched. The MediaPlayerHandler additions have default no-op implementations for platforms without these playback features, keeping the JVM target source-compatible. The Android handler overrides them with the full implementations; Desktop does not gain these features.

## Remaining validation before release

- The V21 source overlays now cover the selected Liquid Glass surfaces: bottom navigation and mini player from the V19/V20 base; shared bottom-sheet surfaces; Home and Settings alerts; full-screen Info/Queue surfaces; Settings groups; Search; exposed dropdowns; the Home account dropdown; and the Insights date-range popup. Album, Artist and Playlist hero controls already use the shared glass components. The Home overlay adds imports conditionally, and the workflow rejects duplicate imports in that screen. Device testing must still confirm the backdrop is visible and the Clear/Tinted slider behaves consistently.
- Selected playback and queue work is integrated in the Android core and app UI: pause-on-mute, long-track resume, skip-disliked, song-count/end-of-song/end-of-queue timer, and the queue-end stop behavior. The YouTube rating is persisted to the existing song row, without adding it to SimpCloud sync.
- Insights V4 retains its existing charts/date ranges/top lists and now includes the listening-year calendar, streaks, milestones and CSV export. Compilation and Android share-sheet testing remain.
- Playlist hybrid ordering is integrated into the V19 playlist editor overlay. Runtime verification is still needed from Home and Library, including duplicates and large playlists.
- The app icon aliases and component names were checked against the Android manifest and application ID. Whether each launcher refreshes its icon immediately still requires Android 9/15 device testing.
- Home/playlist loading speed, loading/error/empty states, accessibility behavior and battery use are preserved from the V19/V20 base and remain device-validation items; no broad refactor was added without a reproducible regression.
- SimpCloud remains unchanged. No ListenBrainz, AI artist filtering, block-list or recognition-history database features were introduced.
- The JVM handler remains source-compatible through explicit optional default hooks; the selected playback features are implemented on Android, the target of this ARM64 build.

## Build policy

No V21 build has been started. The workflow includes Python syntax/anchor checks, source guards, the core pin assertion, ARM64-only APK validation, and the android:testOnly=false installation guard before artifact upload. The workflow remains manually disabled and must be re-enabled in GitHub when the first build is authorized. The first Gradle compile and subsequent Android 9/15 tests are still required; source review cannot substitute for those checks.


### Selected playback port follow-up

- The core playback subset is now pinned at `026cae27e353c93a493c9606622d691e519bbe01` in the core `Version-Upgrade-2.8` branch. The 20-file comparison against the prior telemetry pin contains the Android playback handler, pause-on-mute, long-track resume, disliked-song filtering, song-count/queue-end sleep timer, playback-position persistence, and the matching Room/data-store interfaces.
- The same compare contains no library/login-sync paths, ListenBrainz module, AI artist-filter source, blocked-content entities, or recognition-history entities. SimpCloud remains untouched.
- The custom database is version 30. Its source includes the selected `PlaybackPositionEntity` and a 29→30 auto-migration. A stale upstream version-30 schema export was deliberately removed because it did not describe this custom entity set; Room must export the schema from the actual V21 database source during compilation. This migration must be verified by the first compile and on an existing V20 database before release.
- Added the V21 sleep-timer UI bridge for minutes, end-of-song, song-count, and end-of-queue/album choices. Added Settings controls for pause-on-mute, long-track resume, and skip-disliked. Added the missing notification from a manual YouTube dislike to the core skip-disliked handler. Added the missing Room/DAO persistence for YouTube LIKE/DISLIKE status, including successful like, dislike and unlike requests; signed-out responses do not erase a previously stored dislike.
- The playback UI and Settings overlays are reconstructed from the V17 source, so their Python anchors were checked against the actual V17 files. The sleep timer and preference plumbing are still uncompiled and need the first Gradle validation.
- The JVM handler uses the new optional interface defaults and remains source-compatible; song-count timers, queue-end timers and disliked filtering are implemented only in the Android handler, which is the target of this ARM64 build.

### Current build readiness

- No V21 build has been started.
- The core pin in `.github/workflows/android.yml` now matches the core branch head above.
- The workflow remains manually disabled; it must be re-enabled in GitHub after the source audit is complete.
- The selected Android V21 features are source-integrated and the workflow guards have been updated. The first ARM64 build is now the next validation step; no compile or runtime success is claimed yet.
