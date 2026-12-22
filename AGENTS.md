# macOS 15 compatibility maintenance

- Work on `feature/macos15-compatibility`; never push compatibility changes to `main` without an explicit merge request.
- Upstream baseline: wunax/strimr `bf4e2b1c15bab92694d1fb4a4566dc1e3d087ae9`. Fork: sky9662/strimr-for-macOS15.
- Keep the native macOS app and test host deployment targets at 15.0. Keep iOS/tvOS behavior intact.
- Prefer local availability guards and native fallbacks. Preserve AetherEngine, providers, downloads, subtitles, HDR, progress and trackers. Do not remove features to obtain a green build.
- Use Xcode 26.2 (Swift 6.2.3 / macOS 26.2 SDK) and ARM64 output. Intel cross-compilation is an optional capacity fallback; distinguish x86_64 host tests from ARM64 Release execution. SDK version and deployment target are different requirements.
- Keep Package.resolved committed. Engine (in Packages/StrimrPlayback/Package.swift) and ASS renderer use explicit revisions so upstream `main` cannot drift during compatibility work. Review every dependency update, including alternate versioned manifests and Mach-O slices.
- Never lower prebuilt binary load commands to hide an incompatible binary. Rebuild from source or select a compatible release and explain any feature impact.
- Packages/combine-schedulers preserves upstream 1.2.2 Sources, Tests, and MIT license; only its Swift 6.1 manifest switches IssueReporting to the canonical URL used by its Swift 6.4 manifest. Run verify-vendor.py. Never edit vendored implementation files without an explicit upstream update and hash review. External lockfile pins remain frozen.
- Preserve project format 77 for Xcode 26; the local StrimrPlayback adapter selects the original engine traits via SwiftPM 6.1. Verify all required trait defines in compiler commands.
- Reviewed dependency source patches live in patches/dependencies.json. The applier verifies exact upstream HEAD and before/after Git blob hashes; changing an engine revision requires reviewing the patch and its ownership invariant again. Do not disable concurrency checking or drop audio traits.
- Run `scripts/macos15/build.sh` and `scripts/macos15/package.sh` on an Apple Silicon Mac; CI also runs existing tests. Keep logs, xcresults, Mach-O audit, signing verification, and checksum.
- The downloadable app must keep App Sandbox enabled, with its documented network and user-selected-file permissions. Verify entitlements read back from the signed app. Do not remove sandboxing to fix startup. Do not add a privileged installer, helper, LaunchDaemon or system extension to this distribution.
- Preserve upstream signing entitlements for properly provisioned builds. The separate ad-hoc package cannot grant restricted SharePlay entitlement; document this distribution limitation.
- Update BUILD-RUNBOOK.md, COMPATIBILITY.md and CI-LESSONS.md when build behavior or dependencies change.
- Never describe compilation, CI tests, load-command checks, or ad-hoc signing as successful macOS 15.7.1 / M2 Pro runtime validation. Record hardware, OS, media, provider and observed behavior for actual tests.
