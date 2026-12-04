#!/usr/bin/env python3
"""Record a scripted demo with Playwright and render it with ffmpeg.

Record:
  record_demo.py --url https://app.example --shots shots.json --out raw.webm [--size 1920x1080]
Render:
  record_demo.py --render --video raw.webm [--audio voice.mp3] [--srt captions.srt] --out demo.mp4

shots.json: [{"action": "goto|click|fill|press|wait|scroll|hover", "selector": "...",
              "value": "...", "hold_ms": 1500}]
Needs: pip install playwright && playwright install chromium ; ffmpeg on PATH.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile


def record(url, shots_path, out, size):
    from playwright.sync_api import sync_playwright
    w, h = (int(x) for x in size.lower().split("x"))
    with open(shots_path, encoding="utf-8") as f:
        shots = json.load(f)
    vid_dir = tempfile.mkdtemp(prefix="demo-")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": w, "height": h},
                                  record_video_dir=vid_dir, record_video_size={"width": w, "height": h})
        page = ctx.new_page()
        open_page(page, url)
        page.wait_for_timeout(1500)
        for i, s in enumerate(shots):
            a, sel, val = s.get("action"), s.get("selector"), s.get("value")
            try:
                if a == "goto":
                    open_page(page, val or url)
                elif a == "click":
                    page.locator(sel).first.click()
                elif a == "fill":
                    page.locator(sel).first.click()
                    page.locator(sel).first.press_sequentially(val or "", delay=60)
                elif a == "press":
                    page.keyboard.press(val)
                elif a == "hover":
                    page.locator(sel).first.hover()
                elif a == "scroll":
                    page.mouse.wheel(0, int(val or 600))
                elif a == "wait":
                    if sel:
                        page.locator(sel).first.wait_for(timeout=int(val or 15000))
                page.wait_for_timeout(int(s.get("hold_ms", 1500)))
            except Exception as e:  # stop and report the broken shot
                print(f"shot {i} ({a} {sel}) failed: {e}", file=sys.stderr)
                ctx.close()
                browser.close()
                sys.exit(2)
        video = page.video
        ctx.close()
        browser.close()
        src = video.path()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    shutil.move(src, out)
    shutil.rmtree(vid_dir, ignore_errors=True)
    print(f"recorded {out}")


def media_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def open_page(page, url):
    page.goto(url, wait_until="load")
    try:   # apps with websockets or polling never go fully idle
        page.wait_for_load_state("networkidle", timeout=5000)
    except Exception:
        pass


def render(video, audio, srt, out):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found")
    cmd = ["ffmpeg", "-y", "-i", video]
    if audio:
        cmd += ["-i", audio]
    vf = "fps=30,format=yuv420p"
    if audio:
        short = media_seconds(audio) - media_seconds(video)
        if short > 0:   # hold the last frame so the narration is never cut
            vf = f"tpad=stop_mode=clone:stop_duration={short:.2f},{vf}"
    if srt:
        vf = f"subtitles={srt}:force_style='FontSize=22,Outline=1',{vf}"
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-movflags", "+faststart"]
    if audio:
        # apad pads short narration with silence; -shortest then ends with the (padded) video
        cmd += ["-map", "0:v:0", "-map", "1:a:0", "-af", "apad", "-c:a", "aac", "-b:a", "160k", "-shortest"]
    else:
        cmd += ["-an"]
    cmd.append(out)
    subprocess.run(cmd, check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", out], capture_output=True, text=True).stdout.strip()
    print(f"rendered {out} duration={dur}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--url")
    ap.add_argument("--shots")
    ap.add_argument("--video")
    ap.add_argument("--audio")
    ap.add_argument("--srt")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.render:
        if not a.video:
            sys.exit("--video required for --render")
        render(a.video, a.audio, a.srt, a.out)
    else:
        if not (a.url and a.shots):
            sys.exit("--url and --shots required to record")
        record(a.url, a.shots, a.out, a.size)


if __name__ == "__main__":
    main()
