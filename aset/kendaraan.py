"""Sprite motor matic + pengendara berjas hujan untuk adegan (samping, 3/4 depan, depan).

Semua digambar dengan kode. Setiap fungsi mengembalikan daftar frame Art (warna + peta emisi):
- samping(): menghadap kanan, roda berputar (jari-jari bergeser per frame), jas hujan berkibar.
- depan(): menghadap kamera, 2 frame ayunan kecil.
- tiga_perempat(): menghadap depan-kanan, dipakai saat motor berbelok.
Lampu depan dan lampu rem ditulis ke peta emisi supaya menyala di Godot.
"""
import math

import tekstur as T
from tekstur import Art, mul

HITAM = (20, 18, 26, 255)
BAN = (28, 26, 34, 255)
KROM = (168, 172, 184, 255)
GELAP = (44, 44, 54, 255)
JOK = (30, 26, 34, 255)
KULIT = (176, 122, 88, 255)
LAMPU = (255, 244, 214, 255)
REM = (226, 44, 40, 255)
SEN = (240, 152, 40, 255)


class Gaya:
    def __init__(self, badan, jas, helm, celana=(40, 44, 60, 255), aksen=(230, 230, 226, 255)):
        self.badan, self.jas, self.helm, self.celana, self.aksen = badan, jas, helm, celana, aksen


MERAH_HITAM = Gaya((150, 34, 40, 255), (40, 62, 112, 255), (226, 224, 216, 255))
BIRU = Gaya((40, 74, 146, 255), (116, 40, 48, 255), (40, 40, 46, 255), (52, 50, 58, 255))


def _roda(A, x, y, r, sudut):
    """Roda samping: ban, pelek, 5 jari-jari palang yang berputar sesuai sudut."""
    A.ell([x - r, y - r, x + r, y + r], BAN)
    A.d.arc([x - r, y - r, x + r, y + r], 200, 330, fill=(70, 70, 82, 255))     # kilap ban basah
    A.ell([x - r + 3, y - r + 3, x + r - 3, y + r - 3], (112, 116, 128, 255))
    A.ell([x - r + 4, y - r + 4, x + r - 4, y + r - 4], (36, 36, 46, 255))
    for k in range(5):
        a = sudut + k * 2 * math.pi / 5
        A.line([(x + math.cos(a) * 1.5, y + math.sin(a) * 1.5), (x + math.cos(a) * (r - 4), y + math.sin(a) * (r - 4))],
               (182, 186, 196, 255), 2)
    A.ell([x - 2, y - 2, x + 2, y + 2], (200, 202, 210, 255))
    a = sudut * 2.0                                           # pentil sebagai penanda putaran
    A.rect([int(x + math.cos(a) * (r - 2)), int(y + math.sin(a) * (r - 2))] * 2, (210, 210, 200, 255))


def _plat(A, b):
    A.rect(b, (16, 16, 20, 255))
    x0, y0, x1, y1 = b
    for x in range(x0 + 1, x1, 2):
        A.rect([x, y0 + 2, x, y1 - 2], (220, 220, 214, 255))


def _helm(A, cx, cy, r, g, hadap=1, depan=False):
    A.ell([cx - r, cy - r, cx + r, cy + r], g.helm)
    A.d.arc([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], 200, 290, fill=mul(g.helm, 1.25))
    if depan:
        A.rect([cx - r + 2, cy - 2, cx + r - 2, cy + 3], (28, 32, 48, 255))          # kaca helm
        A.line([(cx - r + 3, cy - 1), (cx - 1, cy - 1)], (120, 140, 170, 255))
        A.rect([cx - r + 3, cy + 4, cx + r - 3, cy + r + 1], KULIT)                  # dagu
        A.line([(cx - 2, cy + r), (cx + 2, cy + r)], mul(KULIT, .7))
        A.line([(cx, cy - r), (cx, cy - 3)], g.aksen)
    else:
        fx = cx + hadap * (r - 3)
        A.poly([(fx - hadap * 2, cy - 3), (fx + hadap * 3, cy - 2), (fx + hadap * 3, cy + 3), (fx - hadap * 2, cy + 3)],
               (28, 32, 48, 255))
        A.line([(fx - hadap, cy - 2), (fx + hadap * 2, cy - 2)], (120, 140, 170, 255))
        xa, xb = sorted([fx - hadap * 1, fx + hadap * 3])
        A.rect([xa, cy + 4, xb, cy + r + 1], KULIT)
        A.line([(cx - hadap * r + hadap, cy - 1), (cx + hadap * 2, cy - r + 1)], g.aksen)


def _jas(A, pts, g, kilap):
    A.poly(pts, g.jas)
    for (x0, y0), (x1, y1) in kilap:                          # kilap plastik jas hujan
        A.line([(x0, y0), (x1, y1)], mul(g.jas, 1.55))


