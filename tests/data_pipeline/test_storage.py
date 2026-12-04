from __future__ import annotations

import unittest

from ddos_detection_v2.data.storage import (
    LustreQuota,
    StorageProbeError,
    enforce_minimum_headroom,
    parse_df_available_kib,
    parse_lustre_quota,
)


LFS_OK = """Disk quotas for usr richa.kumari (uid 156800087):
Filesystem kbytes quota limit grace files quota limit grace
/home 80000000 104857600 209715200 - 106221 0 0 -
"""


class StorageProbeTests(unittest.TestCase):
    def test_parses_standard_df_probe_and_lustre_soft_hard_limits(self):
        available = parse_df_available_kib("Avail\n90000000\n")
        quota = parse_lustre_quota(LFS_OK)
        self.assertEqual(available, 90000000)
        self.assertEqual(quota, LustreQuota("/home", 80000000, 104857600, 209715200, "-"))
        enforce_minimum_headroom(available, quota)

    def test_soft_quota_at_limit_fails_minimum_headroom(self):
        quota = parse_lustre_quota(LFS_OK.replace("80000000", "104857600", 1))
        with self.assertRaisesRegex(StorageProbeError, "soft quota is at the limit"):
            enforce_minimum_headroom(120000000, quota)

    def test_soft_quota_exceeded_fails_even_with_active_grace(self):
        quota = parse_lustre_quota(LFS_OK.replace("80000000", "105000000", 1).replace(" - 106221", " 3d 106221"))
        with self.assertRaisesRegex(StorageProbeError, "soft quota is exceeded"):
            enforce_minimum_headroom(120000000, quota)

    def test_expired_soft_quota_grace_fails_closed(self):
        with self.assertRaisesRegex(StorageProbeError, "explicitly expired"):
            parse_lustre_quota(LFS_OK.replace(" - 106221", " 0s 106221"))

    def test_hard_quota_headroom_is_enforced(self):
        hard_limit_output = LFS_OK.replace("80000000 104857600 209715200", "209715200 0 209715200")
        quota = parse_lustre_quota(hard_limit_output)
        with self.assertRaisesRegex(StorageProbeError, "hard quota is exhausted"):
            enforce_minimum_headroom(120000000, quota)

    def test_filesystem_space_and_quota_are_independently_enforced(self):
        quota = parse_lustre_quota(LFS_OK)
        with self.assertRaisesRegex(StorageProbeError, "filesystem has only"):
            enforce_minimum_headroom(1000000, quota)

    def test_unlimited_zero_quota_limits_leave_filesystem_as_applicable_limit(self):
        quota = parse_lustre_quota(LFS_OK.replace("104857600 209715200", "0 0"))
        self.assertIsNone(quota.headroom_kib)
        enforce_minimum_headroom(2000000, quota)

    def test_unrecognized_df_output_fails_closed(self):
        with self.assertRaisesRegex(StorageProbeError, "unrecognized df output"):
            parse_df_available_kib("Filesystem 1024-blocks Used Available\n")

    def test_unrecognized_or_ambiguous_lustre_output_fails_closed(self):
        with self.assertRaisesRegex(StorageProbeError, "unrecognized lfs quota table header"):
            parse_lustre_quota("Filesystem blocks soft hard\n/home 1 2 3\n")
        with self.assertRaisesRegex(StorageProbeError, "expected exactly one /home"):
            parse_lustre_quota(LFS_OK + "/home 80000000 104857600 209715200 - 1 0 0 -\n")

    def test_unknown_grace_value_fails_closed(self):
        with self.assertRaisesRegex(StorageProbeError, "unrecognized Lustre quota grace"):
            parse_lustre_quota(LFS_OK.replace(" - 106221", " someday 106221"))


if __name__ == "__main__":
    unittest.main()
