# =============================================================================
# HYDRA-UMC-BRIDGE-CNC - tests/test_config_access_limits.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Limits and failures of the configuration access helpers, with the operating system mocked so they run the same on every platform and account."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hydra_umc_bridge_cnc import config_access
from hydra_umc_bridge_cnc.config_access import check_access, diagnose_access, ensure_directory, migrate_legacy_config


class DiagnoseLimitsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.file = self.base / "bridge-cnc.toml"
        self.file.write_text("a = 1\n", encoding="utf-8")

    def test_a_directory_that_cannot_be_entered_is_named_with_its_mode_and_owner(self):
        with mock.patch.object(config_access.os, "access", return_value=False):
            message = diagnose_access(str(self.file))
        self.assertIn("cannot be entered", message)
        self.assertIn("owner uid", message)
        self.assertIn("group gid", message)

    def test_a_directory_that_cannot_be_checked_counts_as_not_entered(self):
        with mock.patch.object(config_access.os, "access", side_effect=OSError("denied")):
            message = diagnose_access(str(self.file))
        self.assertIn("cannot be entered", message)

    def test_a_directory_that_cannot_be_inspected_says_so(self):
        def fake_stat(path, *args, **kwargs):
            raise OSError("gone")

        # every directory "exists" and cannot be entered, but none can be described: no real stat or permission is involved
        with (
            mock.patch.object(config_access.os, "access", return_value=False),
            mock.patch.object(Path, "exists", return_value=True),
            mock.patch.object(Path, "stat", fake_stat),
        ):
            message = diagnose_access(str(self.file))
        self.assertIn("it cannot be inspected", message)

    def test_a_file_that_cannot_be_read_is_named_with_its_mode(self):
        def access(path, mode):
            return mode != os.R_OK

        with mock.patch.object(config_access.os, "access", side_effect=access):
            message = diagnose_access(str(self.file))
        self.assertIn("cannot be read by this account", message)
        self.assertIn("owner uid", message)

    def test_a_readable_file_gives_an_empty_diagnosis(self):
        self.assertEqual(diagnose_access(str(self.file)), "")

    def test_a_missing_file_in_a_missing_directory_is_a_missing_file_not_a_permission(self):
        message = diagnose_access(str(self.base / "absent" / "deeper" / "bridge-cnc.toml"))
        self.assertIn("does not exist", message)
        self.assertNotIn("cannot be entered", message)


class GroupLimitsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_the_migrated_file_is_handed_to_the_group_of_the_service_when_one_is_given(self):
        legacy = self.base / "old.toml"
        legacy.write_text("a = 1\n", encoding="utf-8")
        target = self.base / "new" / "bridge-cnc.toml"
        with mock.patch.object(config_access.shutil, "chown") as chown:
            self.assertEqual(migrate_legacy_config(str(legacy), str(target), group="svc"), "migrated")
        chown.assert_called_once_with(target, user="root", group="svc")

    def test_a_legacy_path_that_is_a_directory_is_nothing_to_migrate(self):
        legacy = self.base / "old"
        legacy.mkdir()
        target = self.base / "new" / "bridge-cnc.toml"
        self.assertEqual(migrate_legacy_config(str(legacy), str(target)), "none")
        self.assertFalse(target.parent.exists())

    def test_the_directory_of_the_service_is_handed_to_the_group_when_one_is_given(self):
        directory = self.base / "hydra-umc-bridge-cnc"
        with mock.patch.object(config_access.shutil, "chown") as chown:
            self.assertEqual(ensure_directory(str(directory), group="svc"), "ready")
        chown.assert_called_once_with(directory, user="root", group="svc")

    def test_a_group_that_the_system_knows_exists(self):
        fake = mock.Mock()
        fake.getgrnam.return_value = object()
        with mock.patch.dict("sys.modules", {"grp": fake}):
            self.assertTrue(config_access.group_exists("svc"))
        fake.getgrnam.assert_called_once_with("svc")

    def test_a_group_the_system_does_not_know_does_not_exist(self):
        fake = mock.Mock()
        fake.getgrnam.side_effect = KeyError("svc")
        with mock.patch.dict("sys.modules", {"grp": fake}):
            self.assertFalse(config_access.group_exists("svc"))

    def test_a_system_without_the_group_module_has_no_group(self):
        with mock.patch.dict("sys.modules", {"grp": None}):
            self.assertFalse(config_access.group_exists("svc"))


class CheckAccessLimitsTests(unittest.TestCase):
    def test_a_failure_with_no_permission_cause_reports_the_error_type(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "bridge-cnc.toml")
            Path(path).write_text("a = 1\n", encoding="utf-8")
            with mock.patch("builtins.open", side_effect=OSError("disk fault")):
                code, message = check_access(path)
        self.assertEqual(code, 2)
        self.assertIn("OSError: disk fault", message)

    def test_a_directory_in_place_of_the_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            code, message = check_access(folder)
        self.assertEqual(code, 2)
        self.assertIn("cannot read the configuration file", message)


if __name__ == "__main__":
    unittest.main()
