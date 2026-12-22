#!/usr/bin/env python3
"""Compare two exports of the same video at N frames per second and list the times that differ.

Usage: python3 compare_exports.py <old.mp4> <new.mp4> [--fps 2] [--threshold 2] [--ffmpeg PATH]

Use after a re-export to confirm that only the fixed places changed. Small text changes can
fall under the threshold, so also check the fixed places with still frames.
"""
import argparse, os, subprocess, tempfile
ap = argparse.ArgumentParser()
ap.add_argument('old'); ap.add_argument('new')
ap.add_argument('--fps', type=float, default=2)
ap.add_argument('--threshold', type=float, default=2)
ap.add_argument('--ffmpeg', default=os.path.expanduser('~/Library/Application Support/vrew/ffmpeg_gpl_vgx_v8/ffmpeg'))
a = ap.parse_args()
W, H = 96, 54; S = W * H
with tempfile.TemporaryDirectory() as d:
    outs = []
    procs = []
    for i, src in enumerate((a.old, a.new)):
        o = os.path.join(d, '%d.raw' % i); outs.append(o)
        procs.append(subprocess.Popen([a.ffmpeg, '-v', 'error', '-i', src, '-vf', 'fps=%g,scale=%d:%d,format=gray' % (a.fps, W, H), '-f', 'rawvideo', o]))
    for p in procs: p.wait()
    x = open(outs[0], 'rb').read(); y = open(outs[1], 'rb').read()
print('frames', len(x) // S, len(y) // S)
for i in range(min(len(x), len(y)) // S):
    p = x[i*S:(i+1)*S]; q = y[i*S:(i+1)*S]
    diff = sum(abs(u - v) for u, v in zip(p, q)) / S
    if diff > a.threshold:
        t = i / a.fps
        print('%d:%04.1f  diff %.1f' % (t // 60, t % 60, diff))
