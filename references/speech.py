"""Turns audio into words with times and speakers, on this computer. The only module that knows the tools.

Speech to text: Parakeet TDT 0.6b v3 by NVIDIA (CC BY 4.0). Who speaks when: pyannote segmentation 3.0
(MIT) and the WeSpeaker voice model trained on VoxCeleb (CC BY 4.0). All run through sherpa-onnx.
"""

import hashlib
import logging
import os
import shutil
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

from podcast import web
from references.progress import Progress
from references.transcript import Passage, Turn, Word

logger = logging.getLogger(__name__)

RATE = 16_000
RELEASES = "https://github.com/k2-fsa/sherpa-onnx/releases/download"
MAX_WINDOW = 30  # seconds of audio the speech model gets at once
SEARCH = 8  # seconds before the end of a window in which a quiet moment is looked for
FRAME = RATE // 50
DIFFERENT_VOICES = 0.7  # voices that differ more than this are kept apart; at 0.5 one voice became several
SHORTEST = 0.8  # seconds a passage needs, so that its voice can be recognised


@dataclass(frozen=True)
class Model:
    name: str
    address: str
    sha256: str
    size_mb: int


SPEECH = Model(
    "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8",
    f"{RELEASES}/asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2",
    "45894326b0394a80b928be7f80dad937e94275acd0ebbd8de356c95f4d539f9d",
    489,
)
CHANGES = Model(
    "sherpa-onnx-pyannote-segmentation-3-0",
    f"{RELEASES}/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2",
    "24615ee884c897d9d2ba09bb4d30da6bb1b15e685065962db5b02e76e4996488",
    7,
)
VOICES = Model(
    "wespeaker_en_voxceleb_resnet34_LM.onnx",
    f"{RELEASES}/speaker-recongition-models/wespeaker_en_voxceleb_resnet34_LM.onnx",
    "ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b",
    27,
)


class SpeechError(Exception):
    """The audio could not be transcribed."""


def require_packages() -> None:
    try:
        import av  # noqa: F401
        import numpy  # noqa: F401
        import sherpa_onnx  # noqa: F401
    except ImportError as exc:
        raise SpeechError(
            f"A package is missing ({exc.name}). Install it once: .venv/bin/pip install -r requirements-transcribe.txt"
        ) from exc


def transcribe(audio: Path, models: Path, speakers: int | None = None) -> tuple[list[Word], list[Turn], float]:
    """Returns the words, who speaks when, and the length in seconds."""
    require_packages()
    speech, changes, voices = (_model(model, models) for model in (SPEECH, CHANGES, VOICES))
    samples = _read(audio)
    seconds = len(samples) / RATE
    steps = 2 if speakers else 3  # with a given number, voices() is not needed
    logger.info("Step 1 of %d: recognising the words of %.0f minutes of audio.", steps, seconds / 60)
    with Progress("Words") as progress:
        words = _words(samples, speech, progress)
    if not words:
        raise SpeechError("No speech was found in the audio.")
    logger.info(
        "Step 2 of %d: recognising when the speaker changes. This takes the longest, and its bar starts late.", steps
    )
    with Progress("Speakers") as progress:
        turns = _turns(samples, changes, voices, speakers, progress)
    return words, turns, seconds


def voices(audio: Path, models: Path, spoken: list[Passage]) -> dict[int, list[float]]:
    """What each speaker sounds like. Only for comparing them, it is never saved."""
    import numpy as np
    import sherpa_onnx

    config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(_model(VOICES, models)), num_threads=_threads())
    extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
    logger.info("Step 3 of 3: comparing the voices.")
    samples = _read(audio)
    found = {}
    long_enough = [passage for passage in spoken if passage.end - passage.start >= SHORTEST]
    with Progress("Voices") as progress:
        for done, passage in enumerate(long_enough, 1):
            stream = extractor.create_stream()
            stream.accept_waveform(RATE, samples[int(passage.start * RATE) : int(passage.end * RATE)])
            stream.input_finished()
            voice = np.array(extractor.compute(stream))
            weighted = (passage.end - passage.start) * voice / np.linalg.norm(voice)
            found[passage.speaker] = found.get(passage.speaker, 0) + weighted
            progress(done, len(long_enough))
    return {speaker: voice.tolist() for speaker, voice in found.items()}


