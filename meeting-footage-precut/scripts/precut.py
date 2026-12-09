#!/usr/bin/env python3
"""Scan local footage and render a visually reviewed, one-cut-per-source plan."""

import argparse
import csv
from fractions import Fraction
from pathlib import Path
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import wave

CATEGORIES = ('讲师授课', '桌边辅导', '现场交流', '学员发言', '学员反应', '实操细节', '会场与环境', '其他场景')
EXTENSIONS = {'.mp4', '.mov', '.m4v', '.mkv', '.avi', '.webm', '.mts', '.m2ts'}
DEFAULT_FONTS = (
    '/System/Library/Fonts/Hiragino Sans GB.ttc', '/System/Library/Fonts/STHeiti Medium.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 'C:/Windows/Fonts/msyh.ttc',
)

def executable(name):
    override = os.environ.get(name.upper() + '_BIN')
    candidates = [override, shutil.which(name)]
    if sys.platform == 'darwin':
        modules = Path('/Applications/OpenChatCut.app/Contents/Resources/app.asar.unpacked/node_modules')
        candidates += [str(modules / 'ffmpeg-static/ffmpeg')] if name == 'ffmpeg' else [
            str(p) for p in (modules / '@ffprobe-installer').glob('darwin-*/ffprobe')]
    found = next((p for p in candidates if p and Path(p).is_file() and os.access(p, os.X_OK)), None)
    if found is None:
        raise ValueError(f'找不到 {name}。请配置 PATH 或 {name.upper()}_BIN。')
    return str(Path(found).resolve())

def inspect(path):
    args = [executable('ffprobe'), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)]
    meta = json.loads(subprocess.check_output(args))
    video = next((s for s in meta['streams'] if s['codec_type'] == 'video'
                  and not s.get('disposition', {}).get('attached_pic')), None)
    if video is None:
        raise ValueError(f'没有视频轨: {path}')
    width, height = video['width'], video['height']
    rotation = next((s['rotation'] for s in video.get('side_data_list', []) if 'rotation' in s),
                    video.get('tags', {}).get('rotate', 0))
    if int(rotation) % 180 == 90:
        width, height = height, width
    def number(value, fallback):
        return fallback if value in (None,'N/A','') else float(value)

    container_start=number(meta['format'].get('start_time'),0)
    duration=number(video.get('duration'),number(meta['format'].get('duration'),0))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f'视频时长不可用: {path}')
    audio_windows=[]
    for stream in meta['streams']:
        if stream['codec_type']=='audio':
            start=number(stream.get('start_time'),container_start)-container_start
            audio_windows.append((start,start+number(stream.get('duration'),float('inf'))))
    return dict(duration=duration, width=width, height=height, fps=video['r_frame_rate'],
                frames=int(video.get('nb_frames','0') or 0) if str(video.get('nb_frames','0')).isdigit() else 0,
                audio_tracks=len(audio_windows), audio_windows=[
                    (start,end if math.isfinite(end) else None) for start,end in audio_windows],
                start=container_start)

def scan(directory, recursive=False):
    it = directory.rglob('*') if recursive else directory.iterdir()
    paths = sorted((p for p in it if p.is_file() and p.suffix.lower() in EXTENSIONS
                    and all(not part.startswith('.') for part in p.relative_to(directory).parts)),
                   key=lambda p: p.relative_to(directory).as_posix().casefold())
    if not paths:
        raise ValueError(f'找不到支持的视频: {directory}')
    results = {}
    for path in paths:
        try:
            result = inspect(path)
        except (subprocess.CalledProcessError, ValueError, KeyError) as exc:
            result = {'error': str(exc)}
        results[path.relative_to(directory).as_posix()] = result
    return results

def validate_plan(plan, catalog, minimum, maximum):
    if not isinstance(plan, list) or not 0 < minimum <= maximum:
        raise ValueError('计划必须是 JSON 数组，且时长范围应为正数。')
    seen, valid = set(), []
    for row in plan:
        source = row.get('source') if isinstance(row, dict) else None
        if not isinstance(source, str) or source not in catalog or source in seen:
            raise ValueError(f'找不到原片、原片路径不合法或重复: {source}')
        seen.add(source)
        if str(row.get('skip_reason') or '').strip():
            if any(field in row for field in ('start', 'end', 'stabilize')):
                raise ValueError(f'跳过的原片不能同时指定剪点或增稳: {source}')
            valid.append(row.copy())
            continue
        for field in ('category', 'subcategory', 'subject', 'action'):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f'缺少 {field}: {source}')
        try:
            start, end, length = float(row['start']), float(row['end']), catalog[source]['duration']
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'没有有效剪点或原片无法读取: {source}') from exc
        duration = round(end - start, 8)
        if not (0 <= start < end <= length + .001 and duration <= maximum
                and (duration >= minimum or length < minimum)):
            raise ValueError(f'剪点超出原片或时长不符合规则: {source}, {start}–{end}')
        if not isinstance(row.get('stabilize', False), bool):
            raise ValueError(f'stabilize 应为 true 或 false: {source}')
        valid.append(dict(row, start=start, end=end, duration=duration))
    if seen != set(catalog):
        raise ValueError('这些原片缺少审核记录: '+', '.join(sorted(set(catalog)-seen)))
    return valid

