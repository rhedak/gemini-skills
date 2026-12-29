---
name: gemini-imagine-drive
description: >-
  Drive Gemini Image Mode (gemini.google.com) through a browser to generate or
  edit images with optional reference images, safely download and file the
  result, and optionally crop/stitch two 3:4 halves into a split panel. Use when
  generating images through the signed-in Gemini web UI (especially for
  multi-reference shots, wide frames, or follow-up edits in an existing chat).
---

# Driving Gemini Image Mode

Use this runbook to generate or edit images through the signed-in Gemini web
UI (`https://gemini.google.com`).

## Rules Before You Start

- **One submit per attempt:** Submit once and wait for completion. Tell the
  user before retrying or submitting a second time.
- **Stop after two failures:** If the same browser step fails twice, stop and
  report what you saw instead of looping.
- **No paid API fallback:** Use the signed-in web UI only unless the user
  explicitly asks for API usage.
- **Check quotas/limits:** If Gemini refuses or reports a daily image limit,
  stop and report it to the user.
- **Automation notice:** Remind the user that generating uses their account
  allowance and that site terms may restrict automated use.

## Inputs Needed

1. **Reference images** (optional, in order): absolute paths (`Reference 1`,
   `Reference 2`, ... — multi-reference shots work well with up to 6 images).
2. **Prompt text:** verbatim description of the scene, action, or single edit.
3. **Aspect ratio:** Gemini Image Mode supports `1:1`, `9:16`, `3:4`, `4:3`,
   and `16:9` only (no `2:3` or `3:2`).
   - Typical native sizes: `4:3` (`2336×1752`), `16:9` (`2720×1530`), `3:4`
     (`1752×2336`).
4. **Output directory & filename:** e.g., `./outputs` and `scene_01`.

## Prompting Guidelines

- **Avoid copyrighted/famous character names:** Use plain role descriptions tied
  to references (e.g., *"Reference 1 is the character sheet for the main
  subject: keep their hair, face, and outfit"*). Known character names can pull
  film/franchise likenesses over your reference images.
- **Label every reference explicitly:** Refer to uploads as `Reference 1`,
  `Reference 2`, etc., in upload order, and state what each one contributes
  (*"use it only for likeness and style, not its composition"*).
- **Close cleanly for borderless images:** End with *"Single full-frame
  illustration, no panel borders, no text."*
- **Describe contact & handedness explicitly:** For riding/holding poses, state
  exactly where hands/bodies touch objects (e.g., *"right hand gripping the
  handle"*) and verify arm-to-shoulder continuity.
- **Avoid overriding reference traits unintentionally:** Copy face, hair, and
  outfit from the reference and specify only what changes (pose, camera angle,
  lighting).
- **For composite reference sheets:** Explicitly specify which figure to use
  (e.g., *"the top figure on Reference 1"*).
- **For saved style pills (if configured in the UI):** Type `@<style_name>`
  interactively and select the matching autocomplete item so Gemini binds it as
  a real style pill before appending the prompt. Watch for color-temperature
  bias and explicitly request warm daylight/lighting when needed.

## Filing Downloads Safely

Gemini names downloads `~/Downloads/Gemini_Generated_Image_<random>.jpeg` with
no post ID. Use the bundled helper right after clicking Download (wait ~5 s
first, and run before starting the next generation):

```bash
python3 ./scripts/file_result.py ./outputs scene_01 --within 120
```

It finds the newest `Gemini_Generated_Image_*` completed within the last
`--within` seconds, refuses to guess if none exist, moves it to
`./outputs/scene_01.jpeg`, and writes a PNG copy at `./outputs/scene_01.png`.

## Split Panels (Two 3:4 Halves → 1600×1200)

Because Gemini has no native `2:3` aspect ratio, generate each half at **`3:4`**
in its own fresh chat (you can pass the left half as a style reference for the
right half) and keep key subjects centered with margin for cropping. Then stitch
them with the bundled script:

```bash
python3 ./scripts/stitch_split.py LEFT.jpeg RIGHT.jpeg OUT.png --left-x 97 --right-x 97
```

It crops each `1752×2336` half to `2:3` (`1557×2336`, horizontal offset range
`0..195` by default), resizes each to `792×1200`, and joins them with a 16 px
white gutter (`1600×1200`).

## Inspection Checklist

Inspect the downloaded full-size image before accepting it:
- Subject likeness, hair, and outfit match references
- Hand/finger count and left/right handedness
- Props (size, count, placement, contact points)
- Background and lighting match the prompt
- No unwanted text, borders, or speech bubbles
- Close the browser tab when finished
