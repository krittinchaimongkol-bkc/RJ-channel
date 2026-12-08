#!/usr/bin/env python3
"""Build a Shorts video from <video_dir>/scenes.py.

scenes.py defines:
  META = dict(theme="" | "mourning", source="ที่มา shown on screen", out="name.mp4")
  SCENES = [dict(narration=..., subs=[...], card=dict(kind=..., ...)), ...]
Card kinds: hero, stat, year, list, grid, timeline, question, quote, cta.
For list/grid items (str) or timeline items [time, label, match_word], items light up when
their text (or match_word) is spoken.

Usage: python3 make.py <video_dir>   (re-uses audio/sNN.wav if present; delete to regenerate)
"""
import json, os, re, subprocess, sys, urllib.request, importlib.util

TOOLS = os.path.dirname(os.path.abspath(__file__))
VOICE = "jucSqawHKM1rUNf78oZQ"  # ElevenLabs "Duang - Deep, Engaging Storyteller"
SETTINGS = {"stability": 0.6, "similarity_boost": 0.8, "style": 0.15, "speed": 0.95}
GAP, TAIL = 0.35, 1.2

vdir = os.path.abspath(sys.argv[1]); os.chdir(vdir)
spec = importlib.util.spec_from_file_location("scenes", "scenes.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SCENES, META = m.SCENES, getattr(m, "META", {})
OUT = META.get("out", os.path.basename(vdir) + ".mp4")

def run(cmd): return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
def dur(f): return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
def api(path, body=None, files=None):
    req = urllib.request.Request("https://api.elevenlabs.io" + path, data=json.dumps(body).encode(),
                                 headers={"xi-api-key": "dummy", "Content-Type": "application/json"})
    return urllib.request.urlopen(req).read()

# 1. TTS per scene
os.makedirs("audio", exist_ok=True)
for i, s in enumerate(SCENES):
    wav = f"audio/s{i:02d}.wav"
    if os.path.exists(wav): continue
    body = {"text": s["narration"], "model_id": "eleven_v4", "language_code": "th", "voice_settings": SETTINGS,
            "previous_text": SCENES[i-1]["narration"] if i else None,
            "next_text": SCENES[i+1]["narration"] if i+1 < len(SCENES) else None}
    open(f"audio/s{i:02d}.mp3", "wb").write(api(f"/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128", body))
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"audio/s{i:02d}.mp3", "-ar", "44100", "-ac", "1", wav])
    print("tts", wav, flush=True)

# 2. Timeline
norm = lambda x: re.sub(r"[\s“”\"'.,()✦]", "", x)
frames, t0, spans = [], 0.0, []
for i, s in enumerate(SCENES):
    d = dur(f"audio/s{i:02d}.wav"); lead, speak = 0.15, d - 0.35
    N = norm(s["narration"]); L = len(N)
    lens = [len(norm(x)) for x in s["subs"]]; tot = sum(lens); acc = 0; ev = []
    for k, x in enumerate(s["subs"]):
        ev.append((lead + speak * acc / tot, "sub", k)); acc += lens[k]
    for k, it in enumerate(s["card"].get("items", [])):
        key = norm(it[2] if isinstance(it, list) and len(it) > 2 else (it[1] if isinstance(it, list) else it))
        pos = N.find(key)
        t = lead + speak * pos / L if pos >= 0 else min((ev[-1][0] if ev else 0) + 0.9, d)
        ev.append((t, "item", k + 1))
    ev.sort()
    end = d + (GAP if i < len(SCENES) - 1 else TAIL)
    sub = step = 0; states = [(0.0, 0, 0)]
    for t, kind, v in ev:
        if kind == "sub": sub = v
        else: step = max(step, v)
        states.append((t, sub, step))
    for j, (t, su, st) in enumerate(states):
        nt = states[j+1][0] if j+1 < len(states) else end
        if nt - t >= 0.05: frames.append(dict(scene=i, sub=s["subs"][su], step=st, start=t0 + t, dur=nt - t))
    spans.append((t0, end)); t0 += end
# media per scene: news layout (headline + 1080x900 media box) or full-bleed behind list/grid/timeline cards
def credit_of(path):
    j = path + ".json"
    if not os.path.exists(j): return ""
    d = json.load(open(j))
    if d.get("credit") and "license" not in d or d.get("license") == "news photo, credited": return d["credit"]
    who = re.sub(r"\s+", " ", d.get("artist") or "").strip()[:40]
    return f"ภาพ: {who} / {d.get('license','')} / Wikimedia Commons".replace("ภาพ:  / ", "ภาพ: ")
