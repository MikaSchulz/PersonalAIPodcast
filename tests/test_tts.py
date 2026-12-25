from types import SimpleNamespace

from podcast import tts


def test_chunk_limit_stays_below_the_google_limit():
    assert tts.MAX_CHUNK_BYTES < 5000


def test_short_text_stays_in_one_chunk():
    assert tts._chunk_text("Hallo Welt. Wie geht es?", 4500) == ["Hallo Welt. Wie geht es?"]


def test_chunks_respect_the_byte_limit_and_lose_nothing():
    # Umlauts take two bytes, so counting characters instead would exceed the limit.
    text = " ".join(f"Satz {i} über größere Änderungen für Züge." for i in range(300))

    chunks = tts._chunk_text(text, 500)

    assert len(chunks) > 1
    assert all(len(chunk.encode("utf-8")) <= 500 for chunk in chunks)
    assert " ".join(chunks) == text


def test_chunks_break_between_sentences():
    chunks = tts._chunk_text("Erster Satz hier. Zweiter Satz hier! Dritter Satz hier?", 20)

    assert chunks == ["Erster Satz hier.", "Zweiter Satz hier!", "Dritter Satz hier?"]


def test_synthesize_writes_audio_of_all_chunks_in_order(monkeypatch, tmp_path):
    requests = []

    class FakeClient:
        def synthesize_speech(self, input, voice, audio_config):
            requests.append((input.text, voice.name))
            return SimpleNamespace(audio_content=f"[{len(requests)}]".encode())

    monkeypatch.setattr(tts.texttospeech, "TextToSpeechClient", FakeClient)
    monkeypatch.setattr(tts, "MAX_CHUNK_BYTES", 20)
    output = tmp_path / "episode.mp3"

    config = {"tts": {"language_code": "de-DE", "voice_name": "test-voice"}}
    tts.synthesize("Erster Satz hier. Zweiter Satz hier.", config, str(output))

    assert requests == [("Erster Satz hier.", "test-voice"), ("Zweiter Satz hier.", "test-voice")]
    assert output.read_bytes() == b"[1][2]"
