---
name: flow-music-drive
description: >-
  Drive Google Flow Music (flowmusic.app) in a browser to generate instrumental
  background tracks and opening themes, capture the direct media stream URL when
  the menu download fails, and inspect loudness and spectrum with ffmpeg. Use
  when asked to generate music, themes, jingles, or background tracks with Flow
  Music.
---

# Driving Google Flow Music

Generate original instrumental music and themes via the signed-in web app at
`https://www.flowmusic.app`.

## 1. Rules

- Never sign in, accept terms, buy credits, or click **Publish** / **Share** on
  behalf of the user.
- **Instrumental, original melody:** Avoid franchise, composer, film, or
  character names in prompts. Describe mood, scene, tempo, and instruments.
- **Ask before downloading** unless the user already requested the file (state
  track name, length, and source).
- Check credit balance in the account menu before running a large batch.
- **Be honest about listening:** Agents cannot hear the tracks—inspect them
  structurally with `ffprobe`/`ffmpeg` and leave final musical judgment to the
  user.

## 2. Generate a Track

1. **One session per score:** Keep related tracks (e.g., all cues for a single
   video or project) in the same chat session so phrases like *"the same score"*
   or *"quotes the melody from the first track"* maintain musical continuity.
2. **One message per track:** Generation takes ~40–60 s and produces a card with
   title, length, and style (also saved to the Library).
3. **Pause autoplay immediately:** Tracks often start playing on the user's
   speakers as soon as the card renders.
4. **Iterate with a new message** describing what to change while keeping older
   takes.
5. **Log prompts** (filename, exact prompt, intended placement) if building a
   reusable soundtrack.

### Prompt Templates

**Background underscore:**
> *"A [follow-up] track for the same score, instrumental only, no vocals or
> choir, original melody. Scene: [brief scene]. [Mood]: [3–4 instruments],
> [meter and tempo], [drums or none]. It plays under spoken dialogue, so keep it
> soft and uncluttered, and end quietly. About [N] seconds."*

**Opening theme / sting:**
> *"In the style of an anime opening, instrumental only, no vocals, no choir, no
> humming. Start immediately on the main hook with no slow intro. Lead
> instruments: [instruments]. The first 6 seconds should work on their own as a
> title sting, and finish on a clear accented phrase ending. About 30 seconds."*

Generated lengths typically match requested durations closely (e.g., 30 s, 45 s,
60–75 s, 120 s).

## 3. Capture & Download the Audio File

If the track menu's **Download** button (M4A/WAV/MP3/stems) does not trigger a
browser file download, extract the direct `.m4a` stream URL from performance
resource entries **after playing the track for ~4 seconds and pausing**:

```js
performance.getEntriesByType('resource')
  .map(r => r.name)
  .filter(n => /clips\/.*\.m4a/.test(n))
  .map(n => n.split('?')[0])
  .filter((v, i, a) => a.indexOf(v) === i);
```

Stream format is typically AAC, 48 kHz stereo (~108 kbit/s, ~-14 LUFS). Match
URLs to track titles by duration (`ffprobe`), then download with `curl`:

```bash
curl -sS -f -o ./outputs/track_name.m4a "<MEDIA_URL>"
```

## 4. Technical Check (Without Listening)

```bash
# Exact duration
ffprobe -v error -show_entries format=duration -of csv=p=0 ./outputs/track_name.m4a

# Integrated loudness & loudness range
ffmpeg -hide_banner -nostats -i ./outputs/track_name.m4a \
  -af ebur128=framelog=quiet -f null - 2>&1 | grep -E " I:|LRA:"

# Log-frequency spectrogram for visual inspection
ffmpeg -v error -y -i ./outputs/track_name.m4a \
  -lavfi showspectrumpic=s=1600x700:scale=log:fscale=log ./outputs/track_spec.png
```

Check for:
- Leading silence or very quiet intros
- Clear section changes / swells (vertical steps in the spectrogram)
- Clean phrase dips suitable for trimming or fading under dialogue

## 5. Disclosure Note

Check current Google / Flow Music terms before commercial use. Do not represent
AI-generated music as human-made.