def samping(g, n=6, pengendara=True):
    frames = []
    for f in range(n):
        A = Art(92, 86)
        sudut = f * (2 * math.pi / 5) / n
        c, cg = g.badan, mul(g.badan, .68)
        A.poly([(2, 64), (16, 63), (17, 68), (3, 69)], KROM)                          # knalpot (sisi jauh)
        A.poly([(5, 63), (13, 63), (13, 66), (5, 66)], (70, 70, 80, 255))
        _roda(A, 18, 74, 11, sudut)
        A.poly([(22, 70), (46, 64), (50, 71), (26, 76)], (80, 82, 92, 255))          # bak CVT
        A.line([(24, 71), (46, 66)], (120, 122, 132, 255))
        A.poly([(5, 51), (14, 45), (47, 46), (53, 55), (50, 64), (14, 64), (7, 60)], c)
        A.poly([(5, 51), (14, 45), (47, 46), (44, 49), (14, 49)], mul(c, 1.4))
        A.line([(12, 55), (46, 56)], g.aksen)
        A.rect([3, 51, 7, 55], REM, 140)
        _plat(A, [1, 59, 12, 65])
        A.d.rounded_rectangle([13, 40, 49, 47], 3, fill=JOK)
        A.line([(16, 41), (46, 41)], (74, 66, 82, 255))
        A.rect([46, 62, 62, 66], GELAP)
        A.poly([(52, 66), (50, 56), (56, 40), (64, 33), (71, 35), (67, 50), (63, 66)], c)
        A.poly([(53, 64), (55, 53), (60, 43), (63, 46), (59, 64)], cg)
        _roda(A, 72, 74, 11, sudut + .6)
        A.line([(72, 74), (66, 40)], (150, 152, 164, 255), 3)                      # garpu depan
        A.poly([(61, 63), (70, 58), (80, 60), (85, 66), (80, 64), (70, 62)], c)     # spakbor
        A.rect([70, 44, 74, 47], LAMPU, 110)                                         # lampu senja di dek depan
        if pengendara:
            bob = 1 if f % 3 == 1 else 0
            flap = (f % 2) * 2
            A.rect([50, 47 + bob, 54, 61], g.celana)                                   # tulang kering
            A.poly([(49, 60), (56, 60), (59, 63), (49, 63)], (24, 24, 30, 255))        # sandal di dek
            _jas(A, [(28, 16 + bob), (42, 15 + bob), (49, 28 + bob), (56, 44 + bob), (54, 49 + bob), (40, 50),
                     (24 - flap, 49), (20 - flap, 42), (25, 25 + bob)], g,
                 [((31, 19 + bob), (27, 40)), ((44, 22 + bob), (51, 40))])
            A.poly([(24 - flap, 49), (20 - flap, 42), (17 - flap, 47)], mul(g.jas, .8))
            A.line([(40, 22 + bob), (51, 29 + bob)], mul(g.jas, .85), 5)               # lengan atas
            A.line([(51, 29 + bob), (60, 30)], mul(g.jas, .85), 4)
            A.rect([59, 28, 62, 31], KULIT)
            _helm(A, 39, 9 + bob, 7, g, 1)
        A.line([(65, 30), (59, 28)], HITAM, 2)                                       # setang
        A.poly([(60, 31), (70, 26), (79, 28), (81, 35), (72, 39), (62, 37)], c)     # batok depan
        A.line([(62, 31), (78, 28)], mul(c, 1.45))
        A.rect([77, 30, 81, 34], LAMPU, 150)
        A.rect([74, 36, 77, 37], SEN, 110)
        A.line([(64, 29), (61, 17)], (54, 54, 62, 255))                              # tangkai spion
        A.ell([57, 12, 64, 18], (34, 36, 44, 255))
        A.d.arc([57, 12, 64, 18], 180, 300, fill=KROM)
        A.outline()
        frames.append(A)
    return frames


