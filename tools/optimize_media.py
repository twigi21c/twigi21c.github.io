#!/usr/bin/env python3
"""Optimize images and videos in place (macOS only: uses the built-in `sips`, `avconvert`, `swift`).

    python3 tools/optimize_media.py            # everything under images/ and videos/
    python3 tools/optimize_media.py willow     # only images/willow and videos/willow

Images (.jpg/.jpeg/.png):
  - PNG is converted to JPEG (original removed)
  - resized so the long edge is at most 1920px, re-encoded at JPEG quality 80
  - a 960px-wide copy `<name>-960.jpg` is created for small screens (srcset)
  A file that already has its `-960.jpg` sibling is treated as done and skipped.

Videos (.mp4):
  - re-encoded to 960x540 H.264 (avconvert Preset960x540)
  - a poster frame `<name>.jpg` is extracted
  A video that already has its poster `.jpg` is treated as done and skipped.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX = 1920
SMALL = 960
QUALITY = "80"

POSTER_SWIFT = r"""
import AVFoundation
import AppKit
let a = CommandLine.arguments
let gen = AVAssetImageGenerator(asset: AVAsset(url: URL(fileURLWithPath: a[1])))
gen.appliesPreferredTrackTransform = true
let cg = try! gen.copyCGImage(at: CMTime(seconds: 0.5, preferredTimescale: 600), actualTime: nil)
let rep = NSBitmapImageRep(cgImage: cg)
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.8])!.write(to: URL(fileURLWithPath: a[2]))
"""


def run(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def size(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path],
                         capture_output=True, text=True).stdout.split()
    return int(out[out.index("pixelWidth:") + 1]), int(out[out.index("pixelHeight:") + 1])


def optimize_image(path):
    base, ext = os.path.splitext(path)
    if base.endswith("-" + str(SMALL)):
        return
    if ext.lower() in (".png", ".jpeg"):
        new = base + ".jpg"
        run("sips", "-s", "format", "jpeg", "-s", "formatOptions", QUALITY, path, "--out", new)
        os.remove(path)
        path = new
    small = base + "-%d.jpg" % SMALL
    if os.path.exists(small):
        return
    w, h = size(path)
    args = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", QUALITY]
    if max(w, h) > MAX:
        args += ["-Z", str(MAX)]
    run(*args, path, "--out", path)
    run("sips", "-s", "format", "jpeg", "-s", "formatOptions", QUALITY, "--resampleWidth", str(SMALL), path, "--out", small)
    print("image  ", os.path.relpath(path, ROOT))


def optimize_video(path, swift_file):
    base = os.path.splitext(path)[0]
    poster = base + ".jpg"
    if os.path.exists(poster):
        return
    tmp = base + ".tmp.mp4"
    run("avconvert", "-s", path, "-o", tmp, "-p", "Preset960x540", "--replace")
    if os.path.getsize(tmp) < os.path.getsize(path):
        os.replace(tmp, path)
    else:
        os.remove(tmp)
    run("swift", swift_file, path, poster)
    print("video  ", os.path.relpath(path, ROOT))


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as f:
        f.write(POSTER_SWIFT)
        swift_file = f.name
    try:
        for top in ("images", "videos"):
            start = os.path.join(ROOT, top, only) if only else os.path.join(ROOT, top)
            for dirpath, _, files in os.walk(start):
                for name in sorted(files):
                    p = os.path.join(dirpath, name)
                    ext = os.path.splitext(name)[1].lower()
                    if ext in (".jpg", ".jpeg", ".png") and top == "images":
                        optimize_image(p)
                    elif ext == ".mp4":
                        optimize_video(p, swift_file)
    finally:
        os.remove(swift_file)


if __name__ == "__main__":
    main()
