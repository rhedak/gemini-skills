"""Speech with the local OmniVoice model, from any folder.

    PY=~/git/audiobook_tts/.venv/bin/python
    $PY say.py say "Hello there." OUT.wav [--voice V] [--seed N] [--speed S]
    $PY say.py samples CANDIDATES.json OUT_DIR    {"A": {"design": ..., "text": ..., "seed": N}}
    $PY say.py lock REF_AUDIO "its exact words" VOICE.pt
    $PY say.py lines JOBS.json                    [{"text", "voice", "seed", "out"}], existing files are skipped

A voice is a design string ("female, young adult, british accent"), a locked .pt file, or empty.
OUT ending in .mp3 gives MP3, anything else WAV.
"""
import argparse
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

# stay offline once the model is downloaded (override with HF_HUB_OFFLINE=0)
if (Path(os.environ.get("HF_HOME", "~/.cache/huggingface")).expanduser() / "hub/models--k2-fsa--OmniVoice").is_dir():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")

from audiobook_tts.engines.omnivoice import OmniVoiceEngine  # noqa: E402
from pydub import AudioSegment  # noqa: E402

ENGINE = OmniVoiceEngine()


def voice_arg(v: str) -> str:
    if v.endswith(".pt"):
        path = Path(v).expanduser().resolve()
        if not path.is_file():
            sys.exit(f"no such voice file: {path}")
        return str(path)
    return v


def speak(text: str, voice: str, seed: int, out: Path, speed: float | None = None) -> None:
    import torch

    torch.manual_seed(seed)
    seg = asyncio.run(ENGINE.synthesize(text, voice_arg(voice), speed))
    out.parent.mkdir(parents=True, exist_ok=True)
    fmt = "mp3" if out.suffix.lower() == ".mp3" else "wav"
    seg.set_channels(1).export(out, format=fmt, **({"bitrate": "160k"} if fmt == "mp3" else {}))
    print(f"{out}  {len(seg) / 1000:.1f} s  seed {seed}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("say")
    s.add_argument("text")
    s.add_argument("out", type=Path)
    s.add_argument("--voice", default="")
    s.add_argument("--seed", type=int, default=1234)
    s.add_argument("--speed", type=float)
    s = sub.add_parser("samples")
    s.add_argument("config", type=Path)
    s.add_argument("out_dir", type=Path)
    s = sub.add_parser("lock")
    s.add_argument("ref", type=Path)
    s.add_argument("text")
    s.add_argument("out", type=Path)
    s = sub.add_parser("lines")
    s.add_argument("jobs", type=Path)
    a = p.parse_args()

    if a.mode == "say":
        speak(a.text, a.voice, a.seed, a.out, a.speed)
    elif a.mode == "samples":
        for label, c in json.loads(a.config.read_text()).items():
            speak(c["text"], c.get("design", ""), int(c.get("seed", 1234)), a.out_dir / f"{label}.mp3")
    elif a.mode == "lock":
        if a.out.exists():
            sys.exit(f"{a.out} exists; a locked voice is not overwritten, give a new name")
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "ref.wav"
            AudioSegment.from_file(a.ref).export(wav, format="wav")
            ENGINE.save_clone_prompt(str(wav), a.text, str(a.out))
        print(f"locked {a.out}")
    else:
        for j in json.loads(a.jobs.read_text()):
            if not Path(j["out"]).exists():
                speak(j["text"], j.get("voice", ""), int(j.get("seed", 1234)), Path(j["out"]))


if __name__ == "__main__":
    main()