def depan(g, n=2):
    frames = []
    for f in range(n):
        A = Art(48, 88)
        c = g.badan
        bob = f
        A.d.rounded_rectangle([20, 69, 28, 87], 3, fill=BAN)
        A.line([(24, 71), (24, 86)], (64, 64, 76, 255))
        A.line([(20, 58), (21, 72)], KROM, 2)
        A.line([(28, 58), (27, 72)], KROM, 2)
        A.poly([(18, 67), (30, 67), (29, 73), (19, 73)], c)
        # pengendara di balik dek depan
        A.rect([9, 55, 13, 66], g.celana)
        A.rect([35, 55, 39, 66], g.celana)
        A.poly([(8, 65), (14, 65), (14, 68), (8, 68)], (24, 24, 30, 255))
        A.poly([(34, 65), (40, 65), (40, 68), (34, 68)], (24, 24, 30, 255))
        _jas(A, [(13, 14 + bob), (35, 14 + bob), (39, 30), (40, 46), (37, 56), (11, 56), (8, 46), (9, 30)], g,
             [((15, 18 + bob), (12, 44)), ((33, 18 + bob), (36, 44))])
        A.line([(14, 19 + bob), (8, 31)], mul(g.jas, .85), 5)
        A.line([(34, 19 + bob), (40, 31)], mul(g.jas, .85), 5)
        _helm(A, 24, 7 + bob, 8, g, depan=True)
        # dek depan (leg shield)
        A.poly([(13, 64), (15, 40), (19, 34), (29, 34), (33, 40), (35, 64), (30, 68), (18, 68)], c)
        A.poly([(25, 35), (29, 34), (33, 40), (35, 64), (30, 68), (25, 68)], mul(c, .78))
        A.line([(24, 36), (24, 66)], mul(c, 1.35))
        A.rect([19, 44, 29, 48], LAMPU, 110)
        A.rect([18, 43, 30, 43], (60, 60, 70, 255))
        _plat(A, [17, 59, 31, 64])
        # batok setang + lampu utama
        A.poly([(10, 30), (38, 30), (36, 37), (12, 37)], c)
        A.line([(12, 30), (36, 30)], mul(c, 1.4))
        A.rect([18, 31, 30, 35], LAMPU, 150)
        A.rect([10, 32, 13, 34], SEN, 110)
        A.rect([35, 32, 38, 34], SEN, 110)
        A.rect([4, 31, 10, 34], HITAM)
        A.rect([38, 31, 44, 34], HITAM)
        A.rect([6, 30, 9, 33], KULIT)
        A.rect([39, 30, 42, 33], KULIT)
        for sx, ex in ((8, 5), (40, 43)):                                           # tangkai + spion
            A.line([(sx, 31), (ex, 21)], (54, 54, 62, 255))
            A.ell([ex - 3, 15, ex + 3, 21], (34, 36, 44, 255))
            A.d.arc([ex - 3, 15, ex + 3, 21], 180, 320, fill=KROM)
        A.outline()
        frames.append(A)
    return frames


def tiga_perempat(g, n=2):
    """Menghadap depan-kanan (sedang berbelok)."""
    frames = []
    for f in range(n):
        A = Art(72, 88)
        c = g.badan
        bob = f
        A.ell([10, 66, 22, 87], BAN)                                                  # roda belakang (jauh)
        A.ell([13, 70, 19, 83], (100, 104, 116, 255))
        A.poly([(4, 56), (12, 50), (36, 52), (42, 62), (36, 70), (12, 70), (6, 64)], c)
        A.poly([(4, 56), (12, 50), (36, 52), (33, 55), (12, 54)], mul(c, 1.4))
        A.rect([3, 56, 6, 60], REM, 140)
        A.d.rounded_rectangle([12, 44, 40, 51], 3, fill=JOK)
        A.rect([36, 64, 52, 68], GELAP)
        # pengendara
        A.rect([42, 52 + bob, 46, 66], g.celana)
        A.poly([(41, 65), (48, 65), (50, 68), (41, 68)], (24, 24, 30, 255))
        _jas(A, [(24, 16 + bob), (42, 15 + bob), (50, 30), (52, 48), (46, 54), (24, 54), (18, 46), (20, 28)], g,
             [((27, 19 + bob), (22, 44)), ((40, 19 + bob), (46, 44))])
        A.line([(40, 21 + bob), (58, 33)], mul(g.jas, .85), 5)
        A.line([(26, 21 + bob), (36, 33)], mul(g.jas, .7), 4)
        _helm(A, 35, 8 + bob, 8, g, 1)
        A.ell([50, 64, 60, 87], BAN)                                                  # roda depan (dekat)
        A.line([(55, 66), (55, 86)], (64, 64, 76, 255))
        A.line([(54, 62), (55, 72)], KROM, 2)
        A.poly([(50, 64), (60, 62), (61, 69), (51, 70)], c)
        A.poly([(40, 66), (42, 42), (50, 35), (62, 36), (63, 44), (60, 66), (52, 70)], c)   # dek depan
        A.poly([(54, 36), (62, 36), (63, 44), (60, 66), (55, 68)], mul(c, .78))
        A.rect([50, 46, 58, 49], LAMPU, 110)
        _plat(A, [49, 60, 59, 65])
        A.poly([(34, 31), (62, 33), (61, 39), (36, 38)], c)                           # batok setang
        A.rect([47, 33, 58, 36], LAMPU, 150)
        A.rect([59, 34, 62, 36], SEN, 110)
        A.rect([30, 31, 35, 34], HITAM)
        A.rect([61, 32, 66, 35], HITAM)
        A.rect([62, 31, 65, 34], KULIT)
        A.rect([33, 31, 36, 33], KULIT)
        for sx, ex in ((33, 30), (63, 66)):
            A.line([(sx, 31), (ex, 21)], (54, 54, 62, 255))
            A.ell([ex - 3, 15, ex + 3, 21], (34, 36, 44, 255))
            A.d.arc([ex - 3, 15, ex + 3, 21], 180, 320, fill=KROM)
        A.outline()
        frames.append(A)
    return frames


