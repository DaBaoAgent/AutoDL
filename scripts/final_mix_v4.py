# -*- coding: utf-8 -*-
"""成片 v4：行李箱脑洞（6镜×10s）拼接 + 云健旁白逐段对齐 + 大气BGM 混音 → 05_成片"""
import asyncio, edge_tts, glob, io, os, subprocess

ROOT = r'D:\自动剪辑\AutoDL'
VDIR = os.path.join(ROOT, '爱优护', '主图视频', 'video_v4')
VO_OUT = os.path.join(ROOT, '爱优护', '主图视频', '配音_v4')
OUT = os.path.join(ROOT, '爱优护', '主图视频', 'video')
BGM = os.path.join(ROOT, '爱优护', '大气震撼史诗宣传片.mp3')
BGM_VOLUME = 0.10
FFMPEG = r'C:\Users\xxx13\ffmpeg\ffmpeg-8.1.1-essentials_build\bin\ffmpeg.exe'
FFPROBE = r'C:\Users\xxx13\ffmpeg\ffmpeg-8.1.1-essentials_build\bin\ffprobe.exe'
VOICE = 'zh-CN-YunjianNeural'
RATE = '-20%'

os.makedirs(VO_OUT, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

# 旁白文案（每镜10s对齐）
TEXTS = [
    ('V4_1', '高铁站里这个行李箱，怎么自己会跑？没有人推它，它却自己滑了过来。'),
    ('V4_2', '一秒展开，它其实不是行李箱，而是一辆轻便折叠电动轮椅，一秒变身。'),
    ('V4_3', '仅十三点八公斤，一根手指就能拎起来，比行李箱还小，单手一提，说走就走。'),
    ('V4_4', '能上高铁，能上飞机，能进电梯，想去哪就去哪，轻便侠二幺八，自由自在。'),
    ('V4_5', '三十度陡坡如履平地。松开手，张开双臂，轮椅瞬间停住，稳如泰山。'),
    ('V4_6', '轻便侠二幺八，轻到可以带着整个世界出发。累了，就躺下来，看看夕阳。'),
]
VIDS = ['%02d_分镜%d_%s.mp4' % (i, i, n) for i, (n, _) in enumerate(
    [('行李箱成精了', None), ('1秒变身', None), ('一根手指', None),
     ('城市快闪', None), ('魔法定格', None), ('享受收尾', None)], 1)]

def probe_dur(fn):
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', fn], capture_output=True)
    return float(r.stdout.decode().strip())

# ---------- 1. 生成 6 段云健旁白 ----------
async def gen_one(sid, text, fn):
    c = edge_tts.Communicate(text, VOICE, rate=RATE)
    for attempt in range(3):
        try:
            await c.save(fn)
            return
        except Exception as e:
            print('  重试', sid, e)
            await asyncio.sleep(3)
    raise RuntimeError('生成失败 ' + sid)

async def main():
    for sid, text in TEXTS:
        fn = os.path.join(VO_OUT, '旁白%s.mp3' % sid)
        if os.path.exists(fn):
            print('跳过(已存在) %s' % sid)
            continue
        await gen_one(sid, text, fn)
        print('✅ %s %.1fs' % (sid, probe_dur(fn)))

asyncio.run(main())

vo_files = sorted(glob.glob(os.path.join(VO_OUT, '旁白V4_*.mp3')))
assert len(vo_files) == 6, '旁白段数 != 6: %d' % len(vo_files)
print('旁白 %d 段完成' % len(vo_files))

# ---------- 2. 静音拼接 6 段 ----------
lst = os.path.join(VDIR, '_concat_v4.txt')
with open(lst, 'w', encoding='utf-8') as fh:
    for i in range(1, 7):
        f = glob.glob(os.path.join(VDIR, '%02d_分镜%d_*.mp4' % (i, i)))[0]
        fh.write("file '%s'\n" % f.replace('\\', '/'))
base = os.path.join(VDIR, '_base_v4_muted.mp4')
r = subprocess.run([FFMPEG, '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-an', '-c:v', 'copy', base], capture_output=True)
if r.returncode != 0:
    print('拼接失败:', r.stderr.decode('utf-8', 'replace')[-400:]); raise SystemExit(1)
dur = probe_dur(base)
print('✅ 静音拼接 %.1fs' % dur)

# ---------- 3. 旁白逐段 adelay 对齐 + BGM ----------
# 旁白轨: 每段按 (i-1)*10s 延迟混入
adelay_parts, inputs = [], [FFMPEG, '-y']
for i, f in enumerate(vo_files):
    inputs += ['-i', f]
    adelay_parts.append('[%d:a]adelay=%d:all=1[a%d]' % (i, i * 10000, i))
mix_in = ''.join('[a%d]' % i for i in range(6))
inputs += ['-i', base, '-i', BGM]
fc = (';'.join(adelay_parts) + ';%samix=inputs=6:normalize=0[vo];'
      '[7:a]volume=%s,aloop=loop=-1:size=2e9,atrim=0:%d[bg];'
      '[vo][bg]amix=inputs=2:normalize=0[aout]' % (mix_in, BGM_VOLUME, int(dur)))
final = os.path.join(OUT, '05_轻便侠218_成片_行李箱脑洞_云健配音_%ds.mp4' % int(dur))
r = subprocess.run(inputs + ['-filter_complex', fc, '-map', '6:v', '-map', '[aout]',
                             '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                             '-shortest', final], capture_output=True)
if r.returncode != 0:
    print('混音失败:', r.stderr.decode('utf-8', 'replace')[-500:]); raise SystemExit(1)
print('✅ 成片: %s  %.1fs  %.1fMB' % (final, probe_dur(final),
                                      os.path.getsize(final) / 1024 / 1024))
