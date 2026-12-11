#!/usr/bin/env python3
"""Audit macOS XCFramework inputs, including static archive object versions."""
import json
import pathlib
import plistlib
import re
import subprocess
import sys

root = pathlib.Path(sys.argv[1])
records, errors = [], []
for info_path in sorted(root.rglob('*.xcframework/Info.plist')):
    info = plistlib.loads(info_path.read_bytes())
    for library in info.get('AvailableLibraries', []):
        if library.get('SupportedPlatform') != 'macos':
            continue
        path = info_path.parent / library['LibraryIdentifier'] / library['LibraryPath']
        if path.suffix == '.framework':
            path = path / path.stem
        if not path.exists():
            errors.append(f'Missing binary: {path}')
            continue
        record = {'path': str(path), 'slices': []}
        for arch in library['SupportedArchitectures']:
            # ARM64e is optional and cannot be selected by this ordinary ARM64 build.
            if arch not in ('arm64', 'x86_64'):
                continue
            result = subprocess.check_output(['otool', '-arch', arch, '-l', str(path)], text=True)
            minima = re.findall(r'\bminos ([\d.]+)', result)
            minima += re.findall(r'cmd LC_VERSION_MIN_MACOSX\s+cmdsize \d+\s+version ([\d.]+)', result)
            platforms = re.findall(r'\bplatform (\S+)', result)
            if not minima:
                errors.append(f'{path}/{arch}: no version records')
            for minimum in minima:
                values = tuple(map(int, minimum.split('.')))
                if (values + (0, 0, 0))[:3] > (15, 0, 0):
                    errors.append(f'{path}/{arch}: minimum {minimum} exceeds 15.0')
            if any(p not in ('1', 'MACOS', 'macos') for p in platforms):
                errors.append(f'{path}/{arch}: non-macOS object')
            record['slices'].append({'architecture': arch, 'minimum_os': sorted(set(minima)),
                                     'version_record_count': len(minima),
                                     'sdk': sorted(set(re.findall(r'\bsdk ([\d.]+)', result)))})
        records.append(record)
if not records:
    errors.append('No macOS XCFrameworks found; dependency inspection did not run')
print(json.dumps({'xcframeworks': records, 'errors': sorted(set(errors)),
                  'scope': 'macOS XCFramework inputs and static archive members with load-command version records; assembly without version records is not certified.'}, indent=2))
if errors:
    print('\n'.join(sorted(set(errors))), file=sys.stderr)
    sys.exit(1)
