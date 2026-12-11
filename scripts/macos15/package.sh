#!/bin/bash
set -euo pipefail
app=build/DerivedData/Build/Products/Release/Strimr.app
mkdir -p "$app/Contents/Resources/ThirdPartyLicenses"
cp Packages/combine-schedulers/LICENSE "$app/Contents/Resources/ThirdPartyLicenses/combine-schedulers-LICENSE"
# Embed provenance before signing, so the downloaded bundle identifies its source.
python3 - "$app" <<'PYINFO'
import datetime, json, pathlib, subprocess, sys
app = pathlib.Path(sys.argv[1])
def run(*args): return subprocess.check_output(args, text=True).strip()
metadata = {'commit': run('git', 'rev-parse', 'HEAD'),
            'source_repository': 'https://github.com/sky9662/strimr-for-macOS15',
            'dependency_patches': json.loads(pathlib.Path('build/dependency-patches.json').read_text()),
            'built_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'xcode': run('xcodebuild', '-version'),
            'sdk': run('xcrun', '--sdk', 'macosx', '--show-sdk-version'),
            'host_os': run('sw_vers'), 'host_architecture': run('uname', '-m'),
            'target_architecture': 'arm64', 'minimum_os': '15.0',
            'runtime_acceptance': 'macOS 15.7.1 / M2 Pro NOT TESTED'}
(app / 'Contents/Resources/macos15-build.json').write_text(json.dumps(metadata, indent=2) + '\n')
pathlib.Path('build/build-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
PYINFO
python3 scripts/macos15/audit-bundle.py "$app" > build/macho-audit.json
# Sign nested code inside-out. Do not use --deep as a substitute for signing it.
while IFS= read -r -d '' binary; do
  if file -b "$binary" | grep -q 'Mach-O'; then
    codesign --force --sign - --timestamp=none "$binary"
  fi
done < <(find "$app/Contents" -type f -print0)
while IFS= read -r -d '' bundle; do
  codesign --force --sign - --timestamp=none "$bundle"
done < <(find "$app/Contents" -depth -type d \( -name '*.framework' -o -name '*.xpc' -o -name '*.appex' \) -print0)
# Keep sandbox, outgoing/incoming networking (Aether's local HLS server), and
# user-selected file access. GroupActivities is a restricted entitlement that
# cannot be provisioned by an ad-hoc identity; document this limitation.
# Use a standard ad-hoc signature here. Team-ID-based hardened library validation
# cannot establish trust between ad-hoc-signed codec frameworks and the host.
# Provisioned builds retain the upstream hardened-runtime project settings.
codesign --force --sign - --timestamp=none \
  --entitlements scripts/macos15/adhoc.entitlements "$app"
codesign --verify --deep --strict --verbose=2 "$app" 2>&1 | tee build/codesign-verify.log
codesign -d --verbose=4 --entitlements :- "$app" > build/signed-entitlements.plist 2> build/codesign-details.txt
python3 scripts/macos15/audit-bundle.py "$app" > build/macho-audit.json
ditto -c -k --sequesterRsrc --keepParent "$app" build/Strimr-macOS15-arm64.zip
(cd build && shasum -a 256 Strimr-macOS15-arm64.zip > Strimr-macOS15-arm64.zip.sha256)
