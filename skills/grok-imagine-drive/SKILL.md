---
name: grok-imagine-drive
description: >-
  Drive Grok Imagine (grok.com/imagine) through a browser to generate or edit
  images with or without reference images, download results reliably by post id,
  and check account usage. Use when generating or editing images on Grok Imagine.
---

# Driving Grok Imagine

Step-by-step runbook for generating and editing images on
`https://grok.com/imagine` through a signed-in browser session.

## Rules Before You Start

- Tell the user once that this uses their Grok allowance and that site terms may
  restrict automated use.
- **One submit per attempt:** Never submit twice without telling the user. If a
  browser call drops mid-request, take a screenshot first—the generation is
  often still running.
- **Stop after 2–3 failures:** Report what you tried and saw rather than
  looping.
- **Auth & CAPTCHAs:** If asked to sign in or prove you are human, pause and ask
  the user to complete it directly.

## Inputs Needed

1. **Description / prompt:** What to generate or the exact single change for an
   edit.
2. **Reference images** (optional, in upload order): `Image 1`, `Image 2`, ...
   (Grok accepts roughly 5 reference slots).
3. **Aspect ratio:** `2:3`, `3:2`, `4:3`, `1:1`, `9:16`, `16:9`, `21:9`, or
   `5:2`.
4. **Output directory & filename:** e.g., `./outputs` and `shot_01`.

## Step-by-Step Workflow

1. **Open** `https://grok.com/imagine`.
2. **Upload references (if any):**
   - Use the file-input upload directly rather than clicking the `+` / Upload
     button (which opens a native OS picker the browser tool cannot drive).
   - Wait ~6 s for previews to appear above the prompt box (`Image 1`,
     `Image 2`, ... in upload order).
3. **Type the prompt FIRST** (before setting aspect ratio!):
   - Uploads reset the aspect ratio to `Auto`, and the aspect button and submit
     arrow shift as the composer expands while typing.
   - **Order inside the composer:** upload (wait ~6 s) → click prompt box →
     type prompt → **set aspect ratio** → submit.
   - Tie every subject to its image number (*"Image 1 shows the main character:
     keep their face, hair, and outfit"*).
   - Avoid famous/franchise character names—describe the role and reference
     sheet details instead, or the model pulls film costumes over your refs.
   - State real-world prop sizes (*"about as wide as a hand"*).
   - Add *"Draw each person only once."* and *"No text in the picture."* when
     helpful.
4. **Set the aspect ratio** after typing. Double-check the downloaded image
   dimensions afterwards (e.g., `4:3` = `1600×1200`, `16:9` = `1792×1008`).
5. **Submit once** (arrow button or Enter) and wait for the generated image.
6. **Download by post ID:**
   - Open the image if not already open.
   - Click the download icon (downward arrow at the bottom right; if narrow,
     expand the sliders menu first). Note the post ID from the URL/result.
   - File it using the bundled helper (never grab *"the newest file"* blindly):

```bash
python3 ./scripts/file_result.py <POST_ID> ./outputs shot_01
```

## Edit Passes on an Existing Image

- Upload the base image as **`Image 1`** (plus an optional reference/prop as
  `Image 2`), match the original aspect ratio, and use a tight scoped prompt:
  > *"Edit Image 1. Keep everything else exactly as it is, with the same
  > framing. Make 1 change only: <change>. No text."*
- Great for structural fixes (hidden hands, detached objects, crowd direction).
- Always inspect edits carefully—they can subtly shift framing or drop small
  details from `Image 1`.

## Multi-Character Shots Beyond 5 Reference Slots

When a scene needs more subjects than reference slots allow:

1. **Combine subjects into group strips** (one strip per group, placed side by
   side on white with ~20 px gutters, scaled to the same height).
2. **Match each strip's view to the camera** (front view for front shots, side
   for profile, back for rear shots).
3. In the prompt, describe each strip **left to right** by hair and outfit
   colors, specify where each group stands, and state *"Exactly N people in
   total."*

## Inspect & Check Usage

- Inspect the full-size PNG against `Image 1`: likeness, outfit, duplicate or
  missing people, framing drift, unwanted text. Report issues plainly.
- To check remaining quota, navigate to `https://grok.com/?_s=usage` and read
  the Imagine/total percentage and reset time (pause large batches near 95%).
- Close the browser tab when finished.
