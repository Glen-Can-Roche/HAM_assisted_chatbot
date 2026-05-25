import unittest

from chatbot import handle_query, reset_session_context
from nlp import detect_intent, extract_keywords


class TestNLP(unittest.TestCase):
    def test_extract_keywords_normalizes_case(self):
        words = extract_keywords("QTH, Interference and Fading!")
        self.assertIn("qth", words)
        self.assertIn("interference", words)
        self.assertIn("fading", words)

    def test_detect_intent_qcode_phrase(self):
        self.assertEqual(detect_intent("Tell me q code"), "QCODE")

    def test_detect_intent_qcode_token(self):
        self.assertEqual(detect_intent("What is QRN?"), "QCODE")

    def test_detect_intent_band(self):
        self.assertEqual(detect_intent("band information"), "BAND")

    def test_detect_intent_etiquette(self):
        self.assertEqual(detect_intent("radio etiquette rules"), "ETIQUETTE")

    def test_detect_intent_band_recommend(self):
        self.assertEqual(detect_intent("best band for dx recommendation"), "BAND_RECOMMEND")

    def test_detect_intent_callsign(self):
        self.assertEqual(detect_intent("callsign reply template"), "CALLSIGN")

    def test_detect_intent_followup(self):
        self.assertEqual(detect_intent("what about at night"), "FOLLOWUP")


class TestChatbot(unittest.TestCase):
    def setUp(self):
        reset_session_context()

    def test_specific_qcode_response(self):
        response = handle_query("What is QTH?")
        self.assertEqual(response, "QTH: Your location")

    def test_generic_qcode_lists_known_codes(self):
        response = handle_query("tell me q code")
        self.assertIn("Known Q-codes:", response)
        self.assertIn("QTH", response)
        self.assertIn("QRN", response)

    def test_generic_band_lists_known_bands(self):
        response = handle_query("band info")
        self.assertIn("Known bands:", response)
        self.assertIn("20m", response)

    def test_etiquette_response(self):
        response = handle_query("etiquette")
        self.assertIn("Ham Radio Etiquette:", response)

    def test_keyword_fallback_response(self):
        response = handle_query("I hear fading today")
        self.assertEqual(response, "Signal fading is called QSB.")

    def test_unknown_fallback_response(self):
        response = handle_query("hello")
        self.assertEqual(response, "Try asking about Q-codes, bands, CQ, or etiquette.")

    def test_callsign_template_response(self):
        response = handle_query("callsign reply template")
        self.assertIn("First reply", response)

    def test_band_recommendation_response(self):
        response = handle_query("best band for dx at night")
        self.assertIn("Band recommendation", response)
        self.assertIn("night", response)

    def test_followup_uses_band_context(self):
        first = handle_query("best band for local operation")
        second = handle_query("what about at night")
        self.assertIn("Band recommendation", first)
        self.assertIn("Band recommendation", second)

    def test_regional_rules_response(self):
        response = handle_query("regional legal rules for india")
        self.assertIn("Regional operating reminders", response)
        self.assertIn("IN", response)


if __name__ == "__main__":
    unittest.main()
