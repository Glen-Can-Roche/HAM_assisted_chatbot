import unittest

from morse_audio import morse_to_text, text_to_morse


class TestMorseAudio(unittest.TestCase):
    def test_text_to_morse_basic(self):
        self.assertEqual(text_to_morse("SOS"), "... --- ...")

    def test_text_to_morse_with_space(self):
        self.assertEqual(text_to_morse("CQ CQ"), "-.-. --.- / -.-. --.-")

    def test_morse_to_text_basic(self):
        self.assertEqual(morse_to_text("... --- ..."), "SOS")

    def test_morse_to_text_with_word_break(self):
        self.assertEqual(morse_to_text("-.-. --.- / -.-. --.-"), "CQ CQ")


if __name__ == "__main__":
    unittest.main()
