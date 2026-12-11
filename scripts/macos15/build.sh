#!/bin/bash
set -euo pipefail
mkdir -p build
case "$(uname -m)" in
  arm64|x86_64) ;;
  *) echo 'A macOS Apple toolchain host is required' >&2; exit 1 ;;
esac
sw_vers > build/host-os.txt
uname -m > build/host-architecture.txt
xcodebuild -version | tee build/xcode-version.txt
xcrun --sdk macosx --show-sdk-version | tee build/sdk-version.txt
grep -q '^26\.' build/sdk-version.txt
# Resolve from committed pins. Never silently update an upstream branch.
xcodebuild -resolvePackageDependencies -project Strimr.xcodeproj -scheme Strimr-macOS \
  -clonedSourcePackagesDirPath build/SourcePackages \
  -onlyUsePackageVersionsFromResolvedFile 2>&1 | tee build/resolve.log
python3 scripts/macos15/audit-dependencies.py build/SourcePackages > build/dependency-input-audit.json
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
