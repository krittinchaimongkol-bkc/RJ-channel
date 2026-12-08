# เรื่องจริงบ้านเรา: YouTube Shorts channel

A Thai YouTube Shorts channel for older viewers: national pride, the royal family, the military, and recent news explained with fun facts. YouTube channel ID: UCwuAorbXSsjWHMyyUH_VzDQ.

## Content rules (always)
- Cover news only when it can be framed as a behind-the-scenes or "why" story tied to royalty, the military or national pride. **No party politics**, and never take sides.
- Every fact comes from an official or major Thai source (royal schedules, PRD, government, UNESCO, Thai PBS, Thairath, Matichon, Bangkok Biznews and similar). Read the original article; don't rely on search snippets. If a detail can't be confirmed, leave it out.
- Royal topics: use correct ราชาศัพท์, a respectful tone, and no speculation. Mark the ราชาศัพท์ check for the owner in the upload notes.
- During mourning periods, use theme="mourning" and music="solemn", with no hype and no jokes. Emotional is fine (heartfelt), but not sensational.
- Owner's style preference: hooks that grab attention and stir emotion in the first 2 seconds, plus an emotional closing line. Use "ส่งต่อให้คุณพ่อคุณแม่" style calls to action (shares via LINE).
- No reused TV or TikTok footage (copyright). Visuals are original text graphics.
- Write numbers in narration as Thai words so the TTS reads them correctly; subtitles use digits.

## Posting schedule (Bangkok time)
06:30 good news / pride / fun fact · 12:00 timely news explained · 19:00 royal or military behind-the-scenes (strongest).

## Pipeline
- `videos/NN_slug/scenes.py` holds META (theme, music, music_vol, source, out) and SCENES (narration, subs, card). See the docstring in `tools/make.py` for card kinds.
- `bash tools/setup.sh` runs once per fresh container: it installs fonts and generates the music beds if they're missing.
- `python3 tools/make.py videos/NN_slug` runs ElevenLabs TTS (voice Duang `jucSqawHKM1rUNf78oZQ`, model eleven_v4), builds the timeline, renders frames with Chromium and Playwright, and mixes in the music with ffmpeg.
- Verify the narration by sending each `audio/sNN.mp3` to ElevenLabs speech-to-text (scribe_v1, th) and comparing the transcript with the script.
- ElevenLabs auth is injected by the environment's network proxy; send `xi-api-key: dummy`.
- Generated media (audio/, frames/, *.mp4, narration.wav) is git-ignored on main.
- **Daily delivery to the owner's PC:** copy tomorrow's MP4s into `uploads/<YYYY-MM-DD>/` named `HHMM_slug.mp4`, write `uploads/<date>/manifest.json` (list of {file, title ≤100 chars, description, publish_at "YYYY-MM-DD HH:MM" Bangkok, tags [list of YouTube keyword tags, ≤500 chars joined], made_for_kids false, altered_content false}), commit the manifest to main, then run `bash tools/push_media.sh <date>`. This force-pushes an orphan `media` branch. A scheduled task on the owner's laptop fetches the `media` branch at 20:30 Bangkok and schedules the uploads in YouTube Studio. Finish by 20:15 Bangkok. Deliver MP4s to the owner with SendUserFile, along with uploads/UPLOAD_<date>.md containing titles, descriptions, tags, hashtags and sources. Every video gets tags, in both the manifest and the upload sheet.
- ElevenLabs budget: about 1,000 characters per video; the Creator plan allows 243k a month.
