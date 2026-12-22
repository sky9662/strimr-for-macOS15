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

- Initial commit: `fa7defd72359cb87165713963b29a62b11df0c74`.
- [Push run 48829204931](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48829204931) was cancelled by concurrency when the manual dispatch queued. It never acquired a runner or compiled. Avoid dispatching a duplicate while the push event is still registering.
- [Dispatch 48829258540](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48829258540) queued for ARM64 capacity; superseded by the next push with binary evidence and Release startup smoke check.
- Inspected actual locked dependency binaries (including static archive members), verified Git blobs / Sentry archive checksum and stored detailed evidence in Documentation/macos15-dependency-binaries.json. All observed macOS floors <=15.0. FFmpeg reports SDK 27.2, minimum OS 14.0: do not conflate SDK provenance with deployment floor or assume runtime success.
- Local release-gate tests cover minimum OS, missing ARM64, wrong platform, legacy version commands, system loads, embedded reexports, missing weak dependencies, external Homebrew loads and symlink escape. These validate the audit logic, not macOS execution.
- Compile, tests and final bundle checks remain pending until a runner completes them.

## Runner capacity fallback

The macOS 15 job remained queued without acquiring a runner. Manual dispatch now offers `macos-26`, also a standard ARM64 runner with Xcode 26.2 installed. Keep the default `macos-15` job and report host OS separately. Concurrency groups include runner choice so a fallback run does not cancel the primary run. Do not use paid larger runners as an implicit fallback.

When both ARM64 queues are blocked, `macos-15-intel` can cross-compile the same ARM64 Release with Xcode 26.2. Native tests on that host are x86_64, and the ARM64 startup check must be explicitly skipped and recorded as NOT TESTED. This provides compile/link/package evidence only; retain the ARM64 default run for execution evidence.

## First acquired runner: 48831928252

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48831928252), source `16c92edee451ccfdd431da44c3a55124d9313f7d`: Intel macOS 15.8.3 (24H241), Xcode 26.2 (17C52), Swift 6.2.3, SDK 26.2. Toolchain checks passed. The audit fixture tests failed before compilation because macOS exposes temporary paths through `/var` -> `/private/var`; the mocked command dispatch compared unresolved fixture paths with the audit's resolved paths. Canonicalize the fixture root and add a bundle-symlink regression case. This was a test-harness failure, not an app compile or runtime result.

## Xcode project format failure: 48832490695

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48832490695), source `af9c35a09e46bee529575112b1498b436a8774cc`: all 10 audit fixture tests passed on the macOS host. Xcode failed before resolution: "future Xcode project file format (100)". Use format 77, which the project already declared as its preferred format. Move AetherEngine's optional traits into a local SwiftPM 6.1 adapter package (`Packages/StrimrPlayback`); this makes the feature selection explicit without relying on Xcode 27's project traits field. The adapter reexports the same upstream AetherEngine API and keeps the exact engine revision. Do not simply remove traits while lowering the format. Build logs must show all three required compiler defines before packaging. Cache only pinned package downloads, separately by host architecture, to shorten error iteration; do not cache DerivedData.

## SwiftPM SDK-dependent identity: 48835438075

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48835438075), source `ede86c20c9e088b34bda9de6788e7066335ec39f`: Xcode 26 accepted format 77 and the local adapter, then fetched the 12 locked packages. Resolution failed because combine-schedulers' Swift 6.1 manifest requests `xctest-dynamic-overlay`, while Xcode 27's lockfile used its renamed identity `swift-issue-reporting`. The old URL is a separate compatibility fork (repository ID 1294684045), whose parent is swift-issue-reporting (ID 348731867). The original "same repository" wording was incorrect. Both expose the exact audited commit b23bb449 and tree b133a34795e67a03640a221a9020f6f3aa500edd; a real Git fetch of that SHA through the old URL succeeded. Keep revision `b23bb4493c439d3e05152bc167014235ba3d47fc` (2.1.2) and use the SDK-26 identity/URL in the lockfile. Permit Xcode to refresh lockfile metadata with `-skipPackageUpdates`, then compare the entire dependency identity/revision/location set against the committed snapshot and fail on any addition, removal or source change. Do not blindly allow upgrades. Commit the refreshed lockfile from diagnostics after successful resolution. Package downloads were cached successfully; compatible cache prefixes can reuse the same Git objects after lockfile metadata changes.

[ARM64 run 48832492654](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48832492654) failed after 15 minutes with "The job was not acquired by Runner of type hosted even after multiple attempts". Its job was cancelled without executing any steps. This is runner capacity failure, not a source compile result.

The compatibility fork does not have the parent's `2.1.2` tag (its published semver tags stop at 1.13.1). A lockfile identity rename with `version: 2.1.2` is insufficient. Add an explicit root revision constraint for the legacy URL and record it as a revision pin. This preserves the exact reviewed source, including the Swift 6.2 fix, instead of accepting the fork's older version-selected implementation. Verify resolution in CI. When migrating the compiler to Swift 6.4+, reevaluate/remove this legacy constraint as combine-schedulers then switches to the canonical repository identity; avoid loading duplicate IssueReporting modules.

