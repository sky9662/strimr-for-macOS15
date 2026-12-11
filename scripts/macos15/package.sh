#!/bin/bash
set -euo pipefail
app=build/DerivedData/Build/Products/Release/Strimr.app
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
codesign --force --sign - --timestamp=none --options runtime \
  --entitlements scripts/macos15/adhoc.entitlements "$app"
codesign --verify --deep --strict --verbose=2 "$app" 2>&1 | tee build/codesign-verify.log
codesign -d --entitlements :- "$app" > build/signed-entitlements.plist 2> build/codesign-details.txt
python3 scripts/macos15/audit-bundle.py "$app" > build/macho-audit.json
ditto -c -k --sequesterRsrc --keepParent "$app" build/Strimr-macOS15-arm64.zip
(cd build && shasum -a 256 Strimr-macOS15-arm64.zip > Strimr-macOS15-arm64.zip.sha256)
