# macOS 15 compatibility audit

Baseline: wunax/strimr `bf4e2b1c15bab92694d1fb4a4566dc1e3d087ae9` (2026-12-09). Target: macOS 15.0+, ARM64; requested acceptance machine: macOS 15.7.1, M2 Pro. Build SDK: Xcode 26.2 / macOS 26.2. Audit started 2026-12-11.

## Source and deployment review

Reviewed project target membership, synchronized Shared/macOS folders, build configurations, schemes, configuration templates, entitlements, workflows, package manifests/pins and API availability sites. The automated source inventory covers 521 Shared Swift files (95,628 lines), 28 native macOS files (6,179 lines), 193 test files (21,388 lines), measured at the upstream baseline, and separate iOS/tvOS source trees. Targeted review covers compatibility boundaries and core feature paths; it is not a claim of a line-by-line correctness or security audit. The macOS app compiles Shared plus Strimr-macOS; iOS/tvOS-specific UI is separate. There was no existing AGENTS.md. Xcode project objectVersion 100 is rejected by Xcode 26.2; use format 77 and select the engine traits in a local SwiftPM 6.1 adapter. The adapter preserves the upstream AetherEngine module/API and exact revision. Native macOS app and its test host were 26.0 in both Debug and Release; these become 15.0. Dormant macOS settings in the iOS-only target stay unchanged because it supports only iphoneos/iphonesimulator and has Catalyst disabled.

AetherEngine has one recorded Swift 6.2 source compatibility patch: a private Sendable handoff around the DTS:X probe, preserving exclusive decoder use until the worker is awaited and reset. The decoder itself is not made globally Sendable; codec logic, cancellation guards and traits stay intact. The patch is limited to the OS-26 APAC producer; macOS 15 continues on the original channel fallback.

Plex/Jellyfin providers, AetherEngine player/controller, subtitle renderer, offline cache/progress reconciliation, live TV, trackers, Seerr, deep links and other feature implementations are retained. Retention of source is not a runtime test result. SDK availability diagnostics from a real Xcode build supplement the source scan.

## Merge maintenance map

| Changed area | Reason / invariant to preserve when rebasing |
| --- | --- |
| Strimr.xcodeproj | App/test minimum 15.0; format 77 readable by Xcode 26; local package references retain original modules/products. |
| Packages/StrimrPlayback | Explicit engine revision and original three traits; no replacement playback engine. |
| Packages/combine-schedulers | Upstream source/tests/license unchanged; canonical IssueReporting URL in the Swift 6.1 manifest only. Recheck hashes before an upstream update. |
| patches/AetherEngine-swift62-dtsx-handoff.patch | Swift 6.2 detached probe ownership compatibility; exact revision/file hashes and sequential decoder handoff. |
| Strimr-macOS/Features/Player/PlayerView.swift | Bound SwiftUI constraint-solver expressions with AnyView groups; keep every modifier, callback and their order. |
| Shared/Features/MediaDetail/MediaQuickActions.swift; Shared/Features/Settings/ServerDetailView.swift | Explicit optional async callback types/branches for Swift 6.2 inference; retain server operations and capability checks. |
| Shared/Offline/Artwork/CachedArtworkService.swift | Read-only CGImage alpha helper is nonisolated; keep resizing/encoding on its background executor. |
| scripts/macos15; .github/workflows/macos15-arm64.yml | Reproducible build, frozen pins, binary audits, host tests, ad-hoc signing and separate startup scope. |

## Newer API boundaries

| Component | New API / behavior | macOS 15 route |
| --- | --- | --- |
| Shared/Views/Theme/GlassSurface.swift | SwiftUI Glass / glassEffect, guarded at macOS 26 | Existing ultraThinMaterial in the same shape; accessibility uses opaque fill. Keep original layout and controls. |
| Shared/Features/Settings/SettingsViewModel.swift | Spatial object audio setting, guarded at macOS 26 | Hidden when unavailable; normal audio controls remain. |
| AetherEngine Audio/Spatial and HLSVideoEngine+SpatialAudio | APAC encoding / object rendering, classes and call sites guarded at OS 26 | Channel bridge; software audio producer falls back to PCM. No claim of identical object metadata on 15. |
| AetherEngine FrameChain / FrameToneMapper / FrameUpscaler / LanczosPlaneScaler | OS 26 video processing pipeline, annotated types and guarded entry points | Existing playback route without the optional processing stage; native HDR and software decoding remain. |
| AetherEngine HDR10PassThroughProbe | OS 26 probe uses FrameChain | Guard returns before constructing unsupported stage. Hardware/display behavior needs testing. |
| AetherEngine SampleBufferRenderer / View/HeldStill | preferredDynamicRange (OS 26), guarded | Existing wantsExtendedDynamicRangeContent enables HDR on macOS 15 display layers and held stills. Actual output needs display/media testing. |
| AetherEngine VTCapabilityProbe | OS/compiler-sensitive AV1 probe | Existing software fallback; M2 Pro lacks AV1 hardware decode. |
| Shared/Features/Home/HomeView.swift | scrollEdgeEffectStyle | iOS-only conditional block; does not enter macOS target. |