modes, credits = [], []
for s in SCENES:
    med = s.get("media") or []
    if not med: modes.append(""); credits.append(""); continue
    modes.append("full" if s["card"]["kind"] in ("list", "grid", "timeline") else "news")
    cs = []
    for f in med:
        c = credit_of(f)
        if c and not any(c.split("/")[0][:14] == x.split("/")[0][:14] for x in cs): cs.append(c)
    credits.append(" · ".join(cs))
json.dump(dict(frames=frames, total=t0, scenes=SCENES, meta=META, modes=modes, credits=credits), open("timeline.json", "w"), ensure_ascii=False)

# 3. Narration track
n = len(SCENES); cmd = ["ffmpeg", "-y", "-loglevel", "error"]
for i in range(n): cmd += ["-i", f"audio/s{i:02d}.wav"]
filt = "".join(f"[{i}:a]apad=pad_dur={GAP if i < n-1 else TAIL}[a{i}];" for i in range(n))
filt += "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11[out]"
run(cmd + ["-filter_complex", filt, "-map", "[out]", "-ar", "44100", "narration.wav"])

# 4. Overlay frames (transparent) + base.png
run(["bash", "-c", f"rm -rf frames && NODE_PATH=$(npm root -g) node {TOOLS}/render.js {TOOLS}/template.html"])

# 5. Background track: base + Ken Burns media per scene
os.makedirs("bg", exist_ok=True); segs = []
def seg(i, k, src, d, mode):
    out = f"bg/s{i:02d}_{k}.mp4"; N = max(int(round(d * 30)), 1)
    if not src:
        run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{d:.3f}", "-i", "base.png", "-vf", "fps=30,format=yuv420p",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", out]); return out
    zin = (k % 2 == 0)  # alternate zoom in / zoom out
    z = f"1+0.10*on/{N}" if zin else f"1.10-0.10*on/{N}"
    pan = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    if mode == "news":
        W, H = 1080, 1000
        fc = (f"[1:v]scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='{z}':{pan}:d={N}:s={W}x{H}:fps=30[m];[0:v][m]overlay=0:600,format=yuv420p")
    else:
        W, H = 1080, 1920
        fc = (f"[1:v]scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='{z}':{pan}:d={N}:s={W}x{H}:fps=30,eq=brightness=-0.32:saturation=0.8,gblur=sigma=3[m];"
              f"[0:v][m]overlay=0:0,format=yuv420p")
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-t", f"{d:.3f}", "-i", "base.png",
         "-loop", "1", "-framerate", "30", "-t", f"{d:.3f}", "-i", src, "-filter_complex", fc, "-frames:v", str(N),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30", out]); return out
for i, s in enumerate(SCENES):
    st, d = spans[i]; med = s.get("media") or [None]
    parts = len(med)
    for k, src in enumerate(med):
        segs.append(seg(i, k, src, d / parts, modes[i]))
open("bg/list.txt", "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in segs))
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "bg/list.txt", "-c", "copy", "bg.mp4"])

# 6. Compose: bg + overlay frames + narration (+ music)
music = META.get("music")
amap = ["-map", "2:a"]; afc = ""
extra = []
if music:
    extra = ["-stream_loop", "-1", "-i", f"{TOOLS}/music/{music}.mp3"]; vol = META.get("music_vol", 0.22)
    afc = (f";[3:a]atrim=0:{t0:.2f},afade=t=in:d=1.5,afade=t=out:st={max(t0-2.5,0):.2f}:d=2.5,volume={vol}[m];"
           f"[2:a]asplit[n1][n2];[m][n1]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=500[md];"
           f"[n2][md]amix=inputs=2:normalize=0,alimiter=limit=0.9[a]")
    amap = ["-map", "[a]"]
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "bg.mp4", "-f", "concat", "-safe", "0", "-i", "frames.txt", "-i", "narration.wav", *extra,
     "-filter_complex", "[1:v]fps=30,format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v]" + afc,
     "-map", "[v]", *amap, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k",
     "-shortest", "-movflags", "+faststart", OUT])
print(f"done {OUT} {dur(OUT):.1f}s, {len(frames)} frames, {len(segs)} bg segments")
