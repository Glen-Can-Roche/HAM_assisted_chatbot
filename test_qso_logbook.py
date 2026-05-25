import json
import os
import tempfile
import unittest

from qso_logbook import (
    add_exchange_entry,
    add_qso_entry,
    export_logbook,
    filter_qso_entries,
    import_logbook,
    list_qso_entries,
)


class TestQSOLogbook(unittest.TestCase):
    def test_add_qso_entry_persists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "qso.json")
            entry = add_qso_entry(
                callsign="vu2xyz",
                band="40m",
                mode="SSB",
                signal_report="59",
                notes="Evening net",
                path=path,
            )

            self.assertEqual(entry["callsign"], "VU2XYZ")
            self.assertTrue(os.path.exists(path))

            with open(path, "r", encoding="utf-8") as file:
                payload = json.load(file)

            self.assertEqual(len(payload), 1)
            self.assertEqual(payload[0]["band"], "40m")

    def test_add_exchange_entry(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "qso.json")
            add_exchange_entry("hello", "73", path=path)
            entries = list_qso_entries(path=path)

            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["mode"], "chat")
            self.assertIn("You: hello", entries[0]["notes"])

    def test_export_and_import_logbook(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = os.path.join(tmpdir, "source.json")
            backup = os.path.join(tmpdir, "backup.json")
            target = os.path.join(tmpdir, "target.json")

            add_qso_entry("VU2AAA", "20m", "SSB", "59", "DX", path=source)
            add_qso_entry("VU2BBB", "40m", "CW", "579", "Night", path=source)

            count = export_logbook(backup, path=source)
            self.assertEqual(count, 2)

            imported = import_logbook(backup, path=target, merge=False)
            self.assertEqual(imported, 2)
            self.assertEqual(len(list_qso_entries(path=target)), 2)

    def test_filter_qso_entries(self):
        entries = [
            {
                "utc_time": "2026-04-22T10:20:00Z",
                "callsign": "VU2AAA",
                "band": "20m",
                "mode": "SSB",
                "signal_report": "59",
                "notes": "morning",
            },
            {
                "utc_time": "2026-04-23T19:00:00Z",
                "callsign": "K1XYZ",
                "band": "40m",
                "mode": "CW",
                "signal_report": "579",
                "notes": "evening",
            },
        ]

        by_callsign = filter_qso_entries(entries, callsign="vu2")
        self.assertEqual(len(by_callsign), 1)
        self.assertEqual(by_callsign[0]["callsign"], "VU2AAA")

        by_band = filter_qso_entries(entries, band="40")
        self.assertEqual(len(by_band), 1)
        self.assertEqual(by_band[0]["band"], "40m")

        by_date = filter_qso_entries(entries, date_prefix="2026-04-23")
        self.assertEqual(len(by_date), 1)
        self.assertEqual(by_date[0]["callsign"], "K1XYZ")


if __name__ == "__main__":
    unittest.main()
