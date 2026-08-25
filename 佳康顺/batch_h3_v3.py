#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量生成选题文件中的全部任务（提交+轮询+下载），带断点续传和网络重试"""
import base64
import json
import os
import re
import sys
import time

import requests

BASE_URL = "https://autodl.art"
WORKFLOW_ID = "minimax_h3_lightx2v_v5"
RESOLUTION = "1080p竖"
DURATION = 10
IDEAS_FILE = sys.argv[1] if len(sys.argv) > 1 else "cankao/小飞燕10选题v3.txt"
OUT_PREFIX = sys.argv[2] if len(sys.argv) > 2 else "video"

def load_env():
    if os.path.exists(".env"):
        with open(".env", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("AUTODL_API_KEY"):
                    return line.split("=", 1)[1].strip()
    return os.environ.get("AUTODL_API_KEY", "")

KEY = load_env()

def data_url(path, mime):
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"

def read_ideas(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().strip().splitlines()
    ideas = []
    i = 0
    while i < len(lines):
        m = re.match(r"^(\d+)\.\s*(.+)$", lines[i].strip())
        if m:
            title = m.group(2).strip()
            prompt = lines[i+1].strip() if i+1 < len(lines) else ""
            ideas.append({"num": int(m.group(1)), "title": title, "prompt": prompt})
            i += 2
        else:
            i += 1
    return ideas

def submit(prompt, img0, img1):
    url = f"{BASE_URL}/api/v1/comfyui/comfyui_workflow/{WORKFLOW_ID}"
    payload = {"duration": DURATION, "prompt": prompt, "ref_image_0": img0, "ref_image_1": img1, "resolution": RESOLUTION}
    r = requests.post(url, headers={"Authorization": KEY}, json=payload, timeout=60)
    body = r.json()
    if body.get("code") != "Success":
        raise RuntimeError(f"提交失败: {body.get('msg') or body}")
    return body["data"]["task_id"]

def query(task_id):
    url = f"{BASE_URL}/api/v1/comfyui/comfyui_workflow/result/{task_id}"
    for attempt in range(5):
        try:
            r = requests.get(url, headers={"Authorization": KEY}, timeout=30)
            return r.json().get("data", {})
        except Exception:
            time.sleep(10)
    raise RuntimeError(f"查询失败 {task_id}")

def main():
    ideas = read_ideas(IDEAS_FILE)
    print(f"解析到 {len(ideas)} 个选题")
    img0 = data_url("cankao/1.jpg", "image/jpeg")
    img1 = data_url("cankao/2.jpg", "image/jpeg")

    state_file = "batch_state_v3.json"
    tasks = []
    if os.path.exists(state_file):
        with open(state_file, encoding="utf-8") as f:
            tasks = json.load(f)
        print(f"恢复已有任务 {len(tasks)} 个")

    for idea in ideas:
        if idea["num"] in {t["num"] for t in tasks}:
            continue
        print(f"提交 #{idea['num']} {idea['title']} ...", flush=True)
        tid = submit(idea["prompt"], img0, img1)
        tasks.append({"num": idea["num"], "title": idea["title"], "task_id": tid})
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(tasks, f, ensure_ascii=False, indent=2)
        time.sleep(1)

    os.makedirs(OUT_PREFIX, exist_ok=True)
    pending = {t["task_id"]: t for t in tasks}
    while pending:
        for tid in list(pending):
            data = query(tid)
            status = data.get("status", "")
            t = pending[tid]
            print(f"  #{t['num']} {t['title']}: {status} 耗时={data.get('duration')}s", flush=True)
            if status == "SUCCESS":
                url = data["results"][0]["url"]
                fname = os.path.join(OUT_PREFIX, f"小飞燕{t['num']:02d}_{t['title']}.mp4")
                for attempt in range(4):
                    try:
                        r = requests.get(url, timeout=180)
                        if r.status_code == 200:
                            break
                    except Exception:
                        time.sleep(10)
                with open(fname, "wb") as f:
                    f.write(r.content)
                print(f"    ✅ 下载: {fname} ({len(r.content)/1024/1024:.1f}MB)", flush=True)
                del pending[tid]
            elif status in ("FAILED", "ERROR", "CANCELLED"):
                print(f"    ❌ 失败: {data}", flush=True)
                del pending[tid]
        if pending:
            time.sleep(20)

    os.remove(state_file)
    print("全部完成")

if __name__ == "__main__":
    main()