Upload failure logs and the resolved file before compressing multi-gigabyte package caches, so resolver/compiler errors can be inspected while cache upload finishes. Keep full tests/xcresults and final signing reports in the final diagnostics artifact.

Use a standard ad-hoc signature for the unprovisioned ZIP, without introducing hardened-runtime Team-ID library validation between code objects with no Team ID. Sandbox and network/file entitlements remain; upstream provisioned builds keep their hardened-runtime settings. Capture verbose signature details and verify the final bundle.

## Revision gate caught the incorrect legacy version: 48838031253

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48838031253), source `9cce5b8539e1946dacce055f0ada0eba21d0467c`: the resolver selected legacy version 1.13.1 (`d9308ad6`) in place of the reviewed source (`b23bb449`). The full-lock comparison rejected it before compiling the app. The original rename-only change was insufficient; the root revision override in `f0ae34b` makes the intended source constraint explicit, and its CI still needs verification.

Measured full SourcePackages cache: 2,395 MB compressed; restore/download/extract took approximately 3m43s and re-save about 2m35s, while the first fresh dependency resolution took about 3m42s. Broad caching was slower for these binary-heavy repositories. Remove the full SourcePackages cache; keep immediate failure diagnostics and frozen revisions. Reassess targeted caching only with measured evidence, and never cache DerivedData as proof that a clean SDK-26 build works.

## Unadvertised revision and final manifest compatibility fix: 48840348203

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48840348203), source `5462c7c`: SwiftPM reported "could not find the commit b23bb449..." in the compatibility fork, even though a direct `git fetch URL SHA` worked. Git object availability through explicit fetch is not proof that SwiftPM can locate an unadvertised revision from its repository clone.

Use a local `Packages/combine-schedulers` package with upstream 1.2.2 Sources, Tests and MIT license byte-for-byte unchanged. Its Package.swift starts from upstream's Swift 6.1 manifest and changes only the IssueReporting URL/identity and corresponding version floor to the canonical 2.1.x dependency already used by upstream's Swift 6.4 manifest. Keep the original IssueReporting 2.1.2 / b23bb449 remote pin. This avoids the compatibility fork and preserves both libraries' actual implementations. UPSTREAM.json records Git blob hashes; verify-vendor.py rejects source/test/license changes or additional manifest edits. Remove the failed legacy root override. The Xcode root now selects the local CombineSchedulers product, overriding the renderer's transitive URL edge by matching package identity. CI must verify the resulting graph before compilation.

## First ARM64 source compilation: 48842380338

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48842380338), source `14b26c847ef15e37c9bc1459bc75158238b070f7`: local scheduler override succeeded; all 20 upstream vendor files and 11 remote revision/location pins matched. Input XCFramework audit completed. Xcode compiled for `arm64-apple-macos15.0` against MacOSX26.2.sdk and emitted all three required AetherEngine trait defines.

The single reported compiler error was SoftwarePlaybackHost+AudioProducer.swift:220: Swift 6.2 considered the detached DTS:X probe closure a non-Sendable transfer because the caller later resets the same decoder. Preserve the original sequential ownership (one worker, await task.value, then cancellation check/reset/producer handoff) with a private, narrowly scoped unchecked-Sendable reference and an explicitly Sendable closure. Do not globally declare the mutable decoder Sendable and do not disable DTSXObjectAudio or concurrency diagnostics. The reviewed patch and exact before/after Git blob hashes are tracked under patches/ and applied only to engine revision 1ea94973. A patch receipt is uploaded with diagnostics. This path requires OS 26; macOS 15 still uses the channel fallback. Compilation of the patch and runtime behavior remain to be verified.

## First native ARM64 app diagnostics: 48846269292, attempt 2

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48846269292), source `f446e20a43ba270c01d39ff327665eb68c899cbf`, acquired the standard ARM64 macOS 15 runner. Vendor verification, all 11 remote pins and dependency binary audit passed. The reviewed DTS:X handoff compiled with all three original engine traits; compilation reached the app.

Swift 6.2 reported five app errors: two oversized PlayerView modifier expressions, ambiguous optional async callbacks in MediaQuickActions / ServerDetailView, and the default-main-actor CGImage alpha helper called by background artwork encoding. Split the view into bounded AnyView modifier groups without changing their order or callbacks; replace conditional closure inference with explicit callback types and branches; mark the read-only CGImage helper nonisolated. Background image compression stays off the UI actor. Exclude the hash-verified scheduler vendor tree from automatic formatting.

These changes still require a new real compile; no successful app build, test suite, packaged artifact or physical-machine acceptance is asserted here.

## First successful Release ARM64 compile: 48853589184

