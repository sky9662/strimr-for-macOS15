#!/usr/bin/env python3
"""Portable negative checks for the release's load-command gate."""
import importlib.util
import pathlib
import plistlib
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('bundle_audit', pathlib.Path(__file__).with_name('audit-bundle.py'))
audit_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)

# Representative otool -l records, including a weak/reexport load and an rpath.
VERSION = '''Load command 9
      cmd LC_BUILD_VERSION
  cmdsize 32
 platform 1
    minos 15.0
      sdk 26.2
   ntools 1
'''
RPATH = '''Load command 10
          cmd LC_RPATH
      cmdsize 48
         path @executable_path/../Frameworks (offset 12)
'''


def library(path, command='LOAD_DYLIB'):
    return f'''Load command 11
          cmd LC_{command}
      cmdsize 120
         name {path} (offset 24)
   time stamp 2 Thu Jan  1 00:00:02 1970
'''


class BundleAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # macOS temporary directories may be exposed through /var -> /private/var.
        self.app = pathlib.Path(self.temp.name).resolve() / 'Strimr.app'
        self.main = self.app / 'Contents/MacOS/Strimr'
        self.main.parent.mkdir(parents=True)
        self.main.touch()
        (self.app / 'Contents/Info.plist').write_bytes(plistlib.dumps({
            'CFBundleExecutable': 'Strimr', 'LSMinimumSystemVersion': '15.0'}))
        self.loads = VERSION + RPATH
        self.architectures = 'arm64'

    def run_tool(self, *args):
        if args[0] == 'file':
            return 'Mach-O 64-bit executable arm64' if pathlib.Path(args[-1]).name != 'Info.plist' else 'XML'
        if args[0] == 'lipo':
            return self.architectures
        if args[0] == 'otool':
            return self.loads if pathlib.Path(args[-1]) == self.main else VERSION
        raise AssertionError(args)

    def result(self):
        with patch.object(audit_module, 'run', self.run_tool):
            return audit_module.audit(self.app)

    def test_bundle_reached_through_symlink(self):
        alias = self.app.parent / 'Alias.app'
        alias.symlink_to(self.app, target_is_directory=True)
        with patch.object(audit_module, 'run', self.run_tool):
            self.assertEqual(audit_module.audit(alias)['errors'], [])

    def test_supported_binary_and_system_framework(self):
        self.loads += library('/System/Library/Frameworks/AVFoundation.framework/Versions/A/AVFoundation')
        self.assertEqual(self.result()['errors'], [])

    def test_rejects_newer_binary_even_if_app_plist_says_15(self):
        self.loads = self.loads.replace('minos 15.0', 'minos 26.0')
        self.assertTrue(any('unsupported minimum' in e for e in self.result()['errors']))

    def test_rejects_missing_arm64(self):
        self.architectures = 'x86_64'
        self.assertTrue(any('no arm64' in e for e in self.result()['errors']))

    def test_accepts_legacy_macos_version_record(self):
        self.loads = '''Load command 9
      cmd LC_VERSION_MIN_MACOSX
  cmdsize 16
  version 14.0
      sdk 15.5
''' + RPATH
        self.assertEqual(self.result()['errors'], [])

    def test_rejects_ios_binary(self):
        self.loads = self.loads.replace('platform 1', 'platform 2')
        self.assertTrue(any('non-macOS' in e for e in self.result()['errors']))

    def test_rejects_build_machine_library(self):
        self.loads += library('/opt/homebrew/lib/libass.dylib')
        self.assertTrue(any('external library' in e for e in self.result()['errors']))

    def test_rejects_missing_weak_dependency(self):
        self.loads += library('@rpath/Missing.framework/Missing', 'LOAD_WEAK_DYLIB')
        self.assertTrue(any('Missing.framework' in e for e in self.result()['errors']))

    def test_resolves_reexport_in_bundle(self):
        binary = self.app / 'Contents/Frameworks/Codec.framework/Versions/A/Codec'
        binary.parent.mkdir(parents=True)
        binary.touch()
        self.loads += library('@rpath/Codec.framework/Versions/A/Codec', 'REEXPORT_DYLIB')
        self.assertEqual(self.result()['errors'], [])

    def test_rejects_rpath_symlink_escape(self):
        frameworks = self.app / 'Contents/Frameworks'
        frameworks.mkdir()
        outside = pathlib.Path(self.temp.name) / 'external.dylib'
        outside.touch()
        (frameworks / 'external.dylib').symlink_to(outside)
        self.loads += library('@rpath/external.dylib')
        self.assertTrue(any('external library' in e for e in self.result()['errors']))


if __name__ == '__main__':
    unittest.main()
