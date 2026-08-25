# -*- coding: utf-8 -*-
"""成片 v4 最终组装：6镜混合（v4/v4d/v4e）+ 云健旁白逐段对齐 + BGM → 05_成片 v2"""
import asyncio, edge_tts, glob, io, os, subprocess

ROOT = r'D:\自动剪辑\AutoDL'
VDIR = os.path.join(ROOT, '爱优护', '主图视频')
VO_OUT = os.path.join(VDIR, '配音_v4')
OUT = os.path.join(VDIR, 'video')
BGM = os.path.join(ROOT, '爱优护', '大气震撼史诗宣传片.mp3')
BGM_VOLUME = 0.10
FFMPEG = r'C:\Users\xxx13\ffmpeg\ffmpeg-8.1.1-essentials_build\bin\ffmpeg.exe'
FFPROBE = r'C:\Users\xxx13\ffmpeg\ffmpeg-8.1.1-essentials_build\bin\ffprobe.exe'

# 6镜来源（目录, 文件glob）—— 已验收版本
MIX = [
    ('video_v4d', '01_分镜1_行李箱成精了.mp4'),   # first_last 768p 折叠锁定版 -> scale
    ('video_v4',  '02_分镜2_1秒变身.mp4'),
    ('video_v4e', '03_分镜3_一根手指.mp4'),
    ('video_v4',  '04_分镜4_城市快闪.mp4'),
    ('video_v4j', '05_分镜5_魔法定格.mp4'),       # v4j 陡坡+停住版（坡度最明确）
    ('video_v4',  '06_分镜6_享受收尾.mp4'),
]

def probe_dur(fn):
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', fn], capture_output=True)
    return float(r.stdout.decode().strip())

# ---------- 1. 统一分辨率并拼接 ----------
workdir = os.path.join(VDIR, 'video_v4_final')
os.makedirs(workdir, exist_ok=True)
lst = os.path.join(workdir, '_concat.txt')
with open(lst, 'w', encoding='utf-8') as fh:
    for i, (d, fn) in enumerate(MIX):
        src = os.path.join(VDIR, d, fn)
        norm = os.path.join(workdir, 'seg%d.mp4' % (i + 1))
        # 分镜1 是 768p，其余 1080p -> 统一 scale 到 1080x1920
        r = subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', src,
                            '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2',
                            '-c:v', 'libx264', '-crf', '18', '-preset', 'fast', '-an', norm],
                           capture_output=True)
        if r.returncode != 0:
            print('normalize fail %s: %s' % (fn, r.stderr.decode('utf-8', 'replace')[-300:]))
            raise SystemExit(1)
        fh.write("file '%s'\n" % os.path.basename(norm))
base = os.path.join(workdir, '_base_muted.mp4')
r = subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-an', '-c:v', 'copy', base], capture_output=True)
if r.returncode != 0:
    print('concat fail:', r.stderr.decode('utf-8', 'replace')[-300:]); raise SystemExit(1)
dur = probe_dur(base)
print('✅ 拼接 %.1fs' % dur)

# ---------- 2. 旁白 adelay + BGM ----------
vo_files = sorted(glob.glob(os.path.join(VO_OUT, '旁白V4_*.mp3')))
assert len(vo_files) == 6, '旁白段数 != 6: %d' % len(vo_files)
adelay_parts, inputs = [], [FFMPEG, '-y']
for i, f in enumerate(vo_files):
    inputs += ['-i', f]
    adelay_parts.append('[%d:a]adelay=%d:all=1[a%d]' % (i, i * 10000, i))
mix_in = ''.join('[a%d]' % i for i in range(6))
inputs += ['-i', base, '-i', BGM]
fc = (';'.join(adelay_parts) + ';%samix=inputs=6:normalize=0[vo];'
      '[7:a]volume=%s,aloop=loop=-1:size=2e9,atrim=0:%d[bg];'
      '[vo][bg]amix=inputs=2:normalize=0[aout]' % (mix_in, BGM_VOLUME, int(dur)))
final = os.path.join(OUT, '05_轻便侠218_成片_行李箱脑洞_云健配音_60s_v2.mp4')
r = subprocess.run(inputs + ['-filter_complex', fc, '-map', '6:v', '-map', '[aout]',
                             '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                             '-shortest', final], capture_output=True)
if r.returncode != 0:
    print('mix fail:', r.stderr.decode('utf-8', 'replace')[-500:]); raise SystemExit(1)
print('✅ 成片: %s  %.1fs  %.1fMB' % (final, probe_dur(final), os.path.getsize(final) / 1024 / 1024))
