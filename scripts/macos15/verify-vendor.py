#!/usr/bin/env python3
"""Keep the vendored scheduler implementation and tests identical to upstream."""
import hashlib
import json
import pathlib

root = pathlib.Path('Packages/combine-schedulers')
info = json.loads((root / 'UPSTREAM.json').read_text())
expected = info['files']
actual = {str(p.relative_to(root)) for folder in ['Sources', 'Tests']
          for p in (root / folder).rglob('*') if p.is_file()}
actual |= {'LICENSE', 'UPSTREAM-Package.swift.txt'}
if actual != set(expected):
    raise SystemExit('Vendored upstream file set changed: ' + str(actual ^ set(expected)))
for name, record in expected.items():
    data = (root / name).read_bytes()
    digest = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
    if digest != record['git_blob_sha1']:
        raise SystemExit('Vendored upstream content changed: ' + name)
manifest = (root / 'UPSTREAM-Package.swift.txt').read_text()
manifest = manifest.replace(
    'https://github.com/pointfreeco/xctest-dynamic-overlay", from: "1.13.0"',
    'https://github.com/pointfreeco/swift-issue-reporting", from: "2.1.0"'
).replace('package: "xctest-dynamic-overlay"', 'package: "swift-issue-reporting"')
if (root / 'Package.swift').read_text() != manifest:
    raise SystemExit('Unexpected scheduler manifest modification')
print(f'Verified {len(expected)} unchanged upstream files and the SDK-26 manifest patch.')
