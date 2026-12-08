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
- Generated media (audio/, frames/, *.mp4, narration.wav) is git-ignored. Deliver MP4s to the owner with SendUserFile, along with uploads/UPLOAD_<date>.md containing titles, descriptions, hashtags and sources.
- ElevenLabs budget: about 1,000 characters per video; the Creator plan allows 243k a month.
