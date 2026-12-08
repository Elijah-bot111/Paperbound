import sys, wave, numpy as np
paths = sys.argv[sys.argv.index('--')+1:]
for p in paths:
    w = wave.open(p, 'rb')
    ch, sr, sw, n = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
    raw = w.readframes(n); w.close()
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1: data = data.reshape(-1, ch).mean(axis=1)
    dur = n / sr
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data**2)))
    win = int(sr * 2.0)
    env = [float(np.sqrt(np.mean(data[i:i+win]**2))) for i in range(0, len(data) - win, win)]
    thr = 10 ** (-50 / 20)
    nz = np.nonzero(np.abs(data) > thr)[0]
    lead = nz[0] / sr if len(nz) else -1
    tail = (len(data) - nz[-1]) / sr if len(nz) else -1
    print('FILE %s ch=%d sr=%d sw=%d dur=%.2f peak=%.3f rms=%.4f lead_sil=%.2f tail_sil=%.2f' % (p.split('/')[-1].split('\\')[-1], ch, sr, sw, dur, peak, rms, lead, tail))
    print('ENV ' + ' '.join('%.3f' % e for e in env))
