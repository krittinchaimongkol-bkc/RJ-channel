#!/usr/bin/env python3
"""Print the photo-credit block for a built video (reads <video_dir>/timeline.json).
Usage: python3 tools/credits.py videos/NN_slug"""
import json, os, sys

def credit_block(vdir):
    tl = json.load(open(os.path.join(vdir, "timeline.json")))
    seen = []
    for c in tl.get("credits", []):
        for part in (c or "").split(" · "):
            part = part.replace("ภาพ: ", "").strip()
            if part and part not in seen: seen.append(part)
    return "ภาพประกอบ: " + " | ".join(seen) if seen else ""

if __name__ == "__main__":
    print(credit_block(sys.argv[1]))
