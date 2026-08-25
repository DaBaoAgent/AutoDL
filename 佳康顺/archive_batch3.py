#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""归档 video_batch3 → video/子目录（成片+发布信息）"""
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "video_batch3")
DST = os.path.join(ROOT, "video")

PUBLISH = {}
with open(os.path.join(ROOT, "cankao", "小飞燕发布信息v3.txt"), encoding="utf-8") as f:
    cur = None
    for line in f.read().strip().splitlines():
        m = re.match(r"^(\d+)\s+(.+)$", line.strip())
        if m:
            cur = int(m.group(1))
            PUBLISH[cur] = {"title": "", "topics": []}
        elif line.startswith("标题："):
            PUBLISH[cur]["title"] = line[3:].strip()
        elif line.startswith("话题："):
            PUBLISH[cur]["topics"] = [t.strip() for t in line[3:].strip().split()]

count = 0
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".mp4"):
        continue
    m = re.match(r"^小飞燕(\d+)_(.+)\.mp4$", f)
    if not m:
        continue
    num = int(m.group(1))
    title = m.group(2)
    subdir = os.path.join(DST, f"{num:02d}_{title}")
    os.makedirs(subdir, exist_ok=True)
    shutil.move(os.path.join(SRC, f), os.path.join(subdir, f))
    info = PUBLISH.get(num)
    if info:
        with open(os.path.join(subdir, "发布信息.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"【爆款标题】{info['title']}\n【话题】{' '.join(info['topics'])}\n")
    print(f"📁 {subdir}")
    count += 1
print(f"\n归档 {count} 个视频")
if os.path.exists(SRC) and not os.listdir(SRC):
    os.rmdir(SRC)