[Run](https://github.com/sky9662/strimr-for-macOS15/actions/runs/48853589184), source `55b592c432edb3869ec1a186a0c3daec6e85c95e`: the standard Intel macOS 15 host successfully cross-compiled the Release ARM64 app. The build step (including resolution, input audit and controlled patching) took 21m42s, 19:09:53–19:31:35 UTC. This verifies the five app diagnostic fixes and required trait gate. The existing host suite is still in progress; packaging/signing and ARM64 execution are not yet validated. Both standard ARM64 runner choices failed acquisition on attempt 2 due to capacity and were retried; do not label those queue failures compiler failures.

The Release passed, but Debug host-test compilation stopped at `AggregationServiceTests.swift:36`: Swift 6.2 inferred a nonoptional generic service from the conditional closure and rejected `nil`. Annotate the existing eligibility closure `(Target) -> Target?`; keep its eligible/ineligible inputs and every assertion unchanged. No test case ran in this attempt, and no package/signature result exists yet. The test build step ran 7m31s. This is a test-source compiler compatibility fix, not a relaxed production or test expectation.

Run existing host tests after dependency preparation and before Release optimization: one test-only inference failure otherwise wastes a 21m42s successful Release. `build.sh prepare` resolves, checks the frozen map, audits inputs and applies the verified patch; `build.sh release` rechecks the map/patch and performs the original clean ARM64 Release. Default local `build.sh` still performs both. Do not omit tests or reuse an unverified app to shorten iteration. The GitHub connector artifact-download route successfully materialized the failed run's diagnostics when direct gh/Azure download returned HTTP 403; use that path for delivery if needed.

## Host tests executed: 48860958408

Source `d95da797adab45c1abc4a1a9b5e5edcbd661b4d6`, Intel macOS 15: prepare/pin/input/patch gates passed, all app and test sources compiled. Swift Testing executed 1,435 tests in 189 suites in 21.520 seconds. Only the LiveTV visible-window case failed, reporting 168 issues across its two negated assertions at 84 positions. The xcresult console says `!((window ...).contains(...) -> <not evaluated>) -> ()`; the positive range assertions pass and the production range formula is unchanged. Evaluate the two existing predicates as Bool locals and assert false, avoiding the Swift 6.2 macro's negated-member-call expansion while preserving every sample and expectation. Validate in the next full host run; do not change guide geometry or skip the case.

The default xcodebuild log only names failed cases. The actual assertion text is in the xcresult (Zstandard data records); read that evidence before editing production logic. CI now exports xcresulttool's JSON test summary alongside the full result bundle for easier diagnosis.

## Full host suite passed: 51032500469 (2026-12-22)

Source `450bb8cc10ec9a8110c07b5bbe20f87048684d19`, standard Intel macOS 15 runner: all existing host tests passed after the two Bool predicates were evaluated before their assertions. The test build/execution step took 10m39s (10:24:49–10:35:28 UTC); The JSON summary was present and confirms 1,435 passing definitions / 1,577 expanded executions, with 0 failures and 0 skipped. The production guide math and every original position/expectation are retained. The run has entered clean ARM64 Release; package/signature/ARM64 startup results are still pending. Native macOS 15 and 26 acquisition failed again without steps and was retried.

## Packaged release verified: 51032500469

The complete Intel fallback run passed. Clean ARM64 Release took 18m44s (10:35:34–10:54:18 UTC), followed by successful audit/sign/package at 10:54:34. All three engine trait defines remain in the actual compiler commands. Final bundle has 11 Mach-O files: app, nine FFmpeg frameworks and a dynamically embedded Sentry framework. All floors are <=15.0 and all 39 non-system load references resolve in the bundle. The final Sentry dynamic framework is min11.0/SDK26.2; do not substitute the separately inspected static input's SDK15.5 for the final artifact's provenance.

Deep strict signature verification passed with `Signature=adhoc`; read-back entitlements exactly equal the intended plist, including App Sandbox=true. The downloaded Actions wrapper digests and inner ZIP checksum matched; independent portable inspection confirmed all 11 Mach-O files, floors/platforms, source commit and signature-command presence. Archive SHA256 is in Documentation/Strimr-macOS15-arm64.zip.sha256; complete receipts are in Documentation/macos15-release-verification.json and macos15-final-macho-audit.json.

This green run deliberately skipped ARM64 startup because its host was Intel and wrote the NOT TESTED receipt. Native runner capacity is an infrastructure limitation, not successful ARM64 execution. Do not convert the x86_64 host test result, sign/audit result, or generated ZIP into an M2 Pro / macOS 15.7.1 runtime claim. Later docs-only commits use [skip ci] and retain the packaged app's exact tested source SHA.

## Native ARM64 run passed: 51032506193

The standard macOS 26 runner finally acquired a host and completed the same source `450bb8c`: ARM64 host macOS 26.7.3 (25G342), Xcode 26.2 / SDK 26.2, ARM64 output min15.0. All 1,435 definitions / 1,577 expanded executions passed; traits, final 11-file audit, ad-hoc signature and exact Sandbox entitlements passed. The signed Release process survived 12 seconds with no early exit and an empty captured launch log. The separate archive SHA256 is `036fef7ce458440b9c5a4f94db644d30533ef22349dfeb12a90917f33d605b21`; its native receipt is committed separately so it is not confused with the Intel-built package.

This adds actual ARM64 startup evidence on macOS 26.7.3, not macOS 15.7.1 / M2 Pro or full playback evidence. Keep source revision, archive checksum, build host, test architecture, startup host and physical acceptance as distinct facts. The original verified Intel-host artifact and checksum remain available unchanged.
