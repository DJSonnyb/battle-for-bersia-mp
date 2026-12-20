"""Dwarf voice takes (Iddy's recordings) -> processed takes for dwarf_voice.py.

v2 (Iddy / USER 2026-11-29: "a bit quiet", "too clean compared to the rest, which are a little compressed", "spread out is
really delayed"): measured against the game's own reporter lines (95% of the energy below ~4 kHz, little above 6 kHz,
xWMA-compressed, peaks at 0 dB, about -17 LUFS):
  - each take is cut to its speech: 50 ms before the first loud frame, 120 ms after the last (form_open had 1.5 s of
    silence in front, which is the delay heard in game)
  - compression (2.5:1), a presence lift around 2.5 kHz and less above 4.5 kHz, like the game's lines
  - a round trip through the same kind of codec the game's voices use (WMA at 48 kbit/s) for the same grain
  - loudness -16.5 LUFS, peaks limited just under 0 dB, PCM 22.05 kHz mono
usage: dwarf_voice_prep.py <folder of Iddy's dwarf_*.wav> <output folder> [file prefix, default dwarf_]
Also used for the USER's High Knight (hk_*.mp3) and Thane (thane_*.mp3) recordings (2026-12-17, assets/voice_src)."""
import subprocess, re, os, json, glob, sys, wave
import numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]
PFX = sys.argv[3] if len(sys.argv) > 3 else 'dwarf_'
os.makedirs(OUT, exist_ok=True)
RATE = 22050
def run(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y'] + list(a), check=True)
def sil(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'highpass=f=70,silencedetect=n=-42dB:d=0.45', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r); dur = int(m.group(2)) * 60 + float(m.group(3))
    ev = sorted([(s, 's') for s in st] + [(e, 'e') for e in en]); segs = []; cur = 0.0; insil = False
    for t, k in ev:
        if k == 's':
            if t - cur > 0.15: segs.append((cur, t))
            insil = True
        else: cur = t; insil = False
    if not insil and dur - cur > 0.15: segs.append((cur, dur))
    return segs, dur
def loud(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
def tight(f):
    """start/end (s) of the speech: frames of 10 ms against the loudest frame"""
    w = wave.open(f); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
    fr = sr // 100; e = np.array([np.sqrt(np.mean(x[i:i + fr] ** 2)) for i in range(0, len(x) - fr, fr)])
    on = np.where(e > e.max() * 0.10)[0]; off = np.where(e > e.max() * 0.05)[0]
    return max(0, on[0] * 0.01 - 0.05), min(len(x) / sr, (off[-1] + 1) * 0.01 + 0.12)
takes = {}
T = OUT + '/_t'
for f in sorted(glob.glob(SRC + '/%s*.wav' % PFX) + glob.glob(SRC + '/%s*.mp3' % PFX)):
    b = os.path.splitext(os.path.basename(f))[0][len(PFX):]; cat = re.sub(r'_\d$', '', b)
    segs, dur = sil(f)
    if len(segs) > 1 and dur < 8: segs = [(segs[0][0], segs[-1][1])]      # one line with pauses
    for k, (a, z) in enumerate(segs):
        a = max(0, a - 0.1); z = min(dur, z + 0.2)
        run('-ss', str(a), '-to', str(z), '-i', f, '-af', 'highpass=f=70', '-ar', '44100', '-ac', '1', T + '1.wav')
        ta, tz = tight(T + '1.wav')
        run('-ss', str(ta), '-to', str(tz), '-i', T + '1.wav',
            '-af', 'afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse,'
                   'acompressor=threshold=-22dB:ratio=2.5:attack=5:release=90:makeup=3,'
                   'equalizer=f=2500:t=q:w=1:g=6,highshelf=f=4500:g=-9,highpass=f=150',
            '-ar', str(RATE), '-c:a', 'wmav2', '-b:a', '48k', T + '.wma')
        run('-i', T + '.wma', '-ar', str(RATE), '-ac', '1', T + '2.wav')
        g = -16.5 - loud(T + '2.wav')
        o = '%s/%s_%d.wav' % (OUT, b, k)
        run('-i', T + '2.wav', '-af', 'volume=%.2fdB,alimiter=limit=0.97:attack=2:release=40:level=disabled' % g, '-ar', str(RATE), '-c:a', 'pcm_s16le', o)
        takes.setdefault(cat, []).append((os.path.basename(o), round(tz - ta, 2)))
for x in glob.glob(T + '*'): os.remove(x)
json.dump(takes, open(OUT + '/takes.json', 'w'), indent=1)
print('takes', sum(len(v) for v in takes.values()), 'seconds', round(sum(d for v in takes.values() for _, d in v), 1))
