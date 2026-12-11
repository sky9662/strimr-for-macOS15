#!/bin/bash
set -euo pipefail
mode=${1:-all}
case "$mode" in
  all|prepare|release) ;;
  *) echo 'Usage: build.sh [all|prepare|release]' >&2; exit 2 ;;
esac
mkdir -p build
python3 scripts/macos15/verify-vendor.py
case "$(uname -m)" in
  arm64|x86_64) ;;
  *) echo 'A macOS Apple toolchain host is required' >&2; exit 1 ;;
esac
sw_vers > build/host-os.txt
uname -m > build/host-architecture.txt
xcodebuild -version | tee build/xcode-version.txt
xcrun --sdk macosx --show-sdk-version | tee build/sdk-version.txt
grep -q '^26\.' build/sdk-version.txt
# Resolve from committed pins; Xcode may refresh lockfile bookkeeping, but every
# dependency revision and identity must remain exactly the audited set.
if [[ "$mode" != release ]]; then
  cp Strimr.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved build/Package.before.json
  xcodebuild -resolvePackageDependencies -project Strimr.xcodeproj -scheme Strimr-macOS \
    -clonedSourcePackagesDirPath build/SourcePackages \
    -skipPackageUpdates 2>&1 | tee build/resolve.log
fi
python3 - <<'PYLOCK'
import json, pathlib
before = json.loads(pathlib.Path('build/Package.before.json').read_text())
after = json.loads(pathlib.Path('Strimr.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved').read_text())
def pins(lock):
    return {p['identity']: {'revision': p['state']['revision'],
                            'location': p['location'].removesuffix('.git')}
            for p in lock['pins']}
expected, actual = pins(before), pins(after)
changed = {name: {'expected': expected.get(name), 'actual': actual.get(name)}
           for name in expected.keys() | actual.keys() if expected.get(name) != actual.get(name)}
pathlib.Path('build/resolution-audit.json').write_text(json.dumps({'expected': expected, 'actual': actual, 'changed': changed}, indent=2) + '\n')
if changed:
    raise SystemExit('Dependency lock changed; audit and commit it before building: ' + json.dumps(changed))
print(f'Verified {len(actual)} locked dependency revisions; no additions, removals, or updates.')
PYLOCK
if [[ "$mode" != release ]]; then
  python3 scripts/macos15/audit-dependencies.py build/SourcePackages > build/dependency-input-audit.json
fi
python3 scripts/macos15/patch-dependencies.py
if [[ "$mode" == prepare ]]; then
  exit 0
fi
xcodebuild -project Strimr.xcodeproj -scheme Strimr-macOS \
  -configuration Release -destination 'generic/platform=macOS' \
  -derivedDataPath build/DerivedData -clonedSourcePackagesDirPath build/SourcePackages \
  -disableAutomaticPackageResolution -resultBundlePath build/Build.xcresult \
  CODE_SIGNING_ALLOWED=NO CODE_SIGN_IDENTITY= DEVELOPMENT_TEAM= \
  PROVISIONING_PROFILE_SPECIFIER= MACOSX_DEPLOYMENT_TARGET=15.0 \
  ARCHS=arm64 ONLY_ACTIVE_ARCH=YES clean build 2>&1 | tee build/build.log

# A newer project format can carry package traits that older Xcode silently
# ignores. A successful build without them must not become a reduced-feature ZIP.
python3 - <<'PYTRAITS'
import pathlib, re
log = pathlib.Path('build/build.log').read_text()
required = ['DTSXObjectAudio', 'TrueHDObjectAudio', 'DolbyVisionStillReshaping']
missing = [name for name in required if not re.search(r'-D\s*' + name + r'\b', log)]
if missing:
    raise SystemExit('Required AetherEngine traits absent from compiler commands: ' + ', '.join(missing))
print('Verified AetherEngine compiler traits: ' + ', '.join(required))
PYTRAITS
