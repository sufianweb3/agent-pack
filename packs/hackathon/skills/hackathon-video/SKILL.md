---
name: hackathon-video
description: Writes the demo script, records the golden path on the deployed app with Playwright, adds TTS voiceover and captions and renders the final demo or explainer video within the hackathon's length limit. Use in the RECORDING stage.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, video, demo, recording]
    related_skills: [hackathon-tester, hackathon-submitter]
---

# Hackathon Video

Inputs: `spec.md`, `test-artifacts/golden-path.spec.ts`, deployed url, registry `requirements` (video length, platform).
Outputs in `ROOT/hx/<id>/video/`: `script.md`, `shots.json`, `voice.mp3`, `demo.mp4`, `captions.srt`.

## 1. Script (`script.md`)
Length limit from requirements, else `video.default_max_seconds`. Aim 15 seconds under the limit.

| Time | Beat | Content |
|---|---|---|
| 0:00 to 0:10 | Hook | the problem in one sentence with a number or a pain |
| 0:10 to 0:25 | Product | name, one line, who it is for |
| 0:25 to 2:00 | Demo | golden path live, the wow moment by 0:45 |
| 2:00 to 2:30 | Under the hood | architecture in one diagram, sponsor tech named and shown |
| 2:30 to 2:45 | Close | impact, what's next, links |

Write voiceover lines per beat, about 2.3 words per second. Plain words, no hype.

## 2. Shots (`shots.json`)
Convert the golden path into timed steps: `[{"action": "goto|click|fill|wait|scroll", "selector": "...", "value": "...", "hold_ms": 1500, "say": "beat id"}]`. Slow, deliberate actions. Hold on every result for at least 1.5 s.

## 3. Record
```
python3 ROOT/scripts/record_demo.py --url <deployed_url> --shots video/shots.json --out video/raw.webm
```
Fresh profile, 1920x1080, no notifications, demo data seeded, burner wallet on testnet.

## 4. Voice and render
- Voiceover: Hermes TTS tool to `voice.mp3` (or `video.voice: none` for captions only).
- Render:
```
python3 ROOT/scripts/record_demo.py --render --video video/raw.webm --audio video/voice.mp3 --srt video/captions.srt --out video/demo.mp4
```
Uses ffmpeg H.264 `-preset veryfast`, AAC audio, burned in captions.
- Title card and end card with links can be static PNGs made in the app's style.

## 5. Check
Watch duration with ffprobe. Under limit, audio in sync, no secrets or personal data on screen, mock data labeled.

Upload to YouTube or Loom is the owner's job (public posting). Give the PM the file path.

End with the status token.
