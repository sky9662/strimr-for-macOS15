#!/usr/bin/env python3
"""Fail packaging on an incompatible Mach-O or unresolved non-system dylib.

This is a load-command audit, not proof that every imported system symbol or
media route works on macOS 15. Run the real-machine checklist as well.
"""
import json
import pathlib
import plistlib
import re
import subprocess
import sys


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT).strip()


def version(value):
    parts = tuple(int(v) for v in value.split('.'))
    return (parts + (0, 0, 0))[:3]


def audit(app):
    app = pathlib.Path(app).resolve()
    executable_dir = app / 'Contents/MacOS'
    info = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
    errors, records = [], []
    minimum = info.get('LSMinimumSystemVersion')
    if not minimum or version(minimum) != version('15.0'):
        errors.append(f'LSMinimumSystemVersion must be 15.0, got {minimum}')
    binaries = [p for p in sorted(app.rglob('*')) if p.is_file() and not p.is_symlink()
                and 'Mach-O' in run('file', '-b', str(p))]
    main = executable_dir / info['CFBundleExecutable']
    if main not in binaries:
        errors.append('Missing main Mach-O executable')
    main_rpaths = []
    if main in binaries and 'arm64' in run('lipo', '-archs', str(main)).split():
        main_rpaths = re.findall(r'cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset',
                                 run('otool', '-arch', 'arm64', '-l', str(main)))

    def expand(path, binary):
        return pathlib.Path(path.replace('@loader_path', str(binary.parent))
                            .replace('@executable_path', str(executable_dir)))

    for binary in binaries:
        archs = run('lipo', '-archs', str(binary)).split()
        record = {'path': str(binary.relative_to(app)), 'architectures': archs, 'slices': []}
        if 'arm64' not in archs:
            errors.append(f'{binary.name}: no arm64 slice')
        for arch in archs:
            commands = run('otool', '-arch', arch, '-l', str(binary))
            versions = re.findall(r'\bminos ([\d.]+)', commands)
            versions += re.findall(r'cmd LC_VERSION_MIN_MACOSX\s+cmdsize \d+\s+version ([\d.]+)', commands)
            platforms = re.findall(r'\bplatform (\S+)', commands)
            if not versions or any(version(v) > version('15.0') for v in versions):
                errors.append(f'{binary.name}/{arch}: unsupported minimum {versions}')
            if platforms and any(p not in ('1', 'MACOS', 'macos') for p in platforms):
                errors.append(f'{binary.name}/{arch}: non-macOS platform {platforms}')
            rpaths = re.findall(r'cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset', commands)
            # Include weak/reexport/upward loads, excluding the dylib's own LC_ID_DYLIB.
            loads = re.findall(r'cmd LC_(?:LOAD_DYLIB|LOAD_WEAK_DYLIB|REEXPORT_DYLIB|LOAD_UPWARD_DYLIB)\s+cmdsize \d+\s+name (.*?) \(offset', commands)
            resolved = []
            for load in loads:
                if load.startswith(('/System/Library/', '/usr/lib/')):
                    resolved.append({'name': load, 'resolution': 'system: runtime verification required'})
                    continue
                if load.startswith('@rpath/'):
                    suffix = load[len('@rpath/'):]
                    candidates = [expand(r, binary) / suffix for r in rpaths]
                    candidates += [expand(r, main) / suffix for r in main_rpaths]
                elif load.startswith(('@loader_path/', '@executable_path/')):
                    candidates = [expand(load, binary)]
                else:
                    candidates = []
                found = next((p.resolve() for p in candidates if p.exists() and p.resolve().is_relative_to(app)), None)
                if not found:
                    errors.append(f'{binary.name}/{arch}: unresolved or external library {load}')
                elif 'Mach-O' in run('file', '-b', str(found)) and arch not in run('lipo', '-archs', str(found)).split():
                    errors.append(f'{binary.name}/{arch}: {load} lacks matching architecture')
                resolved.append({'name': load, 'resolution': str(found.relative_to(app)) if found else None})
            record['slices'].append({'architecture': arch, 'minimum_os': versions,
                                     'sdk': re.findall(r'\bsdk ([\d.]+)', commands),
                                     'rpaths': rpaths, 'libraries': resolved})
        records.append(record)
    return {'app': app.name, 'minimum_os': minimum, 'binaries': records, 'errors': errors,
            'scope': 'All embedded Mach-O load commands and non-system dylib paths; system symbol/runtime/media validation still required.'}


if __name__ == '__main__':
    report = audit(sys.argv[1])
    print(json.dumps(report, indent=2))
    if report['errors']:
        print('\n'.join(report['errors']), file=sys.stderr)
        sys.exit(1)
