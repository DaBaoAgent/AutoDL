#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""归档：把 video/ 下的小飞燕成片按子目录归纳，每个子目录=成片+发布信息txt"""
import os
import re
import shutil

VIDEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "video")

# 发布信息映射：选题序号 -> (标题, [5个话题])
PUBLISH = {}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cankao", "小飞燕发布信息.txt"), encoding="utf-8") as f:
    lines = f.read().strip().splitlines()
cur = None
for line in lines:
    m = re.match(r"^(\d+)\s+(.+)$", line.strip())
    if m and not line.startswith("标题") and not line.startswith("话题"):
        cur = int(m.group(1))
        PUBLISH[cur] = {"title": "", "topics": []}
    elif line.startswith("标题："):
        PUBLISH[cur]["title"] = line[3:].strip()
    elif line.startswith("话题："):
        PUBLISH[cur]["topics"] = [t.strip() for t in line[3:].strip().split() if t.strip()]

def main():
    # 收集 video/ 下的 mp4
    mp4s = [f for f in os.listdir(VIDEO_DIR) if f.endswith(".mp4")]
    print(f"video/ 下找到 {len(mp4s)} 个视频:")
    for f in mp4s:
        print("  ", f)

    # V3成片（高铁站）单独处理 -> 11
    v3 = [f for f in mp4s if "v3" in f or "轮椅高铁站" in f]
    others = [f for f in mp4s if f not in v3]

    made = []
    # 处理 01-10 选题
    for f in sorted(others):
        m = re.match(r"^小飞燕(\d+)_(.+)\.mp4$", f)
        if not m:
            continue
        num = int(m.group(1))
        title_short = m.group(2)
        subdir = os.path.join(VIDEO_DIR, f"{num:02d}_{title_short}")
        os.makedirs(subdir, exist_ok=True)
        # 移动视频
        src = os.path.join(VIDEO_DIR, f)
        dst = os.path.join(subdir, f)
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.move(src, dst)
        # 写发布信息
        info = PUBLISH.get(num)
        if info:
            txt = f"【爆款标题】{info['title']}\n【话题】{' '.join(info['topics'])}\n"
            with open(os.path.join(subdir, "发布信息.txt"), "w", encoding="utf-8") as fh:
                fh.write(txt)
        made.append(subdir)

    # V3 成片 -> 11_高铁站成片
    for f in v3:
        subdir = os.path.join(VIDEO_DIR, "11_高铁站成片")
        os.makedirs(subdir, exist_ok=True)
        src = os.path.join(VIDEO_DIR, f)
        dst = os.path.join(subdir, "高铁站成片_1080p竖_10s.mp4")
        if os.path.exists(dst):
            os.remove(dst)
        shutil.move(src, dst)
        info = PUBLISH.get(11)
        if info:
            txt = f"【爆款标题】{info['title']}\n【话题】{' '.join(info['topics'])}\n"
            with open(os.path.join(subdir, "发布信息.txt"), "w", encoding="utf-8") as fh:
                fh.write(txt)
        made.append(subdir)

    print("\n=== 归档结果 ===")
    for d in made:
        print(f"📁 {d}")
        for f in sorted(os.listdir(d)):
            print(f"    {f}")

if __name__ == "__main__":
    main()
