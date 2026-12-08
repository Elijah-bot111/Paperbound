import sys, wave, numpy as np

def load(path):
    w = wave.open(path, 'rb')
    ch, sr, sw, n = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
    raw = w.readframes(n); w.close()
    if sw != 2: raise SystemExit('only 16-bit supported')
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return data.reshape(-1, ch), sr

def save(path, data, sr):
    pcm = np.clip(data * 32767.0, -32768, 32767).astype(np.int16)
    w = wave.open(path, 'wb')
    w.setnchannels(data.shape[1]); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(pcm.tobytes()); w.close()

args = sys.argv[sys.argv.index('--')+1:]
src, dst, target, fade = args[0], args[1], float(args[2]), float(args[3])
x, sr = load(src)
mono = x.mean(axis=1)
rms = float(np.sqrt(np.mean(mono**2)))
gain = target / max(rms, 1e-6)
peak = float(np.max(np.abs(x)))
if peak * gain > 0.89: gain = 0.89 / peak
x = x * gain
n = len(x); f = int(fade * sr)
out = x[:n-f].copy()
t = np.linspace(0.0, 1.0, f, endpoint=False)
out[:f] = x[:f] * np.sin(np.pi/2*t)[:, None] + x[n-f:] * np.cos(np.pi/2*t)[:, None]
save(dst, out, sr)
m2 = out.mean(axis=1)
print('LOOP %s src_dur=%.2f out_dur=%.2f rms=%.4f peak=%.3f gain=%.3f seam_step=%.4f tail50=%.4f head50=%.4f' % (
    dst.split('/')[-1], n/sr, len(out)/sr, float(np.sqrt(np.mean(m2**2))), float(np.max(np.abs(out))), gain,
    float(np.max(np.abs(out[-1]-out[0]))),
    float(np.sqrt(np.mean(m2[-int(0.05*sr):]**2))), float(np.sqrt(np.mean(m2[:int(0.05*sr)]**2)))))
