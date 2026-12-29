---
name: qwen-crop-edit
description: >-
  Fix small localized defects in finished images using a tight enlarged crop,
  a local Qwen image-edit pass, and a feathered paste-back mask so surrounding
  geometry stays untouched. Use when repairing stray/missing props, hands,
  small faces, localized textures, or single-object swaps without redrawing the
  whole image.
---

# Qwen Crop Edits (Localized Patch Workflow)

When fixing a small fault in a finished image, whole-image edits tend to shift
geometry and waste quota. Instead: **cut a tight crop → enlarge it → edit with
local Qwen → paste back only the changed region with a feathered mask.**

Helper script: [crop_edit.py](./scripts/crop_edit.py)

## Method

1. **Locate the fault precisely** using full-size image pixel coordinates (never
   estimate boxes off a scaled-down preview). Pick the smallest box covering the
   fault plus a margin of plain surface (wall, cloth, sky, skin) to hide the
   seam.
2. **Cut and enlarge** so the model draws at its working size (~700–1000 px on
   the long side; typically `--scale 3` to `8`):
   ```bash
   python3 ./scripts/crop_edit.py cut BASE.png X0 Y0 X1 Y1 patch.png --scale 6
   ```
3. **Edit the patch** with your local Qwen edit CLI (e.g., `IMAGE_1` = enlarged
   patch, optional `IMAGE_2` = tightly cropped single reference object/face with
   background removed so Qwen doesn't copy sheet layout). Generate **4 seeds**
   and inspect all four.
4. **Paste back only the changed region** with a feathered mask:
   ```bash
   python3 ./scripts/crop_edit.py paste BASE.png edited.png X0 Y0 X1 Y1 OUT.png \
     --inner L T R B --feather 4
   ```
   - **`--inner L T R B`** is in **unscaled box-relative pixels** (relative to
     `X0, Y0`, NOT the enlarged patch size!). Values outside the box paste
     nothing even though the script prints `saved`.
   - Add **`--shift DX DY`** if the edit drifted by a few base pixels.
5. **Inspect at full size** next to the original—verify hands, counts, seams,
   and color/tone matching.

## Prompt Rules

- **One change per pass.** Combining two changes (e.g., resize + expression)
  often fails.
- **Describe location and fault concretely:** *"she has three hands: remove the
  extra hand on the railing"* works; *"make it better"* does not.
- **Trace each arm to its shoulder** before removing a hand or changing a grip.
- **Specify hand orientation explicitly:** e.g., *"the thumb is on the lower
  edge nearest the viewer; the grip end stays inside the fist."*
- **Avoid franchise/character names:** tie descriptions to the attached crop.
- **Describe visible geometry, not abstract emotion words** (e.g., describe eye
  shape instead of words the model may exaggerate literally).
- **Never pass a full multi-view reference sheet** as Image 2—crop to a single
  front/matching view so the model doesn't mirror the sheet layout.

## What Works Well vs. What Does Not

| Works well | Avoid (use full redraw instead) |
| :--- | :--- |
| Removing/adding one stray or missing prop | Wide/whole-image crops with multiple simultaneous edits (drifts geometry) |
| Fixing one hand, grip, ear, scar, or emblem | Moving a whole standing/seated figure across the frame |
| Swapping one small texture, material, or doorway view | Multi-object layout redesigns |
| Seating one person per chair (**use one patch per chair**, not one wide strip) | Tiny color shifts better fixed directly in code |

### Picking the Best Seed

When pasting back into structured scenes (tables, frames, doorways), pick the
seed whose **structural alignment / horizon / edge height** matches the original
patch—even if another seed has a slightly nicer texture.

## Applying to Static Video Clips

For a defect inside a mostly static clip, fix the patch on one representative
frame and composite the same edited patch across affected frames to avoid
frame-to-frame flicker.
