"""Numbers only: how similar are the recognised voices? Prints no text, no show and no names.

Run: python scripts/voice_similarity.py --config config.yaml <folder in private/examples>
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import sherpa_onnx as so
import yaml

sys.path.insert(0, ".")
from podcast import web  # noqa: E402
from references import lookup, speech  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--config")
a.add_argument("folder")
a = a.parse_args()
config = yaml.safe_load(open(a.config, encoding="utf-8"))["references"]
folder = Path(a.folder)
about = yaml.safe_load((folder / "about.yaml").read_text(encoding="utf-8"))
passages = json.loads((folder / "transcript.json").read_text(encoding="utf-8"))["passages"]
length = json.loads((folder / "measures.json").read_text(encoding="utf-8"))["length_seconds"]
with tempfile.TemporaryDirectory() as t:
    if about["source"].startswith("http"):
        audio = Path(t) / "audio"
        episode = about.get("audio") or lookup.find(about["source"], show=about.get("show")).audio
        web.download(episode, audio, 1_000_000_000, 1800, refuse=lookup.is_spotify)
    else:
        audio = Path(about["source"])
    x = speech._read(audio)
print(f"length now {len(x) / 16000:.1f}, transcribed {length}")
if abs(len(x) / 16000 - length) > 1:
    sys.exit("The audio has changed (other advertising?), so the times do not fit. Transcribe with --again first.")
ex = so.SpeakerEmbeddingExtractor(
    so.SpeakerEmbeddingExtractorConfig(
        model=str(Path(config["models_dir"]) / speech.VOICES.name), num_threads=speech._threads()
    )
)


def voice(p):
    s = ex.create_stream()
    s.accept_waveform(16000, x[int(p["start"] * 16000) : int(p["end"] * 16000)])
    s.input_finished()
    v = np.array(ex.compute(s))
    return v / np.linalg.norm(v)


rows = [(p, voice(p)) for p in passages if p["end"] - p["start"] >= 0.8]
numbers = sorted({p["speaker"] for p, _ in rows})
names = about.get("speakers") or {}
kinds = {}


def alias(n):
    name = names.get(n)
    if isinstance(name, int):
        name = names.get(name) or f"#{name}"
    if not name:
        return "-"
    k = kinds.setdefault(name.strip().lower(), f"N{len(kinds) + 1}")
    role = next(
        (r for r in ("host", "station", "gast", "guest", "interview", "befragt", "sprecher") if r in name.lower()), ""
    )
    return f"{k}{'/' + role if role else ''}"


def center(n, skip=None):
    v = sum(
        ((p["end"] - p["start"]) * e for p, e in rows if p["speaker"] == n and p is not skip), np.zeros(len(rows[0][1]))
    )
    return v / (np.linalg.norm(v) or 1)


C = {n: center(n) for n in numbers}
print("speaker name seconds passages first last")
for n in numbers:
    own = [p for p in passages if p["speaker"] == n]
    print(n, alias(n), round(sum(p["end"] - p["start"] for p in own), 1), len(own), own[0]["start"], own[-1]["end"])
print("similarity of voices")
print("     " + " ".join(f"{n:5}" for n in numbers))
for n in numbers:
    print(f"{n:4} " + " ".join(f"{C[n] @ C[m]:5.2f}" for m in numbers))
print("passages closer to another voice: start seconds own_number own_similarity nearest similarity")
for p, e in rows:
    own = float(e @ center(p["speaker"], p))
    best = max((m for m in numbers if m != p["speaker"]), key=lambda m: e @ C[m], default=None)
    if best is not None and e @ C[best] > own:
        print(
            p["start"], round(p["end"] - p["start"], 1), p["speaker"], round(own, 2), best, round(float(e @ C[best]), 2)
        )
own = [float(e @ center(p["speaker"], p)) for p, e in rows if sum(q["speaker"] == p["speaker"] for q, _ in rows) > 1]
if own:
    print("passage to own voice, percentiles 5 25 50 75:", np.percentile(own, [5, 25, 50, 75]).round(2))
