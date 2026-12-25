"""v2 timeline: tight gaps, internal pauses removed, b-roll cutaways over reporter sync."""
import json
SEG = {a[0]: a[1:] for a in json.load(open('/home/user/OpenMontage/projects/reel-1223f/work/aseg2.json'))}
FPS = 50
def q(t): return round(t * FPS) / FPS
# internal pauses to remove (src times); keep 0.08 s each side
CUTS = {'S5b': [(6.0, 6.3), (6.98, 7.28)], 'S2': [(8.36, 8.64)], 'S4': [(17.24, 17.40)]}
KEEP = 0.08
ORDER = [('S1a', 0.30), ('S1b', 0.03), ('S2', 0.06), ('S3a1', 0.06), ('S3a2', 0.02), ('S3a3', 0.02),
         ('S3a5', 0.02), ('S3b', 0.06), ('S4', 0.06), ('S5a', 0.06), ('S5b', 0.06)]
aud = []      # (T, clip, in, out, name)
T_ = 0.0
for name, gap in ORDER:
    c, i, o = SEG[name]
    pieces = []; s = i
    for a, b in CUTS.get(name, []):
        pieces.append((s, a + KEEP)); s = b - KEEP
    pieces.append((s, o))
    for k, (a, b) in enumerate(pieces):
        T_ = q(T_ + (gap if k == 0 else 0.0)); aud.append((T_, c, a, b, name)); T_ = T_ + (b - a)
END = q(T_ + 0.40)

def T(name, src):
    """map a source time of segment `name` to timeline time (clamped into pieces)"""
    ps = [x for x in aud if x[4] == name]
    for t0, c, a, b, n in ps:
        if src <= b: return t0 + max(0.0, src - a)
    t0, c, a, b, n = ps[-1]; return t0 + (b - a)
def seg_start(name): return [x for x in aud if x[4] == name][0][0]
def seg_end(name):
    t0, c, a, b, n = [x for x in aud if x[4] == name][-1]; return t0 + (b - a)

# ---- video plan: per segment list of (src_time, source) ; source 'cam' = reporter sync, else (clip, src_in)
PLAN = {
    'S1a': [(None, ('C3032', 2.0)), (3.98, 'cam')],
    'S1b': [(None, ('C3098', 1.5)), (3.60, ('C3031', 0.6)), (5.76, ('C3112', 0.0)), (7.40, ('C3015', 3.0)), (8.80, ('C3012', 3.0))],
    'S2':  [(None, ('C3051', 7.6)), (4.30, ('C3034', 0.0)), (5.55, ('C3033', 1.8)), (7.00, ('C3028', 0.8)),
            (8.50, ('C3010', 0.0)), (10.25, ('C3103', 0.0)), (11.95, ('C3007', 0.0))],
    'S3a1': [(None, ('C3069', 0.0))],
    'S3a2': [(None, ('C3067', 2.0)), (2.10, ('C3070', 4.2))],
    'S3a3': [(None, 'cam')],
    'S3a5': [(None, ('C3080', 1.5))],
    'S3b': [(None, ('C3071', 2.2)), (2.30, ('C3081', 0.0)), (3.60, ('C3063', 4.0)), (5.60, ('C3062', 0.2)), (7.25, ('C3082', 7.8))],
    'S4':  [(None, ('C3011', 0.0)), (12.52, ('C3054', 0.0)), (14.10, ('C3040', 1.4)), (15.90, ('C3048', 1.13)), (17.40, ('C3115', 0.25))],
    'S5a': [(None, ('C3108', 0.0)), (29.90, ('C3113', 3.0)), (31.15, ('C3104', 1.75)), (32.45, ('C3053', 5.0))],
    'S5b': [(None, 'cam'), (2.45, ('C3111', 1.2)), (4.60, ('C3030', 1.6)), (6.10, ('C3109', 0.0)), (7.80, ('C3026', 1.8)), (9.10, 'cam')],
}
names = [n for n, _ in ORDER]
# boundaries: each segment's video starts at its audio start (first segment at 0) and ends at next segment start
bounds = {}
for k, n in enumerate(names):
    st = 0.0 if k == 0 else seg_start(n)
    en = END if k == len(names) - 1 else seg_start(names[k + 1])
    bounds[n] = (q(st), q(en))
shots = []
for n in names:
    st, en = bounds[n]; plan = PLAN[n]
    times = [st] + [q(T(n, s)) for s, _ in plan[1:]] + [en]
    for k, (_, src) in enumerate(plan):
        a, b = times[k], times[k + 1]
        if b - a < 0.3: continue
        if src == 'cam':
            # split by audio pieces of this segment (jump cut if a pause was removed)
            ps = [x for x in aud if x[4] == n]
            cuts = [a] + [q(x[0]) for x in ps[1:] if a < x[0] < b] + [b]
            for j in range(len(cuts) - 1):
                u, v = cuts[j], cuts[j + 1]
                p = [x for x in ps if x[0] <= u + 1e-6][-1] if any(x[0] <= u + 1e-6 for x in ps) else ps[0]
                src_t = p[2] + (u - p[0])
                shots.append([u, v, SEG[n][0], round(src_t, 3), 'sync'])
        else:
            shots.append([a, b, src[0], src[1], 'broll'])
SH = json.load(open('/home/user/OpenMontage/projects/reel-1223f/work/sharp.json'))
def pick(c, hint, d):
    p = SH[c]['p90']; n = len(p); L = max(1, int(round(d * 4)))
    def sc(s0):
        i = int(s0 * 4); return sum(p[i:i + L]) / max(1, len(p[i:i + L]))
    maxs = max(0.0, n / 4 - d - 0.35)
    cands = [k / 4 for k in range(0, int(maxs * 4) + 1)] or [0.0]
    best = max(cands, key=sc)
    h = min(hint, maxs)
    return h if sc(h) >= 0.85 * sc(best) else best
for s_ in shots:
    if s_[4] == 'broll' and s_[2] not in ('C3053', 'C3067'): s_[3] = pick(s_[2], s_[3], s_[1] - s_[0])
shots.sort()
if __name__ == '__main__':
    for s in shots: print(f'{s[0]:6.2f}-{s[1]:6.2f} ({s[1]-s[0]:4.2f}) {s[2]} @{s[3]:.2f} {s[4]}')
    print('END', END)
    for a in aud: print('AUD', [round(x, 2) if isinstance(x, float) else x for x in a])
