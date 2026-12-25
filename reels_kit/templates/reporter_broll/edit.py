SRC = '/home/user/OpenMontage/projects/reel-1224d/src/'
REP = 'rep'
PIECES = [(1.70, 30.35)]
FPS = 60
def T(src):
    off = 0.0
    for a, b in PIECES:
        if a - 0.5 <= src <= b + 0.5: return off + src - a
        off += b - a
    raise ValueError(src)
END = sum(b - a for a, b in PIECES)
SHOTS = [
 ('s47', 1.0, 1.70, 3.60), ('s62', 1.0, 3.60, 4.92), ('rep', None, 4.92, 8.76),
 ('s94', 5.0, 8.76, 10.52), ('s122', 10.0, 10.52, 11.96), ('s243', 2.0, 11.96, 13.36), ('s147', 3.0, 13.36, 14.40),
 ('rep', None, 14.40, 17.32), ('s196', 0.3, 17.32, 19.56), ('s17', 3.0, 19.56, 22.24), ('s44', 15.0, 22.24, 24.84),
 ('rep', None, 24.84, 27.84), ('s7', 8.0, 27.84, 30.35),
]
def q(x): return round(x * FPS) / FPS
