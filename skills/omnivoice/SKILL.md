---
name: omnivoice
description: Use when the user wants speech, a voice-over, a designed or cloned voice, or anything "with OmniVoice", from any folder. Runs the local OmniVoice text-to-speech model on this Mac (free, no cloud) - design a voice from attributes, lock a picked voice to a .pt file, speak single lines or batches, and check takes by transcription.
---

# OmniVoice (local text to speech)

Free and local. Needs an Apple Silicon Mac, `uv`, `ffmpeg` and
[rhedak/audiobook_tts](https://github.com/rhedak/audiobook_tts), which provides the engine and the
environment:

```bash
git clone https://github.com/rhedak/audiobook_tts ~/git/audiobook_tts
cd ~/git/audiobook_tts && uv sync --extra omnivoice
```

The first run downloads the model from Hugging Face. Scripts are in [scripts/](./scripts/), typically
installed at `~/.gemini/config/skills/omnivoice/scripts/`. Always run them with that environment's Python:

```bash
PY=~/git/audiobook_tts/.venv/bin/python
SK=~/.gemini/config/skills/omnivoice/scripts
$PY -W ignore $SK/say.py say "The owl arrived at breakfast." out.wav --voice "female, young adult, low pitch, british accent" --seed 1234
```

Shell variables do not carry over between commands; set them in the same command or write the paths out.
The first line of a run loads the model, so batch many lines with `lines` or `samples` instead of
calling `say` in a loop.

## Voices

A voice is one of:

- **A design string**, comma separated, at most one value per group:
  gender `male` `female`; age `child` `teenager` `young adult` `middle-aged` `elderly`;
  pitch `very low pitch` `low pitch` `moderate pitch` `high pitch` `very high pitch`; style `whisper`;
  accent (English text only) `american` `british` `australian` `canadian` `indian` `chinese` `korean`
  `japanese` `portuguese` `russian`, each followed by `accent`. Chinese dialects: see
  [voice-design.md](https://github.com/k2-fsa/OmniVoice/blob/master/docs/voice-design.md).
- **A locked `.pt` file**: the same voice every time.
- **Empty**: the model picks.

A design string alone does not keep one voice across different lines. For a recurring character, lock it:

1. Sample two or three designs: `say.py samples candidates.json samples/`
   (`{"A": {"design": "...", "text": "...", "seed": 1}}`).
2. Check them with `heard.py`, and only offer the ones that say the words.
3. Send the samples to the user and ask which one; give your recommendation first.
4. `say.py lock samples/A.mp3 "the exact words of that sample" voices/name.pt`, then pass the `.pt` as `--voice`.

A `.pt` can also be locked from a real recording: 3 to 10 seconds, with its exact transcript. Only
clone a real person's voice with their permission. Keep the clip and the target text in the same
language, or the accent carries over.

## Lines and text

- Batch: `say.py lines jobs.json` with `[{"text": "...", "voice": "voices/name.pt", "seed": 7, "out": "a.wav"}]`.
  Existing outputs are skipped, so delete one to redo it. Relative paths are from the current folder.
- Same text, voice and seed give the same audio. A bad take is fixed with a new `--seed`, not new words.
- `--speed` changes the pace (`say` only).
- Inline sounds: `[laughter]`, `[sigh]`, `[dissatisfaction-hnn]`, `[surprise-ah]` and similar (list in the
  OmniVoice README). English pronunciation can be forced with CMU phonemes in brackets, e.g. `[B EY1 S]`.
- Write numbers, dates and ALL-CAPS words the way they should be said.

## Checking takes

OmniVoice can return breath or noise at a normal length, especially for child and young male designs.
Short clips (1 to 2 seconds) are unreliable without a locked voice. Before handing anything over:

```bash
uv run --no-project --with faster-whisper python ~/.gemini/config/skills/omnivoice/scripts/heard.py a.wav b.wav
```

A matching transcript does not prove the delivery is good; the user judges that by ear.

## Limits

- No emotion control beyond the inline sounds.
- Whole stories or articles: use the `create-audiobook` skill.

## Antigravity

If the sandbox blocks the GPU, the model cache or `uv`, ask to run that one command outside the sandbox.