def run(args, cwd=None):
    cmd = [executable('ffmpeg'), '-hide_banner', '-v', 'error', '-nostdin', '-y', *map(str,args)]
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or 'FFmpeg 处理失败')
    return result.stdout

def sample(source, times, directory):
    meta = inspect(source)
    directory.mkdir(parents=True, exist_ok=True)
    for t in times:
        if not 0 <= t < meta['duration']:
            raise ValueError(f'抽帧时间超出原片: {t}')
        image = directory / f'{round(t * 1000):09d}ms.jpg'
        run(['-ss', t, '-i', source, '-map', '0:V:0', '-frames:v', 1,
             '-vf', 'scale=960:540:force_original_aspect_ratio=decrease:force_divisible_by=2', image])
        if not image.is_file():
            raise ValueError(f'没有在 {t} 秒提取到画面，请往前挪一帧。')
        print(image)

def axis_expression(values, lo, hi):
    if len(set(values[lo:hi])) == 1:
        return str(values[lo])
    mid = (lo+hi)//2
    return f'if(lt(n,{mid}),{axis_expression(values,lo,mid)},{axis_expression(values,mid,hi)})'

def has_constant_cadence(source, row, meta):
    try:
        fps=float(Fraction(meta['fps']))
    except (ZeroDivisionError, ValueError):
        return False
    if fps<=0:
        return False
    start=row['start']+meta['start']
    end=start+row['duration']
    args=[executable('ffprobe'),'-v','error','-select_streams','V:0',
          '-read_intervals',f'{max(0,start):.6f}%{end+.04:.6f}',
          '-show_packets','-show_entries','packet=pts_time','-of','json',str(source)]
    packets=json.loads(subprocess.check_output(args)).get('packets',[])
    pts=sorted({float(p['pts_time']) for p in packets if p.get('pts_time') not in (None,'N/A')
                and start-.001 <= float(p['pts_time']) < end})
    step=1/fps
    return len(pts)>=max(3,math.floor(row['duration']*fps)-3) and all(
        abs(after-before-step)<=max(.00025,step*.025) for before,after in zip(pts,pts[1:]))


def stabilization(source, row, meta, limit):
    if not row.get('stabilize'):
        return '', 0.0
    if not has_constant_cadence(source,row,meta):
        print(f"{row['source']}: 帧间隔不均或无法确认，采用原构图", file=sys.stderr)
        return '', 0.0
    try:
        from motion import assess, RATE
    except ImportError as exc:
        raise ValueError('增稳分析需要 NumPy 和 OpenCV-headless；也可复查剪点后导出原构图。') from exc
    move = assess(executable('ffmpeg'), str(source), row['start'], row['duration'])
    if move['status'] != '轻抖候选':
        print(f"{row['source']}: {move['status']}，采用原构图", file=sys.stderr)
        return '', 0.0
    w, h = meta['width'], meta['height']
    vectors = move['offsets']
    dx = max(abs(p[0]) for p in vectors) * w/480
    dy = max(abs(p[1]) for p in vectors) * h/270
    divisor = math.gcd(w,h)
    cell_w, cell_h = w//divisor, h//divisor
    reduction = 2*math.ceil(max((dx+2)/cell_w,(dy+2)/cell_h))
    if reduction >= divisor or w/(w-reduction*cell_w)-1 > limit/100:
        print(f"{row['source']}: 达到裁切上限，采用原构图", file=sys.stderr)
        return '', 0.0
    cw, ch = w-reduction*cell_w, h-reduction*cell_h
    fps = float(Fraction(meta['fps']))
    offsets = []
    for n in range(math.ceil(row['duration']*fps)+1):
        p = min(n*RATE/fps, len(vectors)-1)
        lo, hi = int(p), min(int(p)+1,len(vectors)-1)
        offsets.append([vectors[lo][i] + (p-lo)*(vectors[hi][i]-vectors[lo][i]) for i in (0,1)])
    xs = [2*round(((w-cw)/2 + p[0]*w/480)/2) for p in offsets]
    ys = [2*round(((h-ch)/2 + p[1]*h/270)/2) for p in offsets]
    crop = f"crop={cw}:{ch}:x='{axis_expression(xs,0,len(xs))}':y='{axis_expression(ys,0,len(ys))}',scale={w}:{h}:flags=lanczos,"
    return crop, round((w/cw-1)*100,2)

