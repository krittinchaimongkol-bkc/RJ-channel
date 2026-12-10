#!/usr/bin/env python3
"""Build a Shorts video from <video_dir>/scenes.py.

scenes.py defines:
  META = dict(theme="" | "mourning", source="ที่มา shown on screen", out="name.mp4")
  SCENES = [dict(narration=..., subs=[...], card=dict(kind=..., ...)), ...]
Card kinds: hero, stat, year, list, grid, timeline, question, quote, cta.
For list/grid items (str) or timeline items [time, label, match_word], items light up when
their text (or match_word) is spoken.

Usage: python3 make.py <video_dir> [--preview]
  re-uses audio/sNN.wav if present; delete to regenerate.
  --preview: no TTS (silent audio timed from the script length) -> <out>_preview.mp4, for checking layout.
  Frames render with node+render.js when node is installed, otherwise with Python Playwright.
"""
import json, os, re, shutil, subprocess, sys, urllib.request, importlib.util
PREVIEW = "--preview" in sys.argv

TOOLS = os.path.dirname(os.path.abspath(__file__))
VOICE = "jucSqawHKM1rUNf78oZQ"  # ElevenLabs "Duang - Deep, Engaging Storyteller"
SETTINGS = {"stability": 0.45, "similarity_boost": 0.8, "style": 0.30, "speed": 1.0}  # smoother, more emotional
GAP, TAIL = 0.15, 1.2

vdir = os.path.abspath(sys.argv[1]); os.chdir(vdir)
spec = importlib.util.spec_from_file_location("scenes", "scenes.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SCENES, META = m.SCENES, getattr(m, "META", {})
OUT = META.get("out", os.path.basename(vdir) + ".mp4")
if PREVIEW: OUT = OUT.replace(".mp4", "_preview.mp4")
ADIR = "audio_preview" if PREVIEW else "audio"

def run(cmd): return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
def dur(f): return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
def api(path, body=None, files=None):
    req = urllib.request.Request("https://api.elevenlabs.io" + path, data=json.dumps(body).encode(),
                                 headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "dummy"), "Content-Type": "application/json"})
    return urllib.request.urlopen(req).read()

# 1. TTS per scene
os.makedirs(ADIR, exist_ok=True)
for i, s in enumerate(SCENES):
    wav = f"{ADIR}/s{i:02d}.wav"
    if os.path.exists(wav): continue
    if PREVIEW:  # ~13 Thai characters per second of narration
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
             "-t", f"{max(len(s['narration']) / 13, 1.5):.2f}", wav]); continue
    body = {"text": s["narration"], "model_id": "eleven_v4", "language_code": "th", "voice_settings": SETTINGS,
            "previous_text": SCENES[i-1]["narration"] if i else None,
            "next_text": SCENES[i+1]["narration"] if i+1 < len(SCENES) else None}
    open(f"audio/s{i:02d}.mp3", "wb").write(api(f"/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128", body))
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"audio/s{i:02d}.mp3", "-ar", "44100", "-ac", "1", wav])
    print("tts", wav, flush=True)

# 2. Timeline
norm = lambda x: re.sub(r"[\s“”\"'.,()✦*…!?]", "", x)  # '*' marks highlighted words in subs
frames, t0, spans = [], 0.0, []
for i, s in enumerate(SCENES):
    d = dur(f"{ADIR}/s{i:02d}.wav"); lead, speak = 0.15, d - 0.35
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
    d = json.load(open(j, encoding="utf-8"))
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
json.dump(dict(frames=frames, total=t0, scenes=SCENES, meta=META, modes=modes, credits=credits), open("timeline.json", "w", encoding="utf-8"), ensure_ascii=False)

# 3. Narration track
n = len(SCENES); cmd = ["ffmpeg", "-y", "-loglevel", "error"]
for i in range(n): cmd += ["-i", f"{ADIR}/s{i:02d}.wav"]
filt = "".join(f"[{i}:a]apad=pad_dur={GAP if i < n-1 else TAIL}[a{i}];" for i in range(n))
filt += "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11[out]"
run(cmd + ["-filter_complex", filt, "-map", "[out]", "-ar", "44100", "narration.wav"])

# 4. Overlay frames (transparent) + base.png
def render_py():  # same output as render.js, for machines without node
    from playwright.sync_api import sync_playwright
    tl = json.load(open("timeline.json", encoding="utf-8")); meta = tl["meta"]
    args = [meta.get("theme", ""), meta.get("source", ""), meta.get("tag", "")]
    shutil.rmtree("frames", ignore_errors=True); os.makedirs("frames")
    with sync_playwright() as pw:
        b = pw.chromium.launch(); p = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        p.goto("file:///" + os.path.join(TOOLS, "template.html").replace("\\", "/")); p.evaluate("document.fonts.ready")
        p.evaluate("([t,s,g])=>setMeta(t,s,'base',g)", args); p.screenshot(path="base.png")
        p.evaluate("([t,s,g])=>setMeta(t,s,'ov',g)", args)
        out = []
        for i, f in enumerate(tl["frames"]):
            p.evaluate("([c,s,pr,st,m,cr])=>render(c,s,pr,st,m,cr)", [tl["scenes"][f["scene"]]["card"], f["sub"],
                       (f["start"] + f["dur"]) / tl["total"], f["step"], tl["modes"][f["scene"]], tl["credits"][f["scene"]]])
            p.evaluate("document.fonts.ready")
            prev = tl["frames"][i - 1] if i else None
            new_scene = not prev or prev["scene"] != f["scene"]; new_sub = new_scene or prev["sub"] != f["sub"]
            hold = f["dur"]
            if new_sub and f["dur"] > 0.4:
                for k, pp in enumerate([0.25, 0.5, 0.7, 0.85, 0.95]):
                    p.evaluate("([pp,ns])=>anim(pp,ns)", [pp, new_scene])
                    fa = f"frames/f{i:03d}_{k}.png"; p.screenshot(path=fa, omit_background=True)
                    out.append(f"file '{fa}'\nduration 0.0333\n"); hold -= 1 / 30
                p.evaluate("()=>anim(1,true)")
            fn = f"frames/f{i:03d}.png"; p.screenshot(path=fn, omit_background=True)
            out.append(f"file '{fn}'\nduration {hold:.3f}\n")
        out.append(f"file 'frames/f{len(tl['frames']) - 1:03d}.png'\n")
        open("frames.txt", "w").write("".join(out)); b.close()
if shutil.which("node") and shutil.which("bash"):
    run(["bash", "-c", f"rm -rf frames && NODE_PATH=$(npm root -g) node {TOOLS}/render.js {TOOLS}/template.html"])
else:
    render_py()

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
        # photo box 1080x720 at y=640 (matches --MEDIA_T/--MEDIA_H in template.html), over a blurred,
        # darkened full-screen copy of the same photo instead of an empty background
        W, H = 1080, 720
        fc = (f"[1:v]split[s1][s2];"
              f"[s1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:3,"
              f"eq=brightness=-0.28:saturation=0.75[blur];"
              f"[s2]scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='{z}':{pan}:d={N}:s={W}x{H}:fps=30[m];[blur][m]overlay=0:640,format=yuv420p")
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