AetherEngine contains SDK/compiler guards for newer symbols as well as runtime availability. Review these again after every upstream update; broad deployment-target replacement alone is insufficient.

## Dependency review

All 12 baseline dependencies were checked at their exact revisions. The current graph keeps 11 remote pins and the source-identical local CombineSchedulers 1.2.2 package; its sole implementation-independent change is the SDK-26 manifest identity fix. Declared minimums are not a substitute for inspecting binary load commands.

| Package | Locked version / revision | Declared macOS minimum | Type / notes |
| --- | --- | --- | --- |
| AetherEngine | 1ea94973bd9b9be0bd7ae81992cc56fda8d5ce9c | 15 | Swift tools 6.1; preserve DTSXObjectAudio, TrueHDObjectAudio, DolbyVisionStillReshaping traits. Pinned by revision in the local StrimrPlayback adapter. |
| FFmpegBuild | 3.19.2 / 6169df99 | 14 | Nine dynamic Aether-prefixed codec/filter dependencies, including dav1d, zimg, zvbi. Audit actual embedded frameworks. |
| LibDovi | 2.2.0 / caff7009 | 14 | Binary XCFramework, Dolby Vision RPU support. |
| LibTrueHD | 3.2.0 / 12b26e48 | 15 | Binary XCFramework, retained object-audio trait; OS 15 uses channel fallback. |
| SMBClient | 0.3.1 / e636c2b2 | 10.15 | Pure Swift; engine SMB product is separate from main app engine product. |
| swift-ass-renderer | 5cbdf215fa149ca12685bb7d19ee18aa231e55bf | 12 | Swift tools 5.8; source; now pinned by revision. Preserve styled subtitles. |
| swift-libass | 1.4.0 / 6513c488 | 12 | Binary libass/fontconfig/freetype/harfbuzz/fribidi/libpng plus Swift wrapper; links system expat/iconv/z/m. |
| combine-schedulers (local) | 1.2.2 / 114354e8 | 10.15 | Unchanged upstream Sources/Tests/LICENSE, verified by Git blob hashes. Local Swift 6.1 manifest selects canonical IssueReporting 2.1.x, as the upstream Swift 6.4 manifest does. |
| swift-concurrency-extras | 1.4.3 / 8a4260f7 | 10.15 | Swift tools 6.0. |
| swift-issue-reporting | 2.1.2 / b23bb449 | 10.15 | Original canonical repository and revision retained; Swift tools 6.0. |
| GRDB.swift | 7.11.1 / b83108d1 | 10.15 | Swift tools 6.1; source SQLite database; offline features retained. |
| sentry-cocoa | 9.21.0 / 53eb9bd5 | 10.14 | Swift tools 6.0; upstream manifest selects binary/source product; verify binary minimum in CI. |

Renderer manifests also name snapshot-testing for their own tests, and several packages conditionally name docc/OpenCombine/KSCrash; these are not in the app's committed resolution. CI must resolve committed pins without silent updates; any graph changes need a fresh audit.

## Binary inspection evidence (2026-12-11)

Downloaded the macOS slices directly at the locked revisions and verified each file's Git blob SHA-1; Sentry's release ZIP SHA256 matches its SwiftPM checksum. Parsed both universal Mach-O slices and every Mach-O member of static archives without modifying them. Detailed architectures, object counts, minimum OS, SDK and dynamic loads are in [macos15-dependency-binaries.json](Documentation/macos15-dependency-binaries.json).

| Binary group | Observed minimum OS | Observed SDK | Result |
| --- | --- | --- | --- |
| All nine FFmpeg dynamic frameworks, ARM64 + x86_64 | 14.0 | 27.2 | Floors within target; system loads and Aether @rpath dependencies only. SDK 27 build provenance is retained, not relabeled. |
| libdovi.a | ARM64 11.0 / x86_64 10.12 | See JSON | Archive members within target. |
| libtruehd_atmos.a | 15.0, both architectures | See JSON | Archive members within target. |
| libass, fontconfig, freetype, harfbuzz, fribidi, libpng archives | 12.0, both architectures | See JSON | Archive members within target. |
| Sentry static framework (including ARM64e slice) | ARM64 11.0 / x86_64 10.14 | 15.5 | Archive members within target; release archive checksum verified. |

These are dependency inputs, not the final app. SDK provenance newer than 26 does not itself raise minos, but imported system symbols and runtime behavior still need verification. CI rechecks the linked/embedded app and dylib resolution after Xcode 26 builds it.

## Binary and signing scope

`audit-dependencies.py` checks macOS input XCFramework version records (including static archives) after resolution. `audit-bundle.py` checks every embedded Mach-O, all slices' minimums/platforms, ARM64 availability, rpaths, and load/reexport/weak dylib paths. It rejects unresolved non-system dependencies, external Homebrew/build-machine paths and minimums above 15.0. Audit runs before and after signing. No binary version patching is permitted. Static archives become part of the final executable; their source package metadata and build/link diagnostics complement the final bundle audit.

