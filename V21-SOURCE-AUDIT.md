# SimpMusic V21 Source Audit

## Target

- App repository: `indominusrex9752-beep/SimpMusic`
- Target branch: `Version-Upgrade-2.8` (current default branch)
- Release name: `SimpMusic Debug Apk V21 (Ultimate SimpMusic 2.8)`
- Official reference: `maxrave-dev/SimpMusic`, release tag `v2.8.0`
- Official comparison baseline: `v2.7.0...v2.8.0` (65 commits)
- Custom core pinned by the current V20 workflow: `e1dae8b1bb7005474d800dff996fa48294efb6d8`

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

The pinned custom core does not contain the official `UsageStatisticsRepository` interface/implementation. The V20 foundation also lacks the official `USAGE_STATISTICS_KEY`, `usageStatistics` state and `setUsageStatistics` setting flow. Official 2.8 adds a user-controlled usage-statistics switch, gated by telemetry availability. Integrate the opt-out control without changing crash-report behaviour or enabling any new collection by default beyond the official product semantics. Keep the control honest about what data is and is not sent.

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
- Artifact name is `SimpMusic-Debug-APK-V21-Ultimate-SimpMusic-2.8`.
- App version remains 2.8.0 with Android version code 66.
- The workflow still targets the current default branch `Version-Upgrade-2.8`, builds ARM64 only, and retains `android.injected.testOnly=false`.

### Listening calendar source integration

- The custom core now contains `ListeningYear` and `ListeningMilestone` models, a chronological aggregation builder, DAO queries, datasource methods and `AnalyticsRepository.getListeningYear(year)`.
- Added unit tests for daily play counts, distinct-song counting and milestone dates.
- The app repository contains the official 2.8 `ListeningCalendar.kt` component and a V21 overlay that adds calendar state/loading and portrait/landscape Insights sections after the custom Insights archive is applied.
- The V21 workflow pins the core commit containing these additions and runs Python syntax validation for the overlay before applying it.
- This integration has not yet been compiled or runtime-tested. It is source work only; no V21 build has been triggered.

## Build policy

No build is to be triggered during the audit or while implementation is incomplete. Before the first V21 build, review the complete diff, validate the overlay scripts, verify ARM64-only output configuration and the normal-installation manifest guard, and run the available source/static checks.
