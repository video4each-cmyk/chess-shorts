# Eski videolardaki muzigi kaldirir, hamle seslerini korur. Her video bir kez islenir.
import json, os, subprocess, wave
import numpy as np

REPO = os.environ["GITHUB_REPOSITORY"]
SR = 44100

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout

def effects(duration):
    au = np.zeros(int(SR * duration))
    def add(t, sig):
        i = int(t * SR); n = min(len(sig), len(au) - i); au[i:i+n] += sig[:n]
    def note(f, d, vol, dec):
        x = np.arange(int(d * SR)) / SR
        return vol * np.sin(2*np.pi*f*x) * np.exp(-x*dec) * np.minimum(1, x*200)
    step = 4 if duration > 27 else 2.8
    for n in range(3):
        st = 15.5 + n * step
        add(st, note(400, 0.15, 0.12, 20))
        t = st + 0.9
        add(t, note(110, 0.35, 0.6, 12) + note(880, 0.35, 0.25, 14))
        if n == 2:
            for j, f in enumerate([523, 659, 784, 1047]):
                add(t + 0.2 + j*0.13, note(f, 0.9, 0.25, 3))
    with wave.open("fx.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(au, -1, 1) * 32767).astype(np.int16).tobytes())

def strip(src, dst):
    d = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src))
    effects(d)
    run("ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", "fx.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-shortest", dst)

if __name__ == "__main__":
    for r in json.loads(run("gh", "api", f"repos/{REPO}/releases?per_page=100")):
        tag = r["tag_name"]
        if (r.get("name") or "").endswith("nomusic") or not r["assets"]:
            continue
        run("curl", "-sfL", "-o", "old.mp4", r["assets"][0]["browser_download_url"])
        strip("old.mp4", "short.mp4")
        run("gh", "release", "upload", tag, "short.mp4", "--clobber")
        run("gh", "release", "edit", tag, "--title", tag.replace("puzzle-", "") + " nomusic")
        print("Muzik kaldirildi:", tag)
