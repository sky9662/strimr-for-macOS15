#!/usr/bin/env python3
"""Apply reviewed source patches only to their exact audited upstream revision."""
import hashlib
import json
import pathlib
import subprocess
import sys

packages = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'build/SourcePackages')
report_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else 'build/dependency-patches.json')
configuration = json.loads(pathlib.Path('patches/dependencies.json').read_text())
records = []


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def blob(path):
    data = path.read_bytes()
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


for spec in configuration['patches']:
    matches = [p for p in (packages / 'checkouts').iterdir() if p.name.casefold() == spec['identity']]
    if len(matches) != 1:
        raise SystemExit('Cannot locate unique checkout: ' + spec['identity'])
    repo = matches[0].resolve()
    revision = run('git', 'rev-parse', 'HEAD', cwd=repo)
    if revision != spec['revision']:
        raise SystemExit('Patch revision mismatch: ' + spec['identity'] + ' ' + revision)
    before = all(blob(repo / p) == v['before_git_blob_sha1'] for p, v in spec['files'].items())
    after = all(blob(repo / p) == v['after_git_blob_sha1'] for p, v in spec['files'].items())
    patch = pathlib.Path(spec['patch']).resolve()
    if before:
        subprocess.run(['git', 'apply', '--check', '--whitespace=error-all', str(patch)], cwd=repo, check=True)
        subprocess.run(['git', 'apply', '--whitespace=error-all', str(patch)], cwd=repo, check=True)
    elif not after:
        raise SystemExit('Unexpected dependency content; refusing a fuzzy patch: ' + spec['identity'])
    for p, v in spec['files'].items():
        if blob(repo / p) != v['after_git_blob_sha1']:
            raise SystemExit('Patched content mismatch: ' + p)
    changed = set(run('git', 'diff', '--name-only', cwd=repo).splitlines())
    if changed != set(spec['files']):
        raise SystemExit('Unexpected modified dependency files: ' + repr(changed))
    records.append({'identity': spec['identity'], 'revision': revision, 'files': spec['files'],
                    'patch': spec['patch'], 'patch_sha256': hashlib.sha256(patch.read_bytes()).hexdigest(),
                    'status': 'applied' if before else 'already applied'})
    print('Verified patch for ' + spec['identity'] + ': ' + spec['patch'])
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(records, indent=2) + '\n')