def _model(model: Model, folder: Path, download=web.download) -> Path:
    """Where the model lies. Loads it on first use and only accepts the file we tested."""
    target = folder / model.name
    if target.exists():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    logger.info("Loading a speech model once (%d MB): %s", model.size_mb, model.name)
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        file = Path(temporary) / "download"
        try:
            limit = (model.size_mb + 10) * 1_000_000
            with Progress("Loading") as progress:
                download(model.address, file, max_bytes=limit, max_seconds=3600, progress=progress)
        except web.WebError as exc:
            raise SpeechError(f"The speech model could not be loaded ({exc}).") from exc
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != model.sha256:
                raise SpeechError(f"The speech model is not the file we tested: {model.address}")
        if model.address.endswith(".tar.bz2"):
            with tarfile.open(file) as archive:
                archive.extractall(temporary, filter="data")
            file = Path(temporary) / model.name
        shutil.move(file, target)
    return target


def _read(audio: Path):
    import av
    import numpy as np

    parts = []
    try:
        with av.open(str(audio)) as file:
            resampler = av.AudioResampler("s16", "mono", RATE)
            for frame in file.decode(audio=0):
                parts += [part.to_ndarray()[0] for part in resampler.resample(frame)]
            parts += [part.to_ndarray()[0] for part in resampler.resample(None)]
    except (av.FFmpegError, IndexError) as exc:
        raise SpeechError(f"The audio file cannot be read ({type(exc).__name__}).") from exc
    if not parts:
        raise SpeechError("The audio file is empty.")
    return np.concatenate(parts).astype(np.float32) / 32768


def cuts(loudness: list[float], window: int, search: int) -> list[int]:
    """Where to cut, as positions in `loudness`: at the quietest moment before each window is full."""
    found, start = [], 0
    while len(loudness) - start > window:
        first = start + window - search
        nearby = loudness[first : start + window]
        start = first + min(range(len(nearby)), key=nearby.__getitem__) + 1
        found.append(start)
    return found


def _words(samples, folder: Path, progress: Progress) -> list[Word]:
    import numpy as np
    import sherpa_onnx

    recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(folder / "encoder.int8.onnx"),
        decoder=str(folder / "decoder.int8.onnx"),
        joiner=str(folder / "joiner.int8.onnx"),
        tokens=str(folder / "tokens.txt"),
        num_threads=_threads(),
        model_type="nemo_transducer",
    )
    frames = samples[: len(samples) // FRAME * FRAME].reshape(-1, FRAME)
    loudness = np.convolve(np.sqrt((frames**2).mean(axis=1)), np.ones(10) / 10, mode="same").tolist()
    per_second = RATE // FRAME
    borders = [0, *(cut * FRAME for cut in cuts(loudness, MAX_WINDOW * per_second, SEARCH * per_second)), len(samples)]
    return _recognise(recognizer, samples, borders, progress)


def _recognise(recognizer, samples, borders: list[int], progress: Progress) -> list[Word]:
    words = []
    for start, end in zip(borders, borders[1:]):
        stream = recognizer.create_stream()
        stream.accept_waveform(RATE, samples[start:end])
        recognizer.decode_stream(stream)
        result = stream.result
        words += join_tokens(result.tokens, result.timestamps, result.durations, start / RATE)
        progress(end, len(samples))
    return words


def join_tokens(tokens: list[str], starts: list[float], lengths: list[float], offset: float) -> list[Word]:
    """The model returns pieces of words. A piece with a space in front begins a new word."""
    words = []
    for number, (token, start) in enumerate(zip(tokens, starts)):
        end = start + (lengths[number] if number < len(lengths) else 0.08)
        if token.startswith((" ", "▁")) or not words:
            words.append(["", start, end])
        words[-1][0] += token.strip(" ▁")
        words[-1][2] = end
    return [Word(text, offset + start, offset + end) for text, start, end in words if text]


def _turns(samples, changes: Path, voices: Path, speakers: int | None, progress: Progress) -> list[Turn]:
    import sherpa_onnx as so

    config = so.OfflineSpeakerDiarizationConfig(
        segmentation=so.OfflineSpeakerSegmentationModelConfig(
            pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(changes / "model.onnx")),
            num_threads=_threads(),
        ),
        embedding=so.SpeakerEmbeddingExtractorConfig(model=str(voices), num_threads=_threads()),
        clustering=so.FastClusteringConfig(num_clusters=speakers or -1, threshold=DIFFERENT_VOICES),
    )
    found = so.OfflineSpeakerDiarization(config).process(samples, callback=progress).sort_by_start_time()
    return [Turn(turn.start, turn.end, turn.speaker) for turn in found]


def _threads() -> int:
    return max(1, min(8, (os.cpu_count() or 2) // 2))
