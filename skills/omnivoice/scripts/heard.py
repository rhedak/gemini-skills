"""Print what an audio file says, to catch noise takes. Run without the project venv:

    uv run --no-project --with faster-whisper python heard.py FILE...
"""
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

model = WhisperModel("small.en", device="cpu", compute_type="int8")
for path in sys.argv[1:]:
    # decode with ffmpeg: faster-whisper's own decoder (PyAV) breaks with some versions
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    segments, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32))
    print(f"{path}: {' '.join(s.text.strip() for s in segments) or '(nothing heard)'}")
