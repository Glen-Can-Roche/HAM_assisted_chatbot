import os
import tempfile
import unittest

from contest_assistant import create_contest_session, estimate_qso_rate_per_hour, log_contest_contact
from net_control import add_net_checkin, create_net_session, list_net_sessions, update_checkin_status
from propagation import estimate_grayline_utc, recommend_bands
from qsl_awards import add_qsl_record, award_progress, mark_qsl_status
from repeater_directory import add_repeater, filter_repeaters


class TestOpsFeatures(unittest.TestCase):
    def test_net_control_flow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "nets.json")
            session = create_net_session("Club Net", "145.500", "FM", path=path)
            add_net_checkin(session["id"], "vu2abc", "mobile", path=path)
            update_checkin_status(session["id"], "VU2ABC", "handled", path=path)

            sessions = list_net_sessions(path=path)
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0]["checkins"][0]["status"], "handled")

    def test_repeater_directory_filter(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "repeaters.json")
            add_repeater("City Repeater", "145.000", "+600", "88.5", "Bengaluru", path=path)
            add_repeater("Hill Repeater", "433.500", "-5", "88.5", "Mysuru", path=path)
            found = filter_repeaters(query="145", location="beng", path=path)
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["name"], "City Repeater")

    def test_propagation_outputs(self):
        rec = recommend_bands(goal="dx", solar_flux=140, kp_index=2, utc_hour=12)
        self.assertIn("bands", rec)
        self.assertTrue(rec["bands"])

        gray = estimate_grayline_utc(latitude=20.6, day_of_year=120)
        self.assertIn("note", gray)

    def test_contest_assistant_flow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "contest.json")
            session = create_contest_session("Sprint", "VU2XYZ", path=path)
            log_contest_contact(session["id"], "K1ABC", "20m", "SSB", path=path)
            rate = estimate_qso_rate_per_hour(session["id"], path=path)
            self.assertGreaterEqual(rate, 1.0)

    def test_qsl_awards_flow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "qsl.json")
            add_qsl_record("K1ABC", "United States", "CA", "20m", "SSB", qsl_received=True, path=path)
            mark_qsl_status("K1ABC", sent=True, received=True, path=path)
            stats = award_progress(path=path)
            self.assertEqual(stats["confirmed_qsls"], 1)
            self.assertGreaterEqual(stats["dxcc_entities_confirmed"], 1)


if __name__ == "__main__":
    unittest.main()
