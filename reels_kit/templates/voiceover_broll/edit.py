SRC = '/home/user/OpenMontage/projects/reel-1224e/src/'
ASSETS = '/home/user/OpenMontage/projects/reel-1224e/assets/'
FPS = 60; END = 28.40
PIECES = [(0.0, END)]
def T(x): return x
# (kind, source, in, out_start, out_end)  kind: v = vertical video, h = horizontal video on blur, p = vertical photo crop, ph = horizontal photo on blur
SHOTS = [
 ('v', 'v7', 0.00, 0.00, 1.56), ('c', 'v6', 20.00, 1.56, 2.68), ('p', 'p1', 0, 2.68, 4.48),
 ('h', 'v2', 24.20, 4.48, 5.64), ('h', 'v2', 8.50, 5.64, 7.20),
 ('v', 'v1', 14.30, 7.20, 9.44), ('v', 'v1', 25.50, 9.44, 11.88),
 ('h', 'v2', 32.55, 11.88, 13.56), ('h', 'v2', 179.30, 13.56, 15.20),
 ('v', 'v3', 9.10, 15.20, 17.12), ('v', 'v3', 7.55, 17.12, 18.56), ('h', 'v2', 61.25, 18.56, 20.00),
 ('h', 'v2', 33.50, 20.00, 21.20), ('h', 'v2', 91.90, 21.20, 22.32),
 ('ph', 'p2', 0, 22.32, 24.08), ('h', 'v2', 42.55, 24.08, 25.96), ('h', 'v2', 106.20, 25.96, END),
]
def q(x): return round(x * FPS) / FPS
