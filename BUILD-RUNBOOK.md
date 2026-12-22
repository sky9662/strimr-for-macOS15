# Build and run

Current verified package: [Actions download](https://github.com/sky9662/strimr-for-macOS15/actions/runs/51032500469/artifacts/17537139925), retained until 2027-01-21. It contains the application ZIP plus SHA256. Tested app source: `450bb8cc10ec9a8110c07b5bbe20f87048684d19`; [verification receipt](Documentation/macos15-release-verification.json). This is an ARM64 Release cross-compiled on Intel; its ARM64 process and the requested M2 Pro / macOS 15.7.1 setup were not executed.

## Reproducible ARM64 build

Use an Apple Silicon Mac and `/Applications/Xcode_26.2.app`, not just Command Line Tools. SDK 26.2 builds an app whose minimum OS is 15.0. CI selects the same Xcode explicitly and asserts the expected host architecture before building; Release always targets ARM64. The default host is macOS 15; manual dispatch can select the standard macOS 26 ARM64 runner when macOS 15 capacity is unavailable. This changes the test host OS, not the SDK or deployment target; a pass on 26 does not validate runtime behavior on 15. The `macos-15-intel` dispatch option cross-compiles ARM64 when ARM64 runners are unavailable. On Intel the existing tests run as x86_64, the Release ARM64 process is not executed, and CI records that limitation. The app bundle audit still requires ARM64.

```sh
export DEVELOPER_DIR=/Applications/Xcode_26.2.app/Contents/Developer
cp Config/Config-example.xcconfig Config/Config.xcconfig
printf '\nPRODUCT_BUNDLE_IDENTIFIER = app.strimr.macos15\n' >> Config/Config.xcconfig
touch Config/Config-TopShelf.xcconfig
bash scripts/macos15/build.sh
bash scripts/macos15/package.sh
```

The local CombineSchedulers 1.2.2 package preserves the original implementation/tests/license and fixes only the compiler-selected manifest URL; `verify-vendor.py` checks its Git blob hashes and exact manifest delta before every build. The format-77 project uses a local SwiftPM adapter to pin AetherEngine and enable its original traits. Xcode may refresh lockfile bookkeeping, but the build compares every dependency identity/revision/location against the committed snapshot and fails on changes. The build applies the reviewed AetherEngine Swift 6.2 source patch after verifying upstream HEAD and exact file hashes; the receipt is `build/dependency-patches.json`. The build performs a clean Release build and checks the compiler trait defines. `Contents/Resources/macos15-build.json` in the signed app records source commit, toolchain, host and deployment floor.

Build output: `build/Strimr-macOS15-arm64.zip` and its SHA256 file. Build and resolution logs, xcresult, Mach-O audit and signing diagnostics live under `build/`. The workflow `.github/workflows/macos15-arm64.yml` runs on pushes to the compatibility branch, matching PRs and manual dispatch. Download the `Strimr-macOS15-arm64` Actions artifact; extract its wrapper ZIP to obtain the named application ZIP. Logs/results are a separate `macos15-diagnostics` artifact, retained for 30 days; `test-summary.json` supplements the full xcresult when the tool can export it.

The build script also audits macOS XCFramework input slices, including version records of static archive members, and writes `build/dependency-input-audit.json`. The ad-hoc package uses a standard ad-hoc signature and retains sandbox/network/file entitlements. The upstream project keeps hardened runtime enabled for provisioned builds; the unprovisioned ZIP does not add Team-ID-based hardened library validation. The package script audits every embedded Mach-O slice, resolves non-system dylibs within the bundle, signs nested code inside-out, signs the app with sandbox/network/file entitlements, verifies with `codesign --verify --deep --strict`, then archives using `ditto` to preserve bundle links and metadata. It does not rewrite minimum-version load commands. System-framework symbol availability still requires a real OS launch and feature testing.

## Tests

CI runs dependency preparation (`build.sh prepare`), the existing host suite, then a clean Release (`build.sh release`), packaging and startup checks. The release subcommand rechecks the frozen lock map and exact patched source; it requires the preparation outputs. The default `build.sh` still performs both preparation and Release for local builds. Running tests first reports test-source errors before the expensive Release optimization.

CI also checks that the signed Release process survives startup for 12 seconds, catching immediate dyld/signature crashes. This checks process lifetime, not rendered UI or playback. CI runs the existing `StrimrTests` host suite with the macOS target at 15.0. The full `xcodebuild test` command is recorded in the workflow. Tests execute on the runner's OS, which is not guaranteed to be 15.7.1 or M2 Pro. For a local retry use a fresh result bundle path; xcodebuild refuses to overwrite an existing xcresult.

## Install and runtime acceptance

In the folder containing the inner ZIP and checksum, run `shasum -a 256 -c Strimr-macOS15-arm64.zip.sha256`. After it reports OK, extract `Strimr.app`, and copy to your user-only `~/Applications` folder (create it in Finder if needed). This requires no privileged installer or system-directory changes. Check for an existing Strimr.app before replacing it. The bundle enables App Sandbox; settings/cache/downloads live in its user container and account secrets use macOS Keychain. Removing the app does not automatically erase that user data or its Keychain items. This is an ad-hoc signed build, without Developer ID or Apple notarization; Gatekeeper may require an explicit Open / Privacy & Security override after you review the source. Do not globally disable Gatekeeper. Ad-hoc signing cannot provide the provisioned GroupActivities entitlement; use an Apple development/distribution identity and provisioning profile for SharePlay acceptance.

On macOS 15.7.1 / M2 Pro record these results in COMPATIBILITY.md before claiming runtime support:

- Fresh launch and relaunch, sidebar, account setup, Plex Home/PIN, Jellyfin login/discovery, multiple servers, search, library and media detail, settings, accessibility and resizing.
- Plex and Jellyfin direct playback and transcoding; seek, pause/resume, chapters, thumbnails, next episode, queue, audio tracks, delays and fullscreen/PiP.
- SRT, ASS/SSA styling/fonts, PGS/bitmap subtitles, external subtitle download/search and subtitle offsets.
- SDR and HDR10/HLG/Dolby Vision media on a capable display; confirm actual rendering, not just metadata. M2 Pro has no AV1 hardware decoder, so check the software route and performance.
- Stereo and multichannel output, TrueHD/DTS channel fallback, E-AC3/JOC where the OS/output supports it. OS 26 APAC object rendering is unavailable on 15.
- Server resume progress and watched state; offline downloads, offline playback and reconnect progress reconciliation; Trakt/Simkl sync.
- Live TV/guide/DVR, Seerr, profiles/parental controls, deep links, external players, SharePlay with a provisioned build.

Capture exact app commit/ZIP SHA256, OS build, hardware/display/audio route, server versions, codec/sample information, steps, expected/observed behavior, crash logs and unresolved failures. Redact tokens and server credentials before uploading logs.
