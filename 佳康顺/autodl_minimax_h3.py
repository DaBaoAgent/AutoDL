#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoDL.Art MiniMax H3 视频生成 API 客户端
=========================================
工作流：H3图生视频-音频同步(可对口型)  minimax_h3_image_audio_to_video
功能：图片 + 音频 -> 对口型动态视频（数字人口播/角色对话/音乐视频）

流程：POST 提交任务 -> GET 轮询状态 -> 下载成片

配置（环境变量或 .env 文件，同目录）：
  AUTODL_API_KEY   必填  Token令牌（https://autodl.art/large-model/tokens 创建，分组选 ComfyUI）

用法示例：
  python autodl_minimax_h3.py -i C:/图.jpg -a C:/音.mp3
  python autodl_minimax_h3.py -i C:/图.jpg -a C:/音.mp3 -r 1080p竖 -d 8 -o 成片.mp4

说明：
  ref_image_0 / ref_audio_0 支持公网URL 或 base64(data URL)，本地文件自动转 base64
  resolution 可选：480p竖、768p竖、1080p竖、480p横、768p横、1080p横（默认768p竖）
  audio_duration：1-15 秒（默认 5）
  价格：480p ¥0.04/秒  768p ¥0.06/秒  1080p ¥0.10/秒
"""
import argparse
import base64
import mimetypes
import os
import sys
import time

import requests

# ---------- 配置 ----------
BASE_URL = "https://autodl.art"
WORKFLOW_ID = "minimax_h3_image_audio_to_video"
API_KEY = os.environ.get("AUTODL_API_KEY", "")

RESOLUTIONS = ["480p竖", "768p竖", "1080p竖", "480p横", "768p横", "1080p横"]
POLL_INTERVAL = 20          # 轮询间隔（秒）
MAX_WAIT = 20 * 60          # 最长等待 20 分钟


def load_env_file(path=".env"):
    """轻量 .env 读取，不依赖 python-dotenv"""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k == "AUTODL_API_KEY":
                os.environ.setdefault(k, v)


def to_data_url(path_or_url: str) -> str:
    """本地文件转 base64 data URL；http(s)/data URL 原样返回"""
    if path_or_url.startswith(("http://", "https://", "data:")):
        return path_or_url
    if not os.path.exists(path_or_url):
        sys.exit(f"错误: 文件不存在: {path_or_url}（可传公网URL，本地文件将自动转base64）")
    mime, _ = mimetypes.guess_type(path_or_url)
    mime = mime or "application/octet-stream"
    with open(path_or_url, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"


def headers():
    if not API_KEY:
        sys.exit("错误: 未设置 AUTODL_API_KEY（https://autodl.art/large-model/tokens 创建，分组选 ComfyUI）")
    return {"Authorization": API_KEY, "Content-Type": "application/json"}


def create_task(image: str, audio: str, resolution: str, duration: int):
    """提交任务，返回 task_id"""
    url = f"{BASE_URL}/api/v1/comfyui/comfyui_workflow/{WORKFLOW_ID}"
    payload = {
        "audio_duration": duration,
        "ref_audio_0": audio,
        "ref_image_0": image,
        "resolution": resolution,
    }
    print(f"[1/3] 提交任务 -> {url}")
    resp = requests.post(url, headers=headers(), json=payload, timeout=60)
    try:
        body = resp.json()
    except ValueError:
        sys.exit(f"提交失败 HTTP {resp.status_code}，非 JSON 响应: {resp.text[:300]}")

    if body.get("code") != "Success":
        sys.exit(f"提交失败: {body.get('msg') or body}")
    data = body.get("data", {})
    task_id = data.get("task_id")
    if not task_id:
        sys.exit(f"响应缺少 task_id: {body}")
    print(f"     task_id={task_id}  status={data.get('status')}")
    return task_id


def query_task(task_id: str) -> dict:
    """GET 查询任务状态，返回 data 字典"""
    url = f"{BASE_URL}/api/v1/comfyui/comfyui_workflow/result/{task_id}"
    resp = requests.get(url, headers=headers(), timeout=60)
    try:
        body = resp.json()
    except ValueError:
        sys.exit(f"查询失败 HTTP {resp.status_code}: {resp.text[:300]}")
    if body.get("code") != "Success":
        sys.exit(f"查询失败: {body.get('msg') or body}")
    return body.get("data", {})


def poll_task(task_id: str) -> str:
    """轮询直到 SUCCESS，返回成片 URL"""
    deadline = time.time() + MAX_WAIT
    while time.time() < deadline:
        data = query_task(task_id)
        status = data.get("status", "")
        print(f"     status={status}  耗时={data.get('duration')}s")
        if status == "SUCCESS":
            results = data.get("results") or []
            for r in results:
                if r.get("type") == "video" and r.get("url"):
                    return r["url"]
            sys.exit(f"任务完成但无视频 URL: {data}")
        if status in ("FAILED", "ERROR", "CANCELLED"):
            sys.exit(f"任务失败: {data}")
        time.sleep(POLL_INTERVAL)
    sys.exit(f"等待超时（{MAX_WAIT//60} 分钟），任务仍在处理: {task_id}")


def download(url: str, out_path: str):
    """下载成片到本地"""
    print(f"[3/3] 下载成片 -> {out_path}")
    resp = requests.get(url, timeout=300, stream=True)
    resp.raise_for_status()
    with open(out_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1 << 16):
            f.write(chunk)
    size_mb = os.path.getsize(out_path) / 1024 / 1024
    print(f"     完成: {out_path} ({size_mb:.1f} MB)")


def main():
    ap = argparse.ArgumentParser(description="AutoDL.Art MiniMax H3 图片+音频对口型视频生成")
    ap.add_argument("-i", "--image", required=True, help="参考图片：公网URL 或本地文件路径")
    ap.add_argument("-a", "--audio", required=True, help="参考音频：公网URL 或本地文件路径 (MP3/WAV/MP4/FLAC)")
    ap.add_argument("-r", "--resolution", default="768p竖", choices=RESOLUTIONS,
                    help="输出分辨率，默认 768p竖")
    ap.add_argument("-d", "--duration", type=int, default=5, choices=range(1, 16),
                    help="音频截取时长 1-15 秒，默认 5")
    ap.add_argument("-o", "--out", default="output.mp4", help="输出文件路径，默认 output.mp4")
    args = ap.parse_args()

    load_env_file()
    global API_KEY
    API_KEY = os.environ.get("AUTODL_API_KEY", "")

    # 本地文件自动转 base64 data URL
    image = to_data_url(args.image)
    audio = to_data_url(args.audio)

    task_id = create_task(image, audio, args.resolution, args.duration)
    print(f"[2/3] 轮询任务状态（每 {POLL_INTERVAL}s，最长 {MAX_WAIT//60} 分钟）...")
    video_url = poll_task(task_id)
    download(video_url, args.out)


if __name__ == "__main__":
    main()
