#!/usr/bin/env python3
"""Check the signed Release process survives startup; does not assert UI/playback."""
import json
import pathlib
import platform
import subprocess
import time

app = pathlib.Path('build/DerivedData/Build/Products/Release/Strimr.app').resolve()
report = {'os': subprocess.check_output(['sw_vers'], text=True).strip(),
          'architecture': platform.machine(), 'duration_seconds': 12,
          'scope': 'Signed Release process startup only; no UI, server, media or M2 Pro validation.'}
with open('build/launch-smoke.log', 'w') as log:
    process = subprocess.Popen([str(app / 'Contents/MacOS/Strimr')], stdout=log, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + report['duration_seconds']
        while time.monotonic() < deadline and process.poll() is None:
            time.sleep(0.5)
        report['survived_startup'] = process.poll() is None
        report['early_exit_code'] = process.poll()
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
pathlib.Path('build/launch-smoke.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
if not report['survived_startup']:
    raise SystemExit('Release process exited during startup; inspect launch-smoke.log and crash report.')
