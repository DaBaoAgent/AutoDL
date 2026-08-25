#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""云健音色（edge-tts 免费云 TTS）配音服务：预设音色 / 试听 / 批量配音

弃用 GPT-SoVITS 本地配音（2026-08-25 用户决定）：
- 引擎: Microsoft Edge TTS（免费、无需 key、无需本地服务）
- 默认音色: 云健 zh-CN-YunjianNeural（旧版 gen_voiceover.py 同款，S1-S9 已验证）
- 接口保持与旧 tts_client 兼容: service_status / start_service / list_voices /
  clone_voice / _tts_sync / dub_text（app.py / tasks.py 无需改动）
- 音色卡: id 与 ref_audio 均为 edge-tts voice 名，prompt_text 为中文描述
"""
import asyncio
import json
import re
import subprocess
import time
import uuid
from pathlib import Path

from config import FFMPEG, TTS_DIR, UPLOAD_DIR, VOICES_DIR

# ---------- 预设音色（微软免费云音色）----------

PRESET_VOICES = [
    {"id": "zh-CN-YunjianNeural", "name": "云健", "gender": "男",
     "prompt_text": "云健 · 微软免费云音色 · 沉稳男声（默认，S1-S9 同款）"},
    {"id": "zh-CN-YunxiNeural", "name": "云希", "gender": "男",
     "prompt_text": "云希 · 微软免费云音色 · 阳光青年男声"},
    {"id": "zh-CN-YunyangNeural", "name": "云扬", "gender": "男",
     "prompt_text": "云扬 · 微软免费云音色 · 新闻播报男声"},
    {"id": "zh-CN-YunfengNeural", "name": "云枫", "gender": "男",
     "prompt_text": "云枫 · 微软免费云音色 · 浑厚男声"},
    {"id": "zh-CN-XiaoxiaoNeural", "name": "晓晓", "gender": "女",
     "prompt_text": "晓晓 · 微软免费云音色 · 温暖女声"},
    {"id": "zh-CN-XiaoyiNeural", "name": "晓伊", "gender": "女",
     "prompt_text": "晓伊 · 微软免费云音色 · 活泼女声"},
    {"id": "zh-CN-XiaochenNeural", "name": "晓辰", "gender": "女",
     "prompt_text": "晓辰 · 微软免费云音色 · 知性女声"},
    {"id": "zh-CN-liaoning-XiaobeiNeural", "name": "晓北", "gender": "女",
     "prompt_text": "晓北 · 微软免费云音色 · 东北话女声"},
]


def _preset_card(v: dict) -> dict:
    """预设音色 → 兼容音色卡（id/ref_audio 均为 edge-tts voice 名）"""
    return {
        "id": v["id"], "name": v["name"],
        "ref_audio": v["id"], "prompt_text": v["prompt_text"],
        "preset": True, "created": "edge-tts 预设",
    }


def _voice_name(voice: dict) -> str:
    """从音色卡取 edge-tts voice 名（兼容 id 或 ref_audio 字段）"""
    return str(voice.get("id") or voice.get("ref_audio") or "zh-CN-YunjianNeural")


def _rate(speed: float) -> str:
    """speed(1.0=原速) → edge-tts rate 百分比。旧版云健用 -20%（0.8x）"""
    return f"{int(round((speed - 1.0) * 100)):+d}%"


def _edge_save(text: str, voice_name: str, rate: str, mp3: Path):
    """edge-tts 合成（异步包装 + 超时 + 重试）"""
    import edge_tts

    async def _run():
        communicate = edge_tts.Communicate(text, voice_name, rate=rate)
        await asyncio.wait_for(communicate.save(str(mp3)), timeout=120)

    for attempt in range(3):
        try:
            asyncio.run(_run())
            if mp3.exists() and mp3.stat().st_size > 100:
                return
        except Exception as e:  # 网络抖动/超时
            if attempt == 2:
                raise RuntimeError(f"edge-tts 合成失败(3次重试): {e}")
            time.sleep(3)


# ---------- 服务状态（edge-tts 无本地服务，恒在线）----------

def service_status() -> dict:
    return {"running": True, "engine": "edge-tts(云健)", "port": "-",
            "note": "免费云音色，无需本地服务"}


def start_service() -> dict:
    return service_status()


# ---------- 音色库 ----------

def list_voices() -> list[dict]:
    voices = [_preset_card(v) for v in PRESET_VOICES]
    # 兼容旧克隆音色卡（若有），id 非 edge-tts 名的跳过
    if VOICES_DIR.exists():
        for d in sorted(VOICES_DIR.iterdir()):
            f = d / "voice.json"
            if f.exists():
                try:
                    card = json.loads(f.read_text(encoding="utf-8"))
                    if card.get("id", "").startswith("zh-CN-"):
                        voices.append(card)
                except (json.JSONDecodeError, OSError):
                    continue
    return voices


def clone_voice(audio_path: Path, name: str, prompt_text: str = "") -> dict:
    """兼容接口：edge-tts 无需克隆，上传音频归档后返回默认云健音色卡"""
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip() or f"音色{uuid.uuid4().hex[:4]}"
    vdir = VOICES_DIR / name
    vdir.mkdir(parents=True, exist_ok=True)
    (vdir / "source_audio").write_bytes(audio_path.read_bytes())  # 归档参考
    card = _preset_card(PRESET_VOICES[0])
    card["note"] = "edge-tts 为预设免费云音色，上传音频仅作归档；合成统一用预设音色"
    (vdir / "voice.json").write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    return card


# ---------- 合成 ----------

def _tts_sync(text: str, ref_audio: str = "", prompt_text: str = "",
              speed: float = 1.0, out_path: Path = None) -> Path:
    """合成一段音频 → wav。ref_audio 参数即 edge-tts 音色名（兼容旧签名）"""
    out_path = out_path or (TTS_DIR / f"tts_{uuid.uuid4().hex[:8]}.wav")
    voice_name = ref_audio if ref_audio and str(ref_audio).startswith("zh-CN-") \
        else "zh-CN-YunjianNeural"
    tmp_mp3 = TTS_DIR / f"_edge_{uuid.uuid4().hex[:8]}.mp3"
    try:
        _edge_save(text, voice_name, _rate(speed), tmp_mp3)
        subprocess.run([str(FFMPEG), "-y", "-i", str(tmp_mp3), "-ar", "44100",
                        "-ac", "1", "-c:a", "pcm_s16le", str(out_path)],
                       capture_output=True, check=True)
    finally:
        tmp_mp3.unlink(missing_ok=True)
    return out_path


def split_text(text: str, max_chars: int = 180) -> list[str]:
    """按句切分，长句按 max_chars 硬切"""
    text = re.sub(r"\s+", "", text)
    sentences = [s for s in re.split(r"(?<=[。！？!?；;])", text) if s]
    chunks, cur = [], ""
    for s in sentences:
        if len(s) > max_chars:
            for i in range(0, len(s), max_chars):
                chunks.append(s[i:i + max_chars])
            continue
        if cur and len(cur) + len(s) > max_chars:
            chunks.append(cur)
            cur = s
        else:
            cur += s
    if cur:
        chunks.append(cur)
    return chunks


def dub_text(text: str, voice: dict, speed: float = 1.0, tag: str = "dub") -> Path:
    """整段文案配音：分段合成 → 拼接 → 返回 wav 路径"""
    segs = split_text(text)
    if not segs:
        raise RuntimeError("配音文案为空")
    voice_name = _voice_name(voice)
    parts = []
    for i, seg in enumerate(segs):
        p = TTS_DIR / f"{tag}_{i:02d}.wav"
        _tts_sync(seg, voice_name, "", speed, p)
        parts.append(p)
    out = TTS_DIR / f"{tag}_full.wav"
    concat = TTS_DIR / f"{tag}_list.txt"
    concat.write_text("\n".join(f"file '{p.as_posix()}'" for p in parts), encoding="utf-8")
    subprocess.run([str(FFMPEG), "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-c:a", "pcm_s16le", str(out)], capture_output=True, check=True)
    concat.unlink(missing_ok=True)
    return out
