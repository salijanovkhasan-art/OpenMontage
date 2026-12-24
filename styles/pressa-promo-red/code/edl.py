# Reporter audio edit: pauses tightened, false start cut. Source times (ca4ffe8a).
import soundfile as sf, numpy as np
A, SR = sf.read('assets/audio/rep48.wav')
w = int(SR*0.01); n = len(A)//w
db = 20*np.log10(np.sqrt(np.mean(A[:n*w].reshape(n, w)**2, 1))+1e-9)
sil = db < -40
gaps = []; i = 0
while i < n:
    if sil[i]:
        j = i
        while j < n and sil[j]: j += 1
        if (j-i) >= 22: gaps.append((i/100, j/100))
        i = j
    else: i += 1
START, END = 2.03, 29.30          # first word onset, small tail after last word
CUTS = [(18.59, 20.24)]           # false start "Тем, кто едет…" (said again right after)
for a, b in gaps:
    if a <= START or b >= END + 1: continue
    CUTS.append((a+0.06, b-0.07))
CUTS.sort()
KEEP = []; t = START
for a, b in CUTS:
    if a > t: KEEP.append((round(t, 3), round(a, 3)))
    t = max(t, b)
KEEP.append((round(t, 3), END))
def src2out(s):
    o = 0
    for a, b in KEEP:
        if s <= b: return round(o + max(0, s-a), 3)
        o += b-a
    return round(o, 3)
TOTAL = round(sum(b-a for a, b in KEEP), 3)
if __name__ == '__main__':
    print('TOTAL', TOTAL, 'segments', len(KEEP))
    for lab, s in [('S1 Узбекистанцев',2.07),('S2 Об этом',5.77),('S3 Только за 23',8.9),('отказали',10.86),('S4 А ещё четырёх',12.3),
                   ('S5 Проверки',14.86),('не только',15.88),('но и граждан',16.89),('S6 Тем кто едет',20.31),('визу',22.72),('S7 А теперь главное',24.1),
                   ('на границе',24.9),('денег',26.74),('обратный',27.28),('билет',27.89),('где вы',28.33),('end',28.99)]:
        print(f'{lab:22s} {s:6.2f} -> {src2out(s):6.2f}')
