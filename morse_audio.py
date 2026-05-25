import json
import audioop
import importlib
import os
import wave


MORSE_CODE = {
    "A": ".-",
    "B": "-...",
    "C": "-.-.",
    "D": "-..",
    "E": ".",
    "F": "..-.",
    "G": "--.",
    "H": "....",
    "I": "..",
    "J": ".---",
    "K": "-.-",
    "L": ".-..",
    "M": "--",
    "N": "-.",
    "O": "---",
    "P": ".--.",
    "Q": "--.-",
    "R": ".-.",
    "S": "...",
    "T": "-",
    "U": "..-",
    "V": "...-",
    "W": ".--",
    "X": "-..-",
    "Y": "-.--",
    "Z": "--..",
    "0": "-----",
    "1": ".----",
    "2": "..---",
    "3": "...--",
    "4": "....-",
    "5": ".....",
    "6": "-....",
    "7": "--...",
    "8": "---..",
    "9": "----.",
    ".": ".-.-.-",
    ",": "--..--",
    "?": "..--..",
    "!": "-.-.--",
    "/": "-..-.",
    "(": "-.--.",
    ")": "-.--.-",
    "&": ".-...",
    ":": "---...",
    ";": "-.-.-.",
    "=": "-...-",
    "+": ".-.-.",
    "-": "-....-",
    "_": "..--.-",
    '"': ".-..-.",
    "'": ".----.",
    "$": "...-..-",
    "@": ".--.-.",
}

REVERSE_MORSE = {value: key for key, value in MORSE_CODE.items()}


def text_to_morse(text):
    words = []
    for word in text.upper().split():
        encoded = []
        for char in word:
            if char in MORSE_CODE:
                encoded.append(MORSE_CODE[char])
        if encoded:
            words.append(" ".join(encoded))
    return " / ".join(words)


def morse_to_text(code):
    words = []
    for word in code.split("/"):
        letters = []
        for token in word.strip().split():
            letters.append(REVERSE_MORSE.get(token, "?"))
        if letters:
            words.append("".join(letters))
    return " ".join(words)


def text_to_speech_wav(text, output_path):
    if not text.strip():
        return False, "Text is empty."

    try:
        pyttsx3 = importlib.import_module("pyttsx3")
    except Exception:
        return False, "pyttsx3 is not installed. Install dependencies from requirements.txt."

    try:
        engine = pyttsx3.init()
        engine.save_to_file(text, output_path)
        engine.runAndWait()
        return True, f"Audio saved to: {output_path}"
    except Exception as exc:
        return False, f"Text-to-speech failed: {exc}"


def _validate_wav_file(wav_path):
    if not os.path.exists(wav_path):
        return False, "Audio file not found."

    try:
        with wave.open(wav_path, "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            if channels != 1:
                return False, "WAV must be mono (1 channel)."
            if sample_width != 2:
                return False, "WAV must be 16-bit PCM."
    except Exception:
        return False, "Invalid WAV file."

    return True, "OK"


def audio_to_text_wav(wav_path, model_path=None):
    ok, message = _validate_wav_file(wav_path)
    if not ok:
        return False, message

    try:
        vosk = importlib.import_module("vosk")
        KaldiRecognizer = vosk.KaldiRecognizer
        Model = vosk.Model
    except Exception:
        return False, "vosk is not installed. Install dependencies from requirements.txt."

    model_dir = model_path or os.getenv("VOSK_MODEL_PATH", "vosk-model-small-en-us-0.15")
    if not os.path.isdir(model_dir):
        return False, f"Vosk model directory not found: {model_dir}"

    try:
        model = Model(model_dir)
        chunks = []
        with wave.open(wav_path, "rb") as wf:
            recognizer = KaldiRecognizer(model, wf.getframerate())
            while True:
                data = wf.readframes(4000)
                if not data:
                    break
                if recognizer.AcceptWaveform(data):
                    result = json.loads(recognizer.Result())
                    text = result.get("text", "").strip()
                    if text:
                        chunks.append(text)

            final_result = json.loads(recognizer.FinalResult())
            final_text = final_result.get("text", "").strip()
            if final_text:
                chunks.append(final_text)

        joined = " ".join(chunks).strip()
        if not joined:
            return False, "No speech detected in audio."
        return True, joined
    except Exception as exc:
        return False, f"Audio-to-text failed: {exc}"


def analyze_wav_noise_warning(wav_path):
    ok, _ = _validate_wav_file(wav_path)
    if not ok:
        return None

    try:
        with wave.open(wav_path, "rb") as wf:
            frame_rate = wf.getframerate()
            sample_count = min(wf.getnframes(), frame_rate * 6)
            raw = wf.readframes(sample_count)

        if not raw:
            return "Audio appears empty."

        rms = audioop.rms(raw, 2)
        peak = audioop.max(raw, 2)

        if peak >= 31500:
            return "Audio may be clipped. Reduce input gain and retry."
        if rms <= 180:
            return "Audio level is very low. Speech may be hard to transcribe."
        if rms >= 9500:
            return "Audio level is very high and may include heavy noise."
    except Exception:
        return None

    return None
