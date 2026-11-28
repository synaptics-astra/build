#!/usr/bin/env python3
"""Checks for capture accounting and refusal of stale build inputs."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import configure
import coverage


class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_config_round_trip(self):
        path = self.root / "config"
        values = {"ENABLED": "y", "MODULE": "m", "DISABLED": "n", "KEYS": '""'}
        configure.write_config(path, values)
        self.assertEqual(configure.read_config(path), values)

    def test_driver_requests_are_scoped_to_synaptics(self):
        own = self.root / "drivers/synaptics"
        other = self.root / "drivers/unrelated"
        own.mkdir(parents=True)
        other.mkdir(parents=True)
        (own / "Kconfig").write_text('config OWN_DRIVER\n\ttristate "Driver"\n'
                                    'config OWN_SUPPORT\n\tbool "Support"\n'
                                    'choice\nconfig VARIANT_A\n\tbool "A"\n'
                                    'config VARIANT_B\n\tbool "B"\nendchoice\n')
        (other / "Kconfig").write_text('config OTHER_DRIVER\n\ttristate "Other"\n')
        self.assertEqual(configure.synaptics_requests(self.root),
                         {"OWN_DRIVER": "m", "OWN_SUPPORT": "y"})

    def test_compile_paths_and_escaping(self):
        path = self.root / "spec"
        path.write_text("version;108\n"
                        "compile;/tmp/work;/usr/bin/gcc;out.o;src%3Bname.c;-DFOO\n"
                        "link;ignored\n")
        self.assertEqual(coverage.captured_sources(path), {Path("/tmp/work/src;name.c")})
        self.assertEqual(coverage.compile_records(path),
                         [(Path("/tmp/work/src;name.c"), Path("/tmp/work/out.o"))])

    def test_bad_compile_record_fails(self):
        path = self.root / "spec"
        path.write_text("compile;truncated\n")
        with self.assertRaises(ValueError):
            coverage.captured_sources(path)

    def setup_capture(self):
        kernel = self.root / "kernel with spaces"
        drivers = kernel / "drivers/synaptics"
        drivers.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(kernel)], check=True)
        (drivers / "Kconfig").write_text("")
        (drivers / "captured.c").write_text("")
        (drivers / "missing.c").write_text("")
        profile = self.root / "profile"
        build = profile / "build"
        (build / "scripts/kconfig").mkdir(parents=True)
        (build / "scripts/kconfig/conf.o").write_text("host object")
        config = build / ".config"
        config.write_text("CONFIG_MODULES=y\n")
        (profile / "manifest.json").write_text(json.dumps({
            "kernel": str(kernel), "cross_compile": "",
            "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
        }))
        injector = self.root / "mock-kwinject"
        injector.write_text('#!/bin/sh\nprintf "version;108\\ncompile;%s;/usr/bin/gcc;out.o;drivers/synaptics/captured.c;-DTEST\\n" "$6" > "$3"\nexit 7\n')
        injector.chmod(0o755)
        env = dict(os.environ, KWINJECT=str(injector), JOBS="2")
        return profile, build, env

    def capture(self, profile, env):
        return subprocess.run(["dash", str(Path(__file__).with_name("capture.sh")),
                               str(profile), "drivers/synaptics/"], env=env,
                              capture_output=True, text=True)

    def test_failed_capture_retains_status_and_partial_inventory(self):
        profile, _, env = self.setup_capture()
        result = self.capture(profile, env)
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual((profile / "build.exit").read_text().strip(), "7")
        summary = json.loads((profile / "coverage/summary.json").read_text())
        self.assertEqual(summary["captured"], 1)
        self.assertEqual(summary["not_captured"], 1)
        self.assertEqual(summary["native_object_present"], 0)
        self.assertEqual(json.loads((profile / "capture.json").read_text())["exit_status"], 7)
        self.assertEqual(self.capture(profile, env).returncode, 2)

    def test_target_objects_refused(self):
        profile, build, env = self.setup_capture()
        (build / "driver.o").write_text("stale")
        self.assertEqual(self.capture(profile, env).returncode, 2)
        self.assertFalse((profile / "kwinject.out").exists())

    def test_config_mutation_refused(self):
        profile, build, env = self.setup_capture()
        (build / ".config").write_text("CONFIG_MODULES=n\n")
        self.assertNotEqual(self.capture(profile, env).returncode, 0)
        self.assertFalse((profile / "kwinject.out").exists())


if __name__ == "__main__":
    unittest.main()