def safe_name(name):
    result=re.sub(r'[\\/:*?"<>|\x00-\x1f]', ' ', name).strip(' .')
    return result[:70] or '未分类'

def label_lines(text, width=43):
    lines, count = [''], 0
    for char in ' '.join(text.split()):
        size = 1 if unicodedata.east_asian_width(char) in ('W','F','A') else .55
        if count+size > width:
            lines.append('')
            count = 0
        lines[-1] += char
        count += size
    return '\n'.join(lines[:2]) if len(lines) <= 2 else '\n'.join(lines[:2]).rstrip()+'…'

def clock(seconds):
    value = round(seconds*1000)
    minute, ms = divmod(value,60000)
    sec, ms = divmod(ms,1000)
    return f'{minute:02}:{sec:02}.{ms:03}'

def clean_clip(source, row, meta, output, max_zoom):
    crop, zoom = stabilization(source,row,meta,max_zoom)
    run(['-ss', row['start'], '-t', row['duration'], '-i', source,
         '-map', '0:V:0', '-map', '0:a?', '-vf', crop+'format=yuv420p',
         '-fps_mode', 'passthrough', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
         '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', output])
    delivered = inspect(output)
    tolerance = max(.055, 2/float(Fraction(meta['fps']))) if meta['fps'] not in ('0/0','0/1') else .10
    expected_audio = sum(
        min(row['end'], end if end is not None else row['end'])-max(row['start'],start)>.08
        for start,end in meta['audio_windows'])
    if (delivered['width'],delivered['height']) != (meta['width'],meta['height']) or \
            abs(delivered['duration']-row['duration'])>tolerance or not expected_audio<=delivered['audio_tracks']<=meta['audio_tracks']:
        raise ValueError(f'导出后画幅、时长或音轨校验失败: {source}')
    return zoom, delivered

def preview_shot(clean, work, index, row, meta, wav):
    frames=max(1, round(row['duration']*30))
    title=f"{index:03d}   {row['category']} / {row['subcategory']}"
    (work/'title.txt').write_text(title,encoding='utf-8')
    (work/'detail.txt').write_text(label_lines(row['subject']+'｜'+row['action']+
        (' · '+row['other'] if row.get('other') else '')),encoding='utf-8')
    video=f'{index:05d}.mp4'
    font='fontfile=font:expansion=none:x=35'
    image=("scale='max(2,trunc(iw*sar/2)*2)':ih,setsar=1,"
           'scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,'
           'setsar=1,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30,tpad=stop_mode=clone:stop_duration=0.15,'
           f'trim=end_frame={frames},setpts=N/(30*TB),pad=1280:836:0:116:color=0x192631,'
           f'drawtext={font}:textfile=title.txt:y=11:fontsize=23:fontcolor=0xAEDAF5,'
           f'drawtext={font}:textfile=detail.txt:y=45:fontsize=26:line_spacing=5:fontcolor=white')
    run(['-i', clean, '-map', '0:V:0', '-an', '-vf', image, '-c:v', 'libx264', '-preset', 'veryfast',
         '-crf', 22, '-pix_fmt', 'yuv420p', '-video_track_timescale', 30000, video], cwd=work)
    if inspect(work/video)['frames'] != frames:
        raise ValueError(f'审片帧数不符: {row["source"]}')
    count=frames*1600
    if meta['audio_tracks']:
        audio=('aresample=48000:async=1:first_pts=0,aformat=sample_fmts=s16:channel_layouts=stereo,'
               f'apad,atrim=end_sample={count},asetpts=N/SR/TB,afade=t=in:d=0.018,'
               f'afade=t=out:st={max(0,frames/30-.018):.6f}:d=0.018')
        run(['-i', clean, '-map', '0:a:0', '-af', audio, '-f', 's16le', 'segment.pcm'], cwd=work)
        data=(work/'segment.pcm').read_bytes()
        if len(data)!=count*4:
            raise ValueError(f'审片音轨时长异常: {row["source"]}')
    else:
        data=bytes(count*4)
    wav.writeframesraw(data)
    return f"file '{video}'\nduration {frames/30:.9f}\n", frames

