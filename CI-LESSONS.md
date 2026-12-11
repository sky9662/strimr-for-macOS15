# CI lessons and evidence

## Initial findings (2026-12-11)

- Upstream workflows use `xcode-27`, which is an upstream runner label. The fork compatibility workflow uses a GitHub macOS runner and explicitly selects `/Applications/Xcode_26.2.app` with SDK 26.2. Assert architecture and SDK; do not rely on the image's default Xcode.
- Target floors were 26.0 for both the macOS app and test host. Test host and Release/Debug floors must move together to 15.0.
- AetherEngine and swift-ass-renderer were branch dependencies. Their resolved revisions are now explicit project requirements; a new upstream commit must not silently change a compatibility build.
- Read versioned SwiftPM manifests: combine-schedulers has a Swift 6.4 default manifest but a Swift 6.1 variant suitable for Xcode 26. Do not downgrade merely because the first manifest looks too new.
- Keep SDK floor, Mach-O minos, app plist minimum, dylib resolution, codesigning, unit tests and physical-machine validation separate. A green compile is not a runtime acceptance result.
- Aether's local HLS listener requires both client and server network sandbox entitlements. Preserve user-selected file access when signing outside Xcode.
- Do not carry restricted GroupActivities entitlement into an unprovisioned ad-hoc build. Preserve upstream entitlements for provisioned builds and state the ad-hoc SharePlay limitation.

## Run ledger

Pending first compatibility workflow run. Record URLs, tested SHA, runner OS/architecture, Xcode/SDK, failures and exact fixes here; never invent passed checks.
