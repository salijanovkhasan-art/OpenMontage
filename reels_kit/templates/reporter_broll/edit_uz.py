SRC = '/home/user/OpenMontage/projects/reel-1224c/src/'
REP = 'rep_uz'
PIECES = [(1.70, 31.45)]
FPS = 60
def T(src):
    off = 0.0
    for a, b in PIECES:
        if a - 0.5 <= src <= b + 0.5: return off + src - a
        off += b - a
    raise ValueError(src)
END = sum(b - a for a, b in PIECES)
SHOTS = [
 ('b5', 0.3, 1.70, 3.80), ('b3', 0.3, 3.80, 5.70), ('b8', 0.0, 5.70, 7.60), ('b6', 2.0, 7.60, 9.00),
 ('rep_uz', None, 9.00, 12.95), ('b4', 8.4, 12.95, 15.70), ('rep_uz', None, 15.70, 20.90),
 ('b9', 0.2, 20.90, 22.38), ('b2', 0.0, 22.38, 24.30), ('rep_uz', None, 24.30, 26.90),
 ('b6', 9.0, 26.90, 27.78), ('b1', 0.5, 27.78, 29.50), ('b10', 9.3, 29.50, 31.45),
]
def q(x): return round(x * FPS) / FPS