def render(root, catalog, rows, destination, font, max_zoom):
    if destination.exists() or destination.is_symlink():
        raise ValueError(f'输出目录已存在，请指定新目录: {destination}')
    if root == destination or root in destination.parents:
        raise ValueError('请把输出目录设在输入目录外。')
    font_path=next((Path(f).expanduser().resolve() for f in [font,*DEFAULT_FONTS] if f and Path(f).expanduser().is_file()),None)
    has_clips=any(not row.get('skip_reason') for row in rows)
    if has_clips and font_path is None:
        raise ValueError('没有找到中文字体，请用 --font 传入字体路径。')
    order={value: i for i,value in enumerate(CATEGORIES)}
    ids={source:i for i,source in enumerate(catalog,1)}
    rows=sorted(rows,key=lambda r:(order.get(r.get('category'),len(order)),ids[r['source']]))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.precut-',dir=destination.parent) as scratch:
        work=Path(scratch)
        staged=work/'delivery'
        staged.mkdir()
        if has_clips:
            shutil.copyfile(font_path,work/'font')
        lists, elapsed = [],0
        headings=['编号','主类','子类','主体','动作','对象或反应','景别','原片','入点','出点','实测时长（秒）','审片入点','画面处理','备注','预剪文件']
        with (staged/'素材索引.csv').open('w',encoding='utf-8-sig',newline='') as table, wave.open(str(work/'preview.wav'),'wb') as wav:
            writer=csv.writer(table)
            writer.writerow(headings)
            wav.setparams((2,2,48000,0,'NONE','not compressed'))
            for row in rows:
                source=row['source']
                index=ids[source]
                if row.get('skip_reason'):
                    writer.writerow([f'{index:03d}',*(['']*6),source,*(['']*5),row['skip_reason'],''])
                    continue
                path=Path('干净预剪')/safe_name(row['category'])/f"{index:03d}_{safe_name(row['subcategory'])}.mp4"
                clean=staged/path
                clean.parent.mkdir(parents=True,exist_ok=True)
                zoom, delivered=clean_clip(root/source,row,catalog[source],clean,max_zoom)
                actual=delivered['duration']
                line, frames=preview_shot(clean,work,index,row,delivered,wav)
                writer.writerow([f'{index:03d}',row['category'],row['subcategory'],row['subject'],row['action'],
                    row.get('other',''),row.get('shot',''),source,clock(row['start']),clock(row['end']),round(actual,3),
                    clock(elapsed/30),f'轻度增稳，放大 {zoom}%' if zoom else '原构图',row.get('note',''),path.as_posix()])
                lists.append(line)
                elapsed+=frames
                print(f'{index:03d}  {source}  {actual:.3f}s',flush=True)
        if elapsed:
            (work/'list.txt').write_text(''.join(lists),encoding='utf-8')
            reviewer=staged/'审片预览_主体与动作.mp4'
            run(['-f','concat','-safe','0','-i','list.txt','-i','preview.wav','-map','0:v:0','-map','1:a:0',
                 '-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',reviewer],cwd=work)
            out=inspect(reviewer)
            if out['frames']!=elapsed or abs(out['duration']-elapsed/30)>.08 or not out['audio_tracks']:
                raise ValueError('合并审片的帧数、时长或音轨校验失败。')
        if destination.exists() or destination.is_symlink():
            raise ValueError(f'输出目录已存在: {destination}')
        staged.rename(destination)
    print(destination)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for name in ('scan','render'):
        cmd=sub.add_parser(name)
        cmd.add_argument('input',type=Path)
        cmd.add_argument('--recursive',action='store_true')
        if name=='render':
            cmd.add_argument('plan',type=Path)
            cmd.add_argument('output',type=Path)
            cmd.add_argument('--min-seconds',type=float,default=3)
            cmd.add_argument('--max-seconds',type=float,default=5)
            cmd.add_argument('--max-zoom',type=float,default=5)
            cmd.add_argument('--font',help='中文字体路径')
    cmd=sub.add_parser('sample')
    cmd.add_argument('source',type=Path)
    cmd.add_argument('output',type=Path)
    cmd.add_argument('times',type=float,nargs='+')
    args=parser.parse_args()
    try:
        if args.command=='sample':
            sample(args.source.resolve(),args.times,args.output.resolve())
        else:
            catalog=scan(args.input.resolve(),args.recursive)
            if args.command=='scan':
                print(json.dumps(catalog,ensure_ascii=False,indent=2))
            else:
                plan=validate_plan(json.loads(args.plan.read_text(encoding='utf-8-sig')),catalog,args.min_seconds,args.max_seconds)
                if not 0<=args.max_zoom<50:
                    raise ValueError('--max-zoom 应为 0 至 50 之间的百分数。')
                render(args.input.resolve(),catalog,plan,args.output.expanduser().resolve(),args.font,args.max_zoom)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1,f'{exc}\n')

if __name__=='__main__':
    main()