The load-command report does not prove that system symbols used inside third-party prebuilt binaries exist on macOS 15. Real OS launch/media testing is required, including weak imports and rarely used routes. Ad-hoc signature verification is integrity validation, not notarization, Gatekeeper acceptance, entitlement provisioning, or successful playback.

The ad-hoc distribution omits the restricted `com.apple.developer.group-session` entitlement; upstream's provisioned entitlements remain unchanged. SharePlay code remains, but this package cannot promise SharePlay authorization. A properly provisioned build is required for that test.

## Verification status

Verified artifact: [download Actions package](https://github.com/sky9662/strimr-for-macOS15/actions/runs/51032500469/artifacts/17537139925). Extract the Actions wrapper to obtain `Strimr-macOS15-arm64.zip` and its checksum. Artifact retention ends 2027-01-21. Exact receipts: [release verification](Documentation/macos15-release-verification.json), [SHA256](Documentation/Strimr-macOS15-arm64.zip.sha256), [final Mach-O audit](Documentation/macos15-final-macho-audit.json), [signed entitlements](Documentation/macos15-signed-entitlements.plist).

- [CI 51032500469](https://github.com/sky9662/strimr-for-macOS15/actions/runs/51032500469) passed for tested app source `450bb8cc10ec9a8110c07b5bbe20f87048684d19`. Later documentation-only commits do not change the packaged app.
- Build host: Intel Mac mini, macOS 15.8.3 (24H241). Xcode 26.2 (17C52), Swift 6.2.3, SDK 26.2. Release main executable is ARM64, minimum 15.0. Dependency vendor/pin/input checks and all three engine trait checks passed.
- Host suite: 1,435 test definitions passed, 1,577 expanded executions including parameterized cases; 0 failures, 0 skipped. Tests ran as x86_64. The ten binary-audit rejection fixtures also passed.
- Final bundle: 11 Mach-O files audited, every ARM64 slice present, all slices minimum <=15.0, all 39 non-system load references resolved inside the bundle. Main min15.0/SDK26.2; nine FFmpeg frameworks min14.0/SDK27.2; embedded Sentry framework min11.0/SDK26.2. The earlier Sentry static-input report is separate from this final dynamic framework.
- Ad-hoc signature passed `codesign --verify --deep --strict`. Read-back entitlements exactly match the intended four permissions; **App Sandbox is true**. Independent downloaded-ZIP inspection confirmed CRC, SHA256, source provenance, architectures, minimums and signature load commands.
- Archive: 31,093,504 bytes; SHA256 `cce11e7fdec64c8b33d177f374328eaca1755b5c0f8af705b7fd472cf54f651f`.
- ARM64 Release execution: **NOT TESTED** in this successful Intel run. Native ARM64 hosted runners repeatedly failed acquisition; keep their separate run results distinct. macOS 15.7.1 / M2 Pro launch, actual Plex/Jellyfin sessions, subtitles, HDR, audio routing, progress sync and other physical acceptance remain **NOT TESTED**.

## Additional native ARM64 execution evidence

[Native ARM64 run 51032506193](https://github.com/sky9662/strimr-for-macOS15/actions/runs/51032506193) also passed for the same app source `450bb8c`. Host: macOS 26.7.3 (25G342), ARM64; Xcode 26.2 / SDK 26.2; output minimum 15.0. All 1,435 test definitions / 1,577 expanded executions passed, with no failures or skips. All three engine traits, the 11-file Mach-O audit, ad-hoc signature and read-back Sandbox permissions passed. The signed Release process survived the 12-second startup check without early exit; the captured launch log was empty.

This is a separate artifact, SHA256 `036fef7ce458440b9c5a4f94db644d30533ef22349dfeb12a90917f33d605b21`, not the primary Intel-host download's checksum. [Native receipt](Documentation/macos15-native-arm64-verification.json) and [separate native artifact](https://github.com/sky9662/strimr-for-macOS15/actions/runs/51032506193/artifacts/17538738716). A process remaining alive on macOS 26 does not prove rendered UI, media playback, server access, HDR, sync, macOS 15 ARM64 startup, or the requested physical macOS 15.7.1 / M2 Pro acceptance.

## Sandbox distribution behavior

The verified ZIP contains a normal Strimr.app, without a privileged installer, LaunchDaemon, kernel or system extension. The ad-hoc entitlements explicitly enable App Sandbox, network client/server and read-only access to user-selected files. Settings/cache/offline data use the app's user container; account secrets use macOS Keychain. This is not a promise of zero storage/network activity. Read-back signed entitlements were verified in this release; repeat that check for every later package. The source/packaging scan found no privileged helper or system-service installation API. Physical sandbox behavior remains part of runtime acceptance.

Upstream Swift 5 concurrency / default actor isolation warnings remain in the first Release log (31 distinct warning messages, including other warning types). Concurrency checking was not globally disabled; this is not a warning-free Swift 6 migration.
