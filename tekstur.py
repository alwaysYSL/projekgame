"""Aset lingkungan 2.5D. Dunia 1280x360. Tiap aset punya warna, peta emisi, dan daftar lampu."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 360
BY = 280      # dasar bangunan
CY = 299      # telapak karakter (di depan properti belakang)
CURB = 314    # tepi trotoar

F = ImageFont.load_default(size=9)
FB = ImageFont.load_default(size=13)
FX = ImageFont.load_default(size=17)


def mul(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


class Art:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.e = Image.new("L", (w, h), 0)
        self.d = ImageDraw.Draw(self.im)
        self.de = ImageDraw.Draw(self.e)
        self.d.fontmode = self.de.fontmode = "1"
        self.lights = []
        self.w, self.h = w, h

    # setiap bentuk menulis warna dan emisi, sehingga benda di depan menutup cahaya di belakangnya
    def rect(self, b, c, g=0):
        self.d.rectangle(b, fill=c)
        self.de.rectangle(b, fill=g)

    def poly(self, p, c, g=0):
        self.d.polygon(p, fill=c)
        self.de.polygon(p, fill=g)

    def ell(self, b, c, g=0):
        self.d.ellipse(b, fill=c)
        self.de.ellipse(b, fill=g)

    def line(self, p, c, w=1, g=0):
        self.d.line(p, fill=c, width=w)
        self.de.line(p, fill=g, width=w)

    def text(self, x, y, s, c, font=F, center=True, g=0):
        if center:
            x = x - self.d.textlength(s, font=font) // 2
        self.d.text((x, y), s, fill=c, font=font)
        self.de.text((x, y), s, fill=g, font=font)

    def light(self, x, y, rx, ry, col, k=1.0):
        self.lights.append((x, y, rx, ry, col, k))

    def paste(self, other, x, y):
        a = other.im.getchannel("A")
        self.im.alpha_composite(other.im, (x, y))
        self.e.paste(other.e, (x, y), a)
        self.lights += [(lx + x, ly + y, *r) for lx, ly, *r in other.lights]

    # --- tekstur & shading ------------------------------------------------
    def _mod(self, box, factor):
        x0, y0, x1, y1 = (int(max(0, box[0])), int(max(0, box[1])),
                          int(min(self.w, box[2])), int(min(self.h, box[3])))
        if x1 <= x0 or y1 <= y0:
            return
        a = np.array(self.im)
        r = a[y0:y1, x0:x1, :3].astype(float) * factor(y1 - y0, x1 - x0)[..., None]
        a[y0:y1, x0:x1, :3] = np.clip(r, 0, 255)
        self.im.paste(Image.fromarray(a, "RGBA"))

    def grain(self, box, amt, seed, cell=1):
        g = np.random.default_rng(seed)

        def f(h, w):
            n = g.random((h // cell + 1, w // cell + 1))
            return 1 + (np.kron(n, np.ones((cell, cell)))[:h, :w] - .5) * 2 * amt
        self._mod(box, f)

    def ao(self, box, top=.5, bottom=1.0):
        self._mod(box, lambda h, w: np.repeat(np.linspace(top, bottom, h)[:, None], w, 1))

    def side(self, box, left=1.0, right=1.0):
        self._mod(box, lambda h, w: np.repeat(np.linspace(left, right, w)[None, :], h, 0))

    def streaks(self, box, n, seed, k=.8):
        r = random.Random(seed)
        for _ in range(n):
            x = r.randint(int(box[0]), int(box[2]) - 2)
            ln = r.randint(8, max(9, int((box[3] - box[1]) * .6)))
            self._mod((x, box[1], x + r.randint(1, 2), box[1] + ln),
                      lambda h, w: np.repeat(np.linspace(k, 1, h)[:, None], w, 1))

    def outline(self, c=(16, 13, 22, 255)):
        a = self.im.getchannel("A").point(lambda v: 255 if v else 0)
        base = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        base.paste(c, mask=a.filter(ImageFilter.MaxFilter(3)))
        base.alpha_composite(self.im)
        self.im.paste(base)
        return self


# ---------------------------------------------------------------- bahan
def bricks(A, box, c, seed, bw=9, bh=4):
    r = random.Random(seed)
    x0, y0, x1, y1 = box
    A.rect(box, mul(c, .6))
    for j, y in enumerate(range(y0, y1, bh)):
        for x in range(x0 - (j % 2) * bw // 2, x1, bw):
            if x + bw - 2 > x0:
                A.rect([max(x0, x), y, min(x1, x + bw - 2), min(y1, y + bh - 2)], mul(c, r.uniform(.82, 1.15)))


def genteng(A, x0, x1, y0, y1, c, seed, slant=12):
    r = random.Random(seed)
    A.poly([(x0, y1), (x0 + slant, y0), (x1 - slant, y0), (x1, y1)], mul(c, .55))
    rows = (y1 - y0) // 5
    for j in range(rows):
        y = y0 + j * 5
        inset = int(slant * (1 - (j + .5) / rows))
        for x in range(x0 + inset + (j % 2) * 3, x1 - inset - 5, 7):
            k = r.uniform(.8, 1.15) * (1.12 - j * .035)
            A.rect([x, y, x + 5, y + 3], mul(c, k))
            A.ell([x, y + 2, x + 5, y + 6], mul(c, k * .86))
            A.line([(x, y), (x + 5, y)], mul(c, k * 1.3))
    A.line([(x0 + slant, y0), (x1 - slant, y0)], mul(c, 1.35), 3)
    A.rect([x0, y1, x1, y1 + 3], mul(c, .4))


def seng(A, x0, x1, y0, y1, c, seed):
    r = random.Random(seed)
    for x in range(x0, x1, 4):
        k = r.uniform(.88, 1.08)
        A.rect([x, y0, x + 1, y1], mul(c, 1.22 * k))
        A.rect([x + 2, y0, x + 3, y1], mul(c, .74 * k))
    for _ in range((x1 - x0) // 7):                                   # karat
        x, y = r.randrange(x0, x1 - 3), r.randrange(y0 + 2, y1)
        A.rect([x, y, x + r.randint(1, 3), y + r.randint(1, 4)], (140, 78, 50, 255))
    A.rect([x0, y1 - 1, x1, y1], mul(c, .5))
    for x in range(x0, x1, 4):
        A.rect([x, y1 + 1, x + 1, y1 + 2], mul(c, .8))


def plaster(A, box, c, seed):
    A.rect(box, c)
    x0, y0, x1, y1 = box
    b = (x0, y0, x1 + 1, y1 + 1)
    A.grain(b, .09, seed, 5)
    A.grain(b, .07, seed + 1)
    A.streaks(b, (x1 - x0) // 9, seed + 2)
    r = random.Random(seed + 3)
    for _ in range(max(1, (x1 - x0) // 80) if y1 - y0 > 50 and x1 - x0 > 40 else 0):  # plester lepas
        x, y = r.randint(x0 + 4, max(x0 + 5, x1 - 26)), r.randint(y0 + 20, max(y0 + 21, y1 - 18))
        A.poly([(x, y + 3), (x + 7, y), (x + 20, y + 2), (x + 23, y + 11), (x + 12, y + 15), (x + 2, y + 12)],
               (128, 74, 58, 255))
        for yy in range(y + 4, y + 13, 4):
            A.line([(x + 3, yy), (x + 20, yy)], (150, 128, 112, 255))
    for _ in range((x1 - x0) // 20 if y1 - y0 > 30 else 0):           # retak
        x, y = r.randint(x0, x1 - 6), r.randint(y0, y1 - 20)
        A.line([(x, y), (x + 3, y + 5), (x + 1, y + 10), (x + 5, y + 16)], mul(c, .62))
    for x in range(x0, x1, 4):                                        # lumut
        A.rect([x, y1 - r.randint(0, 7), x + 3, y1], (62, 84, 54, 255))


def depth_side(A, x, y0, y1, c, w=12):
    """Sisi samping bangunan (miring ke belakang) untuk kesan 2.5D."""
    A.poly([(x, y0), (x + w, y0 - 8), (x + w, y1 - 6), (x, y1)], mul(c, .46))
    for y in range(y0 + 10, y1 - 8, 9):
        A.line([(x + 1, y), (x + w - 1, y - 6)], mul(c, .38))
    A.line([(x, y0), (x, y1)], mul(c, 1.15))


def signboard(A, box, bg, lines, lit=True):
    x0, y0, x1, y1 = box
    A.rect([x0 - 2, y0 - 2, x1 + 2, y1 + 2], (38, 34, 42, 255))
    A.rect(box, bg, 70 if lit else 0)
    for s, dy, col, font in lines:
        A.text((x0 + x1) // 2, y0 + dy, s, col, font, g=110 if lit else 0)
    A.grain((x0, y0, x1 + 1, y1 + 1), .06, x0 + y0, 3)
    A.ao((x0, y1 - 5, x1 + 1, y1 + 1), 1, .7)


def awning(A, x0, x1, y, a, b):
    for i, x in enumerate(range(x0, x1, 12)):
        c = a if i % 2 else b
        A.poly([(x + 4, y), (x + 16, y), (x + 12, y + 14), (x, y + 14)], c)
        A.d.pieslice([x, y + 10, x + 12, y + 19], 0, 180, fill=mul(c, .78))
        A.line([(x + 10, y + 1), (x + 6, y + 13)], mul(c, .82))


def poster(A, x, y, seed):
    r = random.Random(seed)
    for _ in range(r.randint(2, 4)):
        px, py = x + r.randint(0, 22), y + r.randint(0, 14)
        c = r.choice([(214, 206, 184), (196, 70, 60), (226, 190, 70), (110, 150, 170)]) + (255,)
        A.rect([px, py, px + 9, py + 12], c)
        for yy in range(py + 2, py + 11, 3):
            A.line([(px + 1, yy), (px + 7, yy)], mul(c, .55))


def shelves(A, x0, y0, x1, y1, seed, glow=120):
    r = random.Random(seed)
    cols = [(188, 54, 46), (54, 106, 158), (228, 184, 50), (72, 134, 74), (226, 220, 206), (164, 84, 140)]
    for sy in range(y0 + 13, y1 + 1, 15):
        x = x0 + 1
        while x < x1 - 5:
            bw, bh = r.randint(3, 6), r.randint(6, 12)
            c = r.choice(cols) + (255,)
            A.rect([x, sy - bh, x + bw, sy], c, glow)
            A.line([(x + bw, sy - bh), (x + bw, sy)], mul(c, .6), g=glow)
            A.rect([x + 1, sy - bh + 3, x + bw - 1, sy - bh + 5], mul(c, 1.35), glow)
            x += bw + 2
        A.rect([x0, sy + 1, x1, sy + 2], (112, 74, 46, 255), 40)


# ---------------------------------------------------------------- bangunan
def rumah_tingkat():
    A = Art(180, 210)
    c = (150, 128, 108, 255)
    depth_side(A, 166, 40, 209, c)
    plaster(A, [4, 34, 166, 209], c, 10)
    genteng(A, 0, 178, 6, 34, (146, 72, 52, 255), 1)
    A.ao((4, 38, 167, 62), .45, 1)
    for x, lit in ((20, True), (96, False)):                          # jendela atas
        A.rect([x - 3, 49, x + 49, 97], (70, 52, 44, 255))
        A.rect([x, 52, x + 46, 94], (250, 190, 104, 255) if lit else (46, 58, 78, 255), 150 if lit else 0)
        if lit:
            A.poly([(x, 52), (x + 17, 52), (x + 8, 76), (x, 82)], (170, 74, 62, 255), 70)
            A.light(x + 23, 80, 60, 46, (255, 172, 90), .7)
        for bx in range(x + 11, x + 46, 12):
            A.line([(bx, 52), (bx, 94)], (64, 46, 38, 255), 2)
        A.line([(x, 72), (x + 46, 72)], (64, 46, 38, 255), 2)
    # balkon
    A.rect([2, 108, 170, 115], (112, 100, 92, 255))
    A.ao((2, 116, 170, 130), .4, 1)
    for x in range(6, 168, 8):
        A.line([(x, 84 + 2), (x, 108)], (44, 48, 56, 255))
    A.line([(4, 86), (168, 86)], (70, 74, 84, 255), 2)
    for x, col in ((60, (206, 200, 188)), (130, (150, 68, 88))):      # jemuran di balkon
        A.poly([(x, 87), (x + 22, 87), (x + 23, 106), (x + 1, 104)], col + (255,))
        for xx in range(x + 4, x + 22, 6):
            A.line([(xx, 89), (xx, 103)], mul(col, .7))
    # pintu dan jendela bawah
    A.rect([18, 134, 64, 209], (52, 40, 40, 255))
    A.rect([22, 138, 40, 209], (64, 104, 94, 255))
    A.rect([42, 138, 60, 209], (58, 94, 86, 255))
    for x in (24, 44):
        for y0, y1 in ((143, 170), (176, 204)):
            A.rect([x, y0, x + 14, y1], (50, 82, 76, 255))
            A.line([(x, y0), (x + 14, y0)], (38, 62, 58, 255))
    A.rect([37, 176, 38, 179], (220, 190, 110, 255))
    A.rect([44, 123, 62, 132], (214, 210, 196, 255))
    A.text(53, 122, "07", (28, 36, 56, 255))
    A.rect([78, 140, 148, 184], (84, 62, 48, 255))
    A.rect([81, 143, 145, 181], (255, 196, 112, 255), 165)
    A.poly([(81, 143), (101, 143), (94, 165), (81, 172)], (86, 126, 118, 255), 70)
    A.poly([(145, 143), (125, 143), (132, 165), (145, 172)], (86, 126, 118, 255), 70)
    A.rect([106, 158, 122, 181], (120, 78, 62, 255), 25)              # siluet orang/lemari
    A.ell([108, 148, 118, 159], (92, 62, 54, 255), 20)
    for x in range(89, 145, 9):
        A.line([(x, 143), (x, 181)], (52, 42, 40, 255))
    A.line([(81, 162), (145, 162)], (52, 42, 40, 255))
    A.rect([75, 185, 151, 189], (112, 98, 90, 255))
    A.light(113, 170, 66, 52, (255, 176, 96), .9)
    A.ell([69, 132, 75, 138], (255, 232, 170, 255), 255)
    A.light(72, 138, 34, 56, (255, 214, 140), .8)
    bricks(A, [4, 190, 17, 209], (140, 82, 64, 255), 2)
    for x in range(66, 166, 11):                                      # keramik kaki dinding
        A.rect([x, 192, x + 9, 209], (78, 92, 100, 255))
    A.rect([154, 150, 162, 166], (186, 186, 180, 255))                # meteran listrik
    A.ell([155, 153, 160, 158], (50, 60, 70, 255))
    A.line([(158, 150), (158, 36)], (40, 36, 44, 255))
    return A


def warung():
    A = Art(214, 170)
    c = (66, 122, 112, 255)
    depth_side(A, 200, 30, 169, c)
    plaster(A, [2, 26, 200, 169], c, 20)
    seng(A, 0, 212, 2, 24, (128, 134, 140, 255), 4)
    A.ao((2, 27, 201, 40), .4, 1)
    signboard(A, [10, 32, 190, 64], (236, 222, 180, 255),
              [("WARUNG BU SARI", 0, (158, 34, 30, 255), FX), ("SEMBAKO - PULSA - GAS 3KG", 19, (30, 72, 60, 255), F)])
    A.rect([10, 78, 150, 169], (44, 30, 30, 255))
    A.rect([14, 82, 146, 166], (240, 188, 108, 255), 120)
    A.side((14, 82, 30, 167), .55, 1)
    A.side((130, 82, 147, 167), 1, .6)
    shelves(A, 16, 82, 144, 130, 7)
    A.rect([70, 84, 90, 86], (255, 250, 220, 255), 255)               # lampu neon
    A.light(80, 100, 100, 88, (255, 204, 130), .9)
    A.light(80, 196, 96, 40, (255, 184, 104), .9)
    # Bu Sari
    A.poly([(94, 112), (104, 108), (114, 112), (117, 140), (91, 140)], (128, 70, 120, 255), 30)
    A.ell([97, 95, 111, 110], (184, 128, 96, 255), 40)
    A.d.pieslice([94, 91, 114, 112], 150, 390, fill=(56, 80, 92, 255))
    A.rect([95, 100, 97, 116], (56, 80, 92, 255))
    A.rect([101, 101, 102, 102], (34, 22, 26, 255))
    A.rect([107, 101, 108, 102], (34, 22, 26, 255))
    cols = [(188, 54, 46), (54, 106, 158), (228, 184, 50), (72, 134, 74)]
    for i, x in enumerate(range(18, 66, 6)):                           # saset gantung
        A.line([(x + 2, 82), (x + 2, 87)], (50, 36, 30, 255))
        for k in range(3 + i % 3):
            A.rect([x, 87 + k * 6, x + 3, 91 + k * 6], cols[(i + k // 3) % 4] + (255,), 90)
    A.rect([10, 134, 150, 169], (138, 86, 52, 255))                   # etalase
    A.rect([10, 134, 150, 138], (196, 140, 88, 255), 40)
    A.rect([16, 142, 92, 164], (132, 176, 176, 255), 60)
    for x in range(19, 90, 8):
        for y in (149, 160):
            A.rect([x, y - 5, x + 5, y], cols[(x + y) % 4] + (255,), 80)
    A.line([(18, 143), (40, 163)], (220, 240, 240, 255))
    for x in (98, 116, 134):
        A.line([(x, 140), (x, 168)], (96, 58, 38, 255))
    for x in (112, 126):                                               # toples kerupuk
        A.d.rounded_rectangle([x, 118, x + 11, 134], 3, fill=(170, 200, 204, 255))
        A.ell([x + 2, 123, x + 9, 130], (226, 170, 84, 255), 60)
        A.rect([x + 2, 115, x + 9, 118], (188, 54, 46, 255))
    A.rect([158, 84, 194, 169], (60, 86, 112, 255))                   # rolling door setengah
    for y in range(86, 169, 4):
        A.line([(158, y), (194, y)], (40, 60, 82, 255))
        A.line([(158, y + 1), (194, y + 1)], (86, 112, 136, 255))
    poster(A, 160, 98, 4)
    awning(A, 2, 150, 66, (40, 88, 150, 255), (222, 216, 202, 255))
    A.ao((10, 84, 151, 96), .62, 1)
    return A


def pos_ronda():
    A = Art(132, 130)
    wood = (124, 84, 54, 255)
    A.rect([16, 36, 116, 106], (70, 88, 66, 255))
    for x in range(18, 116, 8):
        A.line([(x, 36), (x, 106)], (52, 68, 50, 255), 2)
    A.grain((16, 36, 117, 107), .14, 5)
    A.ao((16, 36, 117, 62), .4, 1)
    A.rect([30, 46, 92, 60], (222, 214, 190, 255), 30)
    A.text(61, 47, "POS RONDA", (38, 60, 40, 255), g=40)
    A.rect([96, 48, 112, 68], (214, 206, 180, 255))                   # jadwal
    for y in range(51, 66, 3):
        A.line([(98, y), (110, y)], (90, 80, 90, 255))
    for x in (8, 118):
        A.rect([x, 30, x + 6, 129], wood)
        A.line([(x + 5, 30), (x + 5, 129)], mul(wood, 1.4))
    A.rect([4, 96, 128, 105], mul(wood, 1.15))
    for x in range(6, 126, 14):
        A.line([(x, 96), (x, 105)], mul(wood, .7))
    for x in (30, 98):
        A.rect([x, 106, x + 5, 129], mul(wood, .65))
    seng(A, 0, 131, 6, 30, (150, 92, 66, 255), 9)
    A.line([(66, 31), (66, 40)], (20, 16, 20, 255))
    A.d.pieslice([59, 38, 73, 48], 180, 360, fill=(80, 90, 80, 255))
    A.ell([63, 42, 69, 47], (255, 232, 160, 255), 255)
    A.light(66, 62, 62, 60, (255, 196, 110), .75)
    A.line([(122, 36), (122, 46)], (20, 16, 20, 255))                 # kentongan
    A.d.rounded_rectangle([119, 46, 126, 74], 3, fill=(168, 118, 68, 255))
    A.line([(122, 52), (122, 68)], (52, 34, 22, 255), 2)
    return A


def bengkel():
    A = Art(172, 160)
    c = (146, 128, 92, 255)
    depth_side(A, 158, 34, 159, c)
    plaster(A, [2, 30, 158, 159], c, 30)
    seng(A, 0, 170, 6, 28, (96, 100, 110, 255), 11)
    A.ao((2, 31, 159, 44), .4, 1)
    signboard(A, [10, 36, 148, 62], (232, 188, 46, 255),
              [("TAMBAL BAN", 0, (34, 28, 30, 255), FX), ("PRES - ISI ANGIN - OLI", 16, (150, 30, 30, 255), F)], False)
    A.rect([12, 70, 120, 159], (34, 28, 34, 255))
    A.rect([16, 74, 116, 156], (92, 80, 72, 255), 25)
    A.ao((16, 74, 117, 110), .45, 1)
    for x in (24, 46, 68):                                            # ban gantung
        A.ell([x, 82, x + 20, 102], (26, 24, 30, 255))
        A.ell([x + 6, 88, x + 14, 96], (92, 80, 72, 255), 25)
    for x in range(92, 112, 5):                                       # kunci pas
        A.line([(x, 82), (x, 96)], (160, 164, 176, 255))
    for y in (130, 139, 148):
        A.ell([22, y - 5, 52, y + 7], (30, 28, 34, 255))
        A.ell([31, y - 2, 43, y + 3], (60, 52, 52, 255))
    A.rect([66, 132, 90, 156], (170, 52, 44, 255))                    # kompresor
    A.ell([68, 122, 88, 136], (190, 66, 54, 255))
    A.rect([96, 140, 110, 156], (52, 100, 140, 255))
    A.ell([60, 68, 68, 76], (220, 240, 255, 255), 255)
    A.light(64, 92, 70, 80, (176, 208, 255), .95)
    A.rect([126, 78, 152, 159], (70, 66, 74, 255))
    for x in range(128, 152, 6):
        A.line([(x, 78), (x, 159)], (48, 46, 56, 255), 2)
    poster(A, 124, 100, 8)
    return A


def warkop():
    A = Art(196, 180)
    c = (168, 102, 68, 255)
    depth_side(A, 182, 34, 179, c)
    plaster(A, [2, 30, 182, 179], c, 40)
    genteng(A, 0, 194, 2, 30, (126, 62, 50, 255), 12)
    A.ao((2, 33, 183, 48), .4, 1)
    for i, x in enumerate(range(6, 178, 12)):                          # bendera merah putih
        A.poly([(x, 36), (x + 9, 36), (x + 4, 42)], (196, 44, 44, 255) if i % 2 else (232, 228, 220, 255))
    A.line([(4, 35), (180, 35)], (30, 26, 32, 255))
    signboard(A, [22, 48, 162, 76], (34, 66, 58, 255),
              [("WARKOP KENANGAN", 2, (246, 220, 150, 255), FB), ("KOPI - INDOMIE - ROTI BAKAR", 17, (236, 232, 220, 255), F)])
    A.rect([14, 92, 168, 179], (46, 30, 28, 255))
    A.rect([18, 96, 164, 176], (232, 160, 84, 255), 105)
    bricks(A, [18, 96, 164, 130], (156, 90, 62, 255), 14)
    A.de.rectangle([18, 96, 164, 130], fill=60)
    shelves(A, 108, 96, 160, 126, 19, 100)
    A.rect([28, 102, 70, 128], (40, 52, 46, 255))                      # papan menu
    for y in range(107, 126, 5):
        A.line([(32, y), (52, y)], (214, 220, 206, 255))
        A.line([(58, y), (66, y)], (240, 200, 110, 255))
    A.rect([18, 142, 164, 150], (172, 112, 66, 255), 50)               # meja bar
    A.rect([18, 150, 164, 176], (112, 72, 48, 255), 20)
    for x in range(22, 164, 12):
        A.line([(x, 151), (x, 176)], (86, 54, 38, 255))
    A.rect([120, 130, 140, 142], (160, 164, 174, 255), 30)             # dandang
    A.rect([123, 126, 137, 130], (110, 114, 126, 255))
    for x in (34, 46, 78):
        A.rect([x, 136, x + 5, 142], (236, 232, 220, 255), 80)
    A.ell([88, 92, 104, 104], (192, 60, 44, 255), 200)                 # lampion
    A.rect([92, 90, 100, 93], (60, 40, 30, 255))
    A.line([(94, 94), (94, 102)], (255, 190, 110, 255), 3, 255)
    A.line([(96, 104), (96, 110)], (214, 170, 70, 255))
    A.light(96, 104, 92, 84, (255, 148, 76), 1.25)
    A.light(92, 200, 92, 36, (255, 150, 80), .8)
    awning(A, 8, 176, 80, (176, 58, 46, 255), (224, 214, 196, 255))
    return A


def tembok(w, seed, h=88):
    A = Art(w, h)
    plaster(A, [0, 14, w - 1, h - 1], (120, 112, 106, 255), seed)
    A.rect([0, 9, w - 1, 15], (88, 82, 80, 255))
    A.line([(0, 9), (w, 9)], (150, 142, 132, 255))
    r = random.Random(seed)
    for x in range(2, w - 4, 7):
        A.poly([(x, 9), (x + 2, r.randint(1, 5)), (x + 4, 9)], (76, 140, 118, 255))
    poster(A, max(0, w // 2 - 20), 34, seed)
    A.ao((0, 15, w, 28), .6, 1)
    return A


# ---------------------------------------------------------------- persimpangan / jalan menjorok
def jalan_dalam():
    """Jalan samping dengan perspektif satu titik: inti kesan 2.5D."""
    A = Art(220, 230)
    vx, vy, floor = 112, 150, 229

    def P(x, y, z):                       # z=1 paling dekat, makin besar makin jauh
        return (vx + (x - vx) / z, vy + (y - vy) / z)

    A.poly([P(0, floor, 1), P(219, floor, 1), P(219, floor, 9), P(0, floor, 9)], (50, 48, 60, 255))
    for z in (1.15, 1.4, 1.8, 2.4, 3.4, 5):
        A.line([P(0, floor, z), P(219, floor, z)], (70, 68, 82, 255))
    A.poly([P(92, floor, 1), P(104, floor, 1), P(110, floor, 7), P(108, floor, 7)], (150, 140, 110, 255))
    r = random.Random(5)
    walls = [(104, 92, 98), (86, 100, 106), (112, 98, 80), (80, 82, 104), (100, 86, 82)]
    for side, x in ((-1, 12), (1, 208)):
        zs = [1, 1.45, 2.05, 2.9, 4.1, 6, 9]
        for i in reversed(range(len(zs) - 1)):
            z0, z1 = zs[i], zs[i + 1]
            top = 44 + r.randint(-18, 26)
            col = walls[(i + (side > 0) * 2) % 5]
            fog = i / 7
            c = tuple(int(col[k] * (1 - fog) + (58, 62, 96)[k] * fog) for k in range(3)) + (255,)
            A.poly([P(x, top, z0), P(x, top, z1), P(x, floor, z1), P(x, floor, z0)], c)
            A.poly([P(x - side * 14, top, z0), P(x - side * 14, top, z1), P(x, top + 16, z1), P(x, top + 16, z0)],
                   mul(c, .55))                                           # atap
            zm0, zm1 = z0 + (z1 - z0) * .25, z0 + (z1 - z0) * .6
            lit = r.random() < .5
            A.poly([P(x, 116, zm0), P(x, 116, zm1), P(x, 152, zm1), P(x, 152, zm0)],
                   (248, 184, 100, 255) if lit else (34, 40, 58, 255), int(190 * (1 - fog)) if lit else 0)
            A.poly([P(x, 172, zm0), P(x, 172, zm1), P(x, floor, zm1), P(x, floor, zm0)], mul(c, .42))
            A.line([P(x, top, z0), P(x, floor, z0)], mul(c, .5))
            if i in (1, 3):                                               # lampu dinding
                lx, ly = P(x - side * 10, 96, z0 + .1)
                s = 4 / z0 + 1
                A.ell([lx - s, ly - s, lx + s, ly + s], (255, 226, 160, 255), 255)
                A.light(int(lx), int(ly + 14 / z0), int(70 / z0) + 14, int(90 / z0) + 14, (255, 188, 108), .9)
                gx, gy = P(x - side * 30, floor, z0 + .1)
                A.light(int(gx), int(gy), int(60 / z0) + 10, int(16 / z0) + 4, (255, 180, 100), .9)
    # ujung jalan
    A.rect([96, 126, 128, 158], (52, 54, 84, 255))
    A.rect([104, 134, 109, 140], (236, 180, 110, 255), 200)
    A.poly([(94, 128), (112, 114), (130, 128)], (38, 40, 66, 255))
    # motor menjauh, lampu merah
    A.ell([121, 170, 130, 182], (22, 20, 28, 255))
    A.poly([(119, 160), (132, 160), (130, 173), (121, 173)], (58, 56, 74, 255))
    A.ell([122, 150, 129, 158], (44, 42, 56, 255))
    A.rect([123, 165, 128, 167], (255, 60, 50, 255), 255)
    A.light(125, 176, 22, 18, (255, 50, 40), .9)
    for k in range(5):                                                    # kabel melintang
        y0 = 40 + k * 17
        A.line([(8 + k * 9, y0), (vx, y0 + 18 + k * 2), (212 - k * 9, y0 + 3)], (18, 16, 26, 255))
    A.line([(36, 108), (186, 96)], (20, 18, 28, 255))                    # untaian bendera
    for i in range(12):
        x, y = 40 + i * 12, 108 - i
        A.poly([(x, y), (x + 7, y), (x + 3, y + 6)], (150, 44, 52, 255) if i % 2 else (170, 168, 176, 255))
    A.ao((0, 195, 220, 230), 1, .8)
    return A


# ---------------------------------------------------------------- tanaman
def foliage(A, cx, cy, rx, ry, n, seed, flowers=False):
    r = random.Random(seed)
    base = [(36, 74, 50), (48, 94, 58), (62, 112, 62), (82, 132, 68)]
    pts = []
    for _ in range(n):
        a, d = r.random() * 6.283, math.sqrt(r.random())
        pts.append((cx + math.cos(a) * d * rx, cy + math.sin(a) * d * ry))
    pts.sort(key=lambda p: -p[1])                         # bawah dulu, atas menimpa
    for x, y in pts:
        t = (y - (cy - ry)) / (2 * ry)
        c = mul(base[min(3, max(0, int((1 - t) * 3.2 + r.random())))], 1.18 - t * .5)
        A.poly([(x - 3, y), (x, y - 2), (x + 3, y), (x, y + 2)], c)
        A.line([(x - 1, y - 1), (x + 1, y - 1)], mul(c, 1.3))
        if flowers and r.random() < .09 and t < .6:
            A.rect([x, y, x + 2, y + 2], (206, 62, 112, 255))
            A.rect([x, y, x, y], (250, 160, 180, 255))


def pohon_besar():
    A = Art(170, 220)
    A.poly([(78, 219), (82, 120), (70, 80), (80, 78), (88, 108), (96, 70), (104, 74), (94, 122), (98, 219)],
           (84, 60, 48, 255))
    for x in range(82, 96, 4):
        A.line([(x, 130), (x - 1, 215)], (58, 40, 36, 255))
    for cx, cy, rx, ry, n in ((45, 76, 44, 30, 230), (125, 70, 44, 34, 250), (86, 46, 54, 40, 360),
                              (72, 92, 30, 20, 110), (114, 98, 28, 20, 100)):
        foliage(A, cx, cy, rx, ry, n, cx + cy, True)
    bricks(A, [62, 204, 114, 219], (132, 78, 62, 255), 3)
    A.rect([60, 201, 116, 204], (150, 132, 116, 255))
    return A


def pisang():
    A = Art(120, 170)
    r = random.Random(8)
    for bx, top, s in ((52, 58, 1.0), (76, 92, .7)):
        A.poly([(bx - 4, 169), (bx - 2, top), (bx + 4, top), (bx + 7, 169)], (100, 116, 66, 255))
        for y in range(top + 12, 166, 13):
            A.line([(bx - 3, y), (bx + 6, y + 5)], (70, 80, 46, 255))
        for ang in (-175, -142, -108, -72, -38, -5):
            a = math.radians(ang)
            pts = [(bx + math.cos(a) * 56 * s * t / 12, top + math.sin(a) * 46 * s * t / 12 + 32 * s * (t / 12) ** 2)
                   for t in range(13)]
            g = r.choice([(52, 104, 64, 255), (70, 128, 70, 255), (40, 82, 56, 255)])
            up = [(x, y - math.sin(math.pi * i / 12) * 10 * s) for i, (x, y) in enumerate(pts)]
            lo = [(x, y + math.sin(math.pi * i / 12) * 10 * s) for i, (x, y) in enumerate(pts)]
            A.poly(up + lo[::-1], g)
            A.poly(up + pts[::-1], mul(g, 1.18))
            A.line(pts, mul(g, 1.55))
            for i in range(2, 12, 2):
                A.line([pts[i], (lo[i][0] + 4 * s, lo[i][1])], mul(g, .55))
    return A.outline()


# ---------------------------------------------------------------- properti
def wheel(A, x, y, r):
    A.ell([x - r, y - r, x + r, y + r], (20, 18, 26, 255))
    A.ell([x - r + 3, y - r + 3, x + r - 3, y + r - 3], (128, 132, 144, 255))
    A.ell([x - r + 5, y - r + 5, x + r - 5, y + r - 5], (46, 46, 58, 255))
    for k in range(4):
        a = k * .785
        A.line([(x - math.cos(a) * (r - 4), y - math.sin(a) * (r - 4)),
                (x + math.cos(a) * (r - 4), y + math.sin(a) * (r - 4))], (150, 154, 164, 255))


def motor(color=(160, 40, 46, 255)):
    A = Art(80, 52)
    wheel(A, 15, 39, 11)
    wheel(A, 63, 39, 11)
    A.line([(15, 39), (32, 36)], (70, 70, 80, 255), 3)
    A.line([(63, 39), (54, 12)], (150, 152, 162, 255), 3)
    A.line([(6, 42), (30, 42)], (130, 126, 134, 255), 3)
    A.poly([(5, 26), (16, 20), (38, 21), (40, 37), (28, 37), (22, 29)], color)
    A.poly([(5, 26), (16, 20), (38, 21), (30, 24), (16, 24)], mul(color, 1.45))
    A.poly([(38, 32), (50, 34), (52, 17), (60, 19), (59, 30), (51, 41), (37, 40)], mul(color, .8))
    A.d.rounded_rectangle([14, 15, 41, 22], 3, fill=(30, 26, 34, 255))
    A.line([(16, 16), (38, 16)], (84, 76, 90, 255))
    A.rect([30, 31, 47, 41], (86, 90, 100, 255))
    for x in range(32, 47, 3):
        A.line([(x, 33), (x, 39)], (50, 52, 62, 255))
    A.poly([(49, 9), (60, 10), (62, 18), (52, 17)], color)
    A.rect([59, 11, 63, 15], (255, 232, 170, 255), 120)
    A.line([(50, 9), (45, 5)], (34, 30, 36, 255), 2)
    A.ell([42, 2, 47, 6], (120, 130, 150, 255))
    A.rect([3, 25, 6, 29], (255, 90, 60, 255), 180)
    A.rect([2, 31, 10, 36], (214, 214, 206, 255))
    return A.outline()


def gerobak():
    A = Art(108, 96)
    body = (40, 102, 140, 255)
    A.rect([8, 4, 90, 12], (180, 46, 40, 255), 30)
    A.text(49, 3, "BAKSO MAS JOKO", (250, 232, 180, 255), g=130)
    for x in (12, 84):
        A.rect([x, 13, x + 2, 52], (118, 80, 52, 255))
    A.rect([14, 24, 58, 52], (150, 196, 200, 255), 70)
    A.line([(18, 26), (34, 50)], (230, 246, 248, 255), 2, 90)
    for x, y in ((22, 47), (30, 47), (38, 47), (46, 47), (26, 41), (34, 41), (42, 41)):
        A.ell([x - 4, y - 4, x + 4, y + 4], (150, 104, 82, 255), 40)
        A.rect([x - 2, y - 2, x - 1, y - 1], (210, 160, 128, 255), 40)
    A.line([(16, 30), (56, 30)], (214, 190, 110, 255), 2, 90)
    A.d.rounded_rectangle([62, 32, 84, 52], 3, fill=(158, 164, 176, 255))
    A.line([(66, 34), (66, 50)], (220, 224, 232, 255), 2)
    A.rect([66, 28, 80, 32], (112, 118, 132, 255))
    A.ell([70, 17, 76, 23], (255, 228, 160, 255), 255)
    A.light(58, 36, 62, 56, (255, 192, 108), 1.15)
    A.rect([6, 52, 92, 78], body)
    A.rect([6, 52, 92, 55], mul(body, 1.35))
    A.rect([14, 60, 84, 73], (232, 220, 180, 255), 30)
    A.text(49, 60, "BAKSO - MIE", (156, 32, 30, 255), g=30)
    A.grain((6, 56, 93, 79), .08, 2)
    wheel(A, 24, 83, 11)
    wheel(A, 72, 83, 11)
    A.line([(92, 60), (106, 50)], (118, 80, 52, 255), 3)
    A.line([(90, 78), (92, 94)], (80, 56, 40, 255), 3)
    return A.outline()


def pot(seed, big=False):
    A = Art(34, 48)
    foliage(A, 17, 20 if big else 24, 12, 15 if big else 10, 70 if big else 45, seed, seed % 2 == 1)
    A.poly([(8, 32), (26, 32), (23, 47), (11, 47)], (158, 86, 60, 255))
    A.rect([7, 30, 27, 33], (188, 108, 72, 255))
    A.line([(11, 36), (13, 45)], (196, 124, 88, 255))
    return A.outline()


def tong():
    A = Art(30, 40)
    A.poly([(3, 10), (27, 10), (24, 39), (6, 39)], (44, 80, 142, 255))
    A.side((3, 10, 28, 40), .7, 1.25)
    A.ell([2, 5, 28, 14], (64, 104, 166, 255))
    for y in (20, 29):
        A.line([(5, y), (25, y)], (30, 56, 100, 255), 2)
    A.ell([7, 0, 20, 10], (34, 30, 40, 255))
    A.ell([16, 3, 24, 9], (190, 188, 180, 255))
    return A.outline()


def galon():
    A = Art(44, 30)
    for x in (1, 16):
        A.d.rounded_rectangle([x, 5, x + 13, 29], 4, fill=(74, 144, 198, 255))
        A.rect([x + 4, 1, x + 9, 6], (62, 120, 170, 255))
        for y in (13, 20):
            A.line([(x + 1, y), (x + 12, y)], (130, 196, 232, 255))
    A.d.rounded_rectangle([31, 13, 43, 29], 5, fill=(84, 156, 82, 255))   # elpiji 3 kg
    A.rect([34, 9, 40, 13], (60, 112, 62, 255))
    A.line([(33, 18), (33, 26)], (150, 208, 140, 255))
    return A.outline()


def kursi():
    A = Art(52, 34)
    for x, c in ((2, (50, 110, 170, 255)), (32, (178, 52, 46, 255))):
        A.rect([x, 14, x + 17, 17], c)
        A.line([(x + 2, 18), (x, 33)], mul(c, .75), 2)
        A.line([(x + 15, 18), (x + 17, 33)], mul(c, .75), 2)
        A.line([(x + 2, 26), (x + 15, 26)], mul(c, .65))
    A.rect([21, 10, 31, 13], (150, 104, 66, 255))
    A.line([(23, 14), (22, 33)], (104, 72, 48, 255), 2)
    A.line([(29, 14), (30, 33)], (104, 72, 48, 255), 2)
    A.rect([23, 5, 27, 9], (226, 222, 212, 255))
    return A.outline()


def kardus():
    A = Art(48, 36)
    for x, y, w, h in ((1, 14, 24, 21), (24, 20, 20, 15), (8, 1, 18, 13)):
        A.rect([x, y, x + w, y + h], (154, 116, 76, 255))
        A.rect([x, y, x + w, y + 3], (184, 144, 98, 255))
        A.line([(x + w // 2, y), (x + w // 2, y + 6)], (206, 178, 128, 255), 2)
        A.line([(x + w, y + 3), (x + w, y + h)], (108, 80, 56, 255), 2)
    return A.outline()


def sampah():
    A = Art(46, 26)
    for x, y, c in ((2, 8, (36, 34, 48)), (18, 4, (52, 68, 106)), (30, 12, (44, 42, 56))):
        A.poly([(x + 2, y + 15), (x, y + 8), (x + 5, y + 3), (x + 7, y), (x + 9, y + 3), (x + 14, y + 8),
                (x + 12, y + 15)], c + (255,))
        A.line([(x + 3, y + 7), (x + 5, y + 12)], mul(c, 1.9))
    return A.outline()


def sangkar():
    A = Art(26, 40)
    A.line([(13, 0), (13, 8)], (30, 26, 32, 255))
    A.d.pieslice([2, 8, 24, 30], 180, 360, outline=(184, 142, 90, 255))
    for x in range(3, 25, 4):
        A.line([(x, 17), (x, 35)], (184, 142, 90, 255))
    A.rect([2, 35, 24, 38], (132, 92, 58, 255))
    A.ell([8, 24, 16, 30], (216, 184, 70, 255))
    A.ell([14, 21, 19, 26], (232, 204, 88, 255))
    A.line([(6, 31), (20, 31)], (120, 88, 56, 255))
    return A


def kucing():
    A = Art(30, 18)
    A.ell([5, 6, 24, 17], (196, 126, 62, 255))
    A.ell([17, 3, 28, 14], (208, 140, 74, 255))
    A.poly([(18, 6), (19, 0), (22, 4)], (208, 140, 74, 255))
    A.poly([(24, 4), (27, 0), (27, 7)], (196, 126, 62, 255))
    A.line([(6, 13), (1, 15), (4, 17), (12, 17)], (168, 100, 50, 255), 2)
    for x in (9, 13, 17):
        A.line([(x, 7), (x + 1, 11)], (150, 86, 44, 255))
    A.line([(21, 9), (23, 9)], (50, 30, 30, 255))
    return A.outline()


def tiang():
    A = Art(56, 270)
    A.rect([24, 8, 32, 269], (104, 102, 108, 255))
    A.side((24, 8, 33, 270), 1.3, .6)
    A.grain((24, 8, 33, 270), .12, 3)
    for y, a in ((14, 4), (32, 10), (50, 14)):
        A.rect([a, y, 55 - a, y + 3], (70, 66, 74, 255))
        for x in (a + 1, 55 - a - 3):
            A.rect([x, y - 4, x + 2, y - 1], (196, 196, 186, 255))
    A.rect([15, 70, 41, 98], (86, 92, 100, 255))
    A.line([(17, 72), (17, 96)], (140, 146, 154, 255), 2)
    for k in range(4):
        A.d.arc([10 + k * 3, 100 + k * 3, 42 + k * 3, 130 + k * 2], 0, 360, fill=(20, 18, 26, 255))
    A.line([(32, 98), (44, 140), (30, 170)], (20, 18, 26, 255))
    for y, c in ((178, (224, 214, 178)), (198, (232, 232, 226)), (214, (196, 74, 62))):
        A.rect([21, y, 35, y + 13], c + (255,))
        for yy in range(y + 3, y + 12, 3):
            A.line([(23, yy), (33, yy)], mul(c, .45))
    A.rect([22, 250, 34, 269], (188, 170, 70, 255))
    for y in (253, 261):
        A.line([(22, y), (34, y + 4)], (30, 28, 34, 255), 2)
    return A


def lampu():
    A = Art(52, 170)
    A.rect([8, 12, 12, 169], (62, 68, 78, 255))
    A.line([(12, 12), (12, 169)], (112, 118, 130, 255))
    A.line([(10, 13), (20, 5), (36, 7)], (62, 68, 78, 255), 3)
    A.poly([(32, 4), (46, 4), (50, 13), (29, 13)], (90, 96, 108, 255))
    A.rect([33, 13, 46, 16], (255, 232, 164, 255), 255)
    A.light(40, 17, 30, 22, (255, 214, 140), 1.3)
    A.light(40, 80, 66, 110, (255, 196, 112), .75)
    return A


def portal():
    A = Art(132, 180)
    for x in (4, 114):
        A.rect([x, 34, x + 13, 179], (204, 200, 192, 255))
        for y in range(46, 179, 26):
            A.rect([x, y, x + 13, y + 12], (160, 38, 40, 255))
        A.side((x, 34, x + 14, 180), 1.15, .65)
        A.ell([x - 1, 24, x + 14, 38], (160, 38, 40, 255))
    A.rect([0, 8, 131, 36], (206, 188, 130, 255))
    A.rect([3, 11, 128, 33], (26, 82, 66, 255))
    A.text(66, 13, "GG. MELATI III", (244, 238, 212, 255), FB)
    A.text(66, 1, "RT 04 / RW 02", (230, 224, 204, 255))
    A.grain((0, 8, 132, 37), .08, 4, 3)
    return A.outline()


def plang(lines, bg, fg, post=0):
    w = 14 + max(int(ImageDraw.Draw(Image.new("1", (1, 1))).textlength(s, font=F)) for s in lines)
    h = 6 + 10 * len(lines)
    A = Art(w, h + post)
    if post:
        A.rect([w // 2 - 1, h, w // 2 + 1, h + post - 1], (112, 80, 54, 255))
    A.rect([0, 0, w - 1, h - 1], bg)
    A.rect([1, 1, w - 2, 1], mul(bg, 1.25))
    for i, s in enumerate(lines):
        A.text(w // 2, 2 + 10 * i, s, fg)
    A.grain((0, 0, w, h), .09, len(lines[0]), 2)
    return A.outline()


# ---------------------------------------------------------------- latar, lantai, depan
def langit():
    A = Art(640, 360)
    top, bot = np.array((20, 28, 62)), np.array((112, 100, 146))
    t = np.clip(np.arange(360) / 230, 0, 1)[:, None]
    rows = (top + (bot - top) * t).astype(int)
    for y in range(360):
        A.line([(0, y), (639, y)], tuple(rows[y]) + (255,))
    r = random.Random(3)
    for _ in range(46):                                        # gumpalan awan
        cx, cy = r.randrange(640), r.randrange(10, 150)
        for _ in range(12):
            x, y = cx + r.randint(-40, 40), cy + r.randint(-6, 8)
            base = rows[min(359, max(0, cy))]
            A.ell([x - 22, y - 7, x + 22, y + 7], tuple(int(v * 1.09) for v in base) + (255,))
    im = A.im.filter(ImageFilter.GaussianBlur(3))
    A.im.paste(im)
    A.ell([508, 30, 530, 52], (226, 222, 204, 255), 150)
    A.ell([515, 26, 538, 49], (20, 24, 50, 255))
    return A


def gunung():
    A = Art(W, H)
    A.poly([(0, 214), (150, 108), (178, 104), (206, 112), (380, 214), (520, 168), (700, 222), (880, 122),
            (912, 118), (950, 126), (1130, 222), (W, 190), (W, H), (0, H)], (66, 72, 122, 255))
    A.poly([(150, 108), (178, 104), (206, 112), (188, 150), (170, 130), (158, 156)], (82, 88, 140, 255))
    A.poly([(880, 122), (912, 118), (950, 126), (928, 160), (908, 140), (896, 170)], (82, 88, 140, 255))
    return A


def kota_jauh(seed, col, base, spread, win, masjid=False):
    A = Art(W, H)
    r = random.Random(seed)
    x = -10
    while x < W:
        w, top = r.randint(38, 82), base + r.randint(-spread, spread)
        A.poly([(x, top + 16), (x + w // 2, top), (x + w, top + 16), (x + w, H), (x, H)], col)
        A.line([(x, top + 16), (x + w // 2, top), (x + w, top + 16)], mul(col, 1.25))
        for wx in range(x + 7, x + w - 8, 14):
            if r.random() < win:
                A.rect([wx, top + 24, wx + 4, top + 30], (206, 154, 92, 255), 150)
        if r.random() < .25:
            A.rect([x + 8, top - 8, x + 22, top + 8], (150, 90, 50, 255) if r.random() < .5 else mul(col, 1.2))
            A.line([(x + 10, top + 8), (x + 10, top + 16)], col)
        if r.random() < .2:
            A.line([(x + 30, top + 4), (x + 30, top - 18)], mul(col, 1.3))
            A.line([(x + 24, top - 16), (x + 36, top - 16)], mul(col, 1.3))
        if r.random() < .45:
            for _ in range(36):
                px, py = x + w + r.randint(-18, 18), top + 18 + r.randint(-14, 12)
                A.ell([px - 6, py - 5, px + 6, py + 5], mul(col, r.uniform(.7, .95)))
        x += w - 5
    if masjid:
        c = mul(col, 1.3)
        A.rect([424, 150, 506, H], c)
        A.d.pieslice([436, 116, 494, 184], 180, 360, fill=c)
        A.line([(465, 116), (465, 102)], c, 2)
        A.d.arc([460, 92, 472, 104], 40, 300, fill=(230, 204, 120, 255), width=2)
        A.rect([520, 98, 530, H], c)
        A.d.pieslice([518, 86, 532, 108], 180, 360, fill=c)
        A.rect([523, 114, 526, 119], (240, 200, 130, 255), 220)
    return A


def lantai():
    A = Art(W, H)
    r = random.Random(12)
    y, hgt = BY - 4, 4
    while y < CURB:                                    # ubin makin besar ke depan
        wid = hgt * 5
        x = -r.randint(0, wid)
        while x < W:
            c = mul((104, 98, 102), r.uniform(.84, 1.14))
            A.rect([x, y, x + wid - 1, min(CURB, y + hgt - 1)], (58, 54, 62, 255))
            A.rect([x + 1, y + 1, x + wid - 2, min(CURB, y + hgt - 2)], c)
            A.line([(x + 1, y + 1), (x + wid - 2, y + 1)], mul(c, 1.2))
            if r.random() < .07:
                A.line([(x + 3, y + 1), (x + wid // 2, y + hgt - 2), (x + wid - 4, y + 2)], mul(c, .6))
            x += wid
        y += hgt
        hgt += 2
    A.rect([0, BY + 9, W, BY + 11], (150, 124, 56, 255))          # garis ubin pemandu
    for x in range(0, W, 6):
        A.line([(x, BY + 9), (x, BY + 11)], (96, 80, 46, 255))
    A.grain((0, BY - 4, W, CURB), .1, 6)
    A.ao((0, BY - 4, W, BY + 8), .5, 1)
    for x in range(0, W, 34):                                     # kanstin
        A.rect([x, CURB, x + 32, CURB + 7], (112, 108, 112, 255))
        A.line([(x, CURB), (x + 32, CURB)], (168, 162, 160, 255))
        A.rect([x, CURB + 6, x + 32, CURB + 7], (70, 66, 74, 255))
    A.rect([0, CURB + 8, W, CURB + 10], (20, 20, 28, 255))
    for x in (250, 640, 1010):                                    # saringan got
        A.rect([x, CURB + 1, x + 30, CURB + 6], (24, 24, 32, 255))
        for k in range(x + 3, x + 30, 5):
            A.line([(k, CURB + 1), (k, CURB + 6)], (96, 96, 104, 255))
    A.rect([0, CURB + 11, W, H], (40, 40, 52, 255))
    A.grain((0, CURB + 11, W, H), .24, 7)
    for x in range(20, W, 130):
        A.line([(x, 330), (x + 12, 336), (x + 20, 346), (x + 36, 350)], (24, 24, 34, 255))
    for _ in range(150):                                          # daun & kerikil
        x, yy = r.randrange(W), r.randrange(BY + 4, H)
        A.rect([x, yy, x + r.randint(1, 3), yy], r.choice([(92, 110, 60), (140, 108, 60), (150, 146, 140)]) + (255,))
    for x in range(8, W, 57):                                     # rumput sela
        xx = x + r.randint(-10, 10)
        for k in range(5):
            A.line([(xx + k, BY + 1), (xx + k + r.randint(-3, 3), BY - r.randint(2, 7))], (60, 96, 58, 255))
    return A


def depan():
    A = Art(W, H)
    r = random.Random(44)
    for cx in (36, 560, 946, 1244):
        for _ in range(70):
            x = cx + r.randint(-48, 48)
            A.line([(x, 360), (x + r.randint(-12, 12), 360 - r.randint(8, 36))], (9, 12, 22, 255), 2)
    for cx, cy in ((96, -6), (740, -14), (1180, 0)):               # daun menjuntai dekat kamera
        for _ in range(130):
            x, y = cx + r.gauss(0, 34), cy + abs(r.gauss(0, 16))
            A.poly([(x - 6, y), (x, y - 3), (x + 6, y + 1), (x, y + 4)], (10, 18, 24, 255))
    return A


def kabel():
    A = Art(W, 170)
    r = random.Random(11)
    anchors = [-60, 180, 560, 660, 1010, 1340]
    for a, b in zip(anchors, anchors[1:]):
        for k in range(9):
            y0, y1 = 12 + r.randint(0, 56), 12 + r.randint(0, 56)
            sag = r.randint(5, 30) * (b - a) / 350
            pts = [(a + (b - a) * t / 36, y0 + (y1 - y0) * t / 36 + math.sin(math.pi * t / 36) * sag)
                   for t in range(37)]
            A.line(pts, (8, 8, 16, 255), 2 if k % 4 == 0 else 1)
    for x in (262, 815):                                           # sepatu & layangan nyangkut
        A.line([(x, 54), (x - 2, 70)], (8, 8, 16, 255))
        A.poly([(x - 2, 66), (x + 6, 76), (x - 2, 88), (x - 10, 76)], (150, 56, 64, 255))
        A.line([(x - 2, 88), (x - 8, 104)], (120, 110, 130, 255))
    return A