def motor_parkir(color):
    """Motor diparkir tanpa pengendara (dipakai sebagai properti)."""
    g = Gaya(color, (0, 0, 0, 255), (0, 0, 0, 255))
    return samping(g, 1, pengendara=False)[0]


def burung(n=8):
    """Burung kenari di tenggeran sangkar: diam, menoleh, melompat, mematuk."""
    urutan = [0, 0, 1, 0, 2, 0, 3, 1][:n]
    frames = []
    for k in urutan:
        A = Art(16, 14)
        kuning, tua, paruh = (230, 198, 70, 255), (190, 150, 50, 255), (226, 140, 60, 255)
        dy = -2 if k == 2 else 0
        A.line([(1, 12), (15, 12)], (120, 88, 56, 255))                              # tenggeran
        A.ell([4, 6 + dy, 12, 12 + dy], kuning)                                        # badan
        A.poly([(4, 9 + dy), (1, 11 + dy), (5, 11 + dy)], tua)                         # ekor
        sayap = [(5, 8 + dy), (10, 8 + dy), (9, 11 + dy)] if k != 2 else [(5, 6 + dy), (11, 4 + dy), (9, 9 + dy)]
        A.poly(sayap, tua)
        hx, hy = (11, 4 + dy) if k != 3 else (12, 7)
        A.ell([hx - 3, hy - 3, hx + 2, hy + 2], kuning)
        if k == 1:
            A.poly([(hx - 3, hy - 1), (hx - 5, hy), (hx - 3, hy + 1)], paruh)
            A.rect([hx - 2, hy - 1, hx - 2, hy - 1], (20, 16, 20, 255))
        else:
            A.poly([(hx + 2, hy - 1), (hx + 4, hy), (hx + 2, hy + 1)], paruh)
            A.rect([hx, hy - 1, hx, hy - 1], (20, 16, 20, 255))
        A.line([(7, 12 + dy), (7, 12)], paruh)
        A.line([(9, 12 + dy), (9, 12)], paruh)
        frames.append(A)
    return frames


def kain(col, w=18, h=22, seed=0):
    """Satu jemuran (baju/handuk) untuk digantung terpisah supaya bisa bergoyang."""
    A = Art(w + 2, h + 1)
    A.poly([(1, 0), (w, 0), (w + 1, h), (2, h - 2)], col + (255,))
    for xx in range(3, w, 5):
        A.line([(xx, 2), (xx, h - 3)], mul(col, .7))
    A.line([(1, 0), (w, 0)], mul(col, 1.2))
    A.rect([4, 0, 5, 1], (220, 210, 190, 255))                                       # jepitan
    A.rect([w - 4, 0, w - 3, 1], (220, 210, 190, 255))
    return A


def kursi_tumpuk(col=(200, 50, 46)):
    """Tumpukan kursi plastik di trotoar."""
    A = Art(30, 44)
    for k in range(4):
        y = k * 3
        A.poly([(3, 14 + y), (27, 14 + y), (25, 18 + y), (5, 18 + y)], mul(col, 1 - k * .06))
    A.poly([(5, 2), (25, 2), (24, 14), (6, 14)], col + (255,))
    for x in (9, 14, 19):
        A.rect([x, 5, x + 2, 11], mul(col, .6))
    for x0, x1 in ((5, 3), (25, 27)):
        A.line([(x0, 26), (x1, 43)], mul(col, .8), 2)
    A.line([(9, 26), (10, 43)], mul(col, .7), 2)
    A.line([(21, 26), (20, 43)], mul(col, .7), 2)
    return A.outline()


def ember_sapu():
    A = Art(26, 46)
    A.line([(18, 0), (14, 34)], (150, 110, 70, 255), 2)                               # gagang sapu
    A.poly([(9, 32), (19, 32), (22, 45), (6, 45)], (176, 150, 86, 255))
    for x in range(8, 21, 2):
        A.line([(x, 34), (x - 1 + (x % 3), 45)], (140, 116, 64, 255))
    A.poly([(0, 30), (12, 30), (11, 45), (1, 45)], (60, 120, 180, 255))
    A.line([(0, 30), (12, 30)], (120, 180, 220, 255))
    A.d.arc([1, 24, 11, 34], 180, 360, fill=(40, 40, 50, 255))
    return A.outline()
