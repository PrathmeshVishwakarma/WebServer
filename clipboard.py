import json
import os

CLIP_FILE = "clips.json"
def load_clips():
    if os.path.exists(CLIP_FILE):
        with open(CLIP_FILE, "r") as f:
            try:
                return json.load(f)
            except:
                return []
    return []

def save_clips(clips):
    with open(CLIP_FILE, "w") as f:
        json.dump(clips, f)