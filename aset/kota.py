"""Kota kecil dalam 3D: blok bangunan, gang, persimpangan, interior, kabel, lampu.
Satuan dunia: tinggi pemeran +/- 74. Trotoar y=0, jalan y=-10, tepi trotoar z=-58.
Tekstur arsitektur: 1 texel = TX unit dunia.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import kendaraan as KD
import motor as MB
import tekstur as T
from tekstur import Art, mul
from mesin import KIND_SURF, Scene, scale_at

TX = 1.3
CURB = -58.0
SW_SIMPANG = 40.0          # lebar trotoar di kedua sisi jalan samping
ROAD = -10.0
D = 360.0


def solid(c):
    A = Art(1, 1)
    A.rect([0, 0, 0, 0], tuple(c[:3]) + (255,))
    return A


def tx(w):
    return max(1, int(round(w / TX)))


# ---------------------------------------------------------------- pelukis detail (koordinat texel)
def hole(A, b):
    A.d.rectangle(b, fill=(0, 0, 0, 0))
    A.de.rectangle(b, fill=0)


def bulat(A, b, r, c, g=0):
    A.d.rounded_rectangle(b, r, fill=c)
    A.de.rounded_rectangle(b, r, fill=g)


def window(A, x, y, w, h, lit=False, frame=(70, 56, 46), curtain=None, bars=True, seed=0):
    r = random.Random(seed + x * 7 + y)
    A.rect([x - 2, y - 2, x + w + 2, y + h + 2], mul(frame, .7))
    A.rect([x, y, x + w, y + h], frame)
    gx0, gy0, gx1, gy1 = x + 2, y + 2, x + w - 2, y + h - 2
    if lit:
        A.rect([gx0, gy0, gx1, gy1], (252, 196, 112, 255), 170)
        if curtain:
            cw = (gx1 - gx0) // 3
            A.rect([gx0, gy0, gx0 + cw, gy1], curtain, 90)
            A.rect([gx1 - cw + 2, gy0, gx1, gy1], curtain, 90)
            for xx in range(gx0 + 1, gx0 + cw, 2):
                A.line([(xx, gy0), (xx, gy1)], mul(curtain, .82), g=80)
        if r.random() < .5:                                    # siluet isi ruangan
            A.rect([gx0 + (gx1 - gx0) // 2, gy1 - (gy1 - gy0) // 3, gx1 - 3, gy1], (150, 90, 60, 255), 60)
    else:
        for yy in range(gy0, gy1 + 1):                          # kaca gelap memantulkan langit
            t = (yy - gy0) / max(1, gy1 - gy0)
            A.line([(gx0, yy), (gx1, yy)], (int(40 + 30 * t), int(48 + 30 * t), int(70 + 30 * t), 255))
        A.line([(gx0 + 2, gy1 - 2), (gx0 + (gx1 - gx0) // 2, gy0 + 2)], (92, 106, 130, 255))
        if curtain:
            A.rect([gx0, gy0, gx1, gy0 + (gy1 - gy0) // 3], mul(curtain, .55))
    A.line([(x + w // 2, y), (x + w // 2, y + h)], frame)
    if bars:
        for bx in range(x + 4, x + w - 1, 5):
            A.line([(bx, y), (bx, y + h)], (34, 32, 38, 255))
        for by in (y + h // 3, y + 2 * h // 3):
            A.line([(x, by), (x + w, by)], (34, 32, 38, 255))
    A.rect([x - 3, y + h + 2, x + w + 3, y + h + 4], (150, 142, 130, 255))
    A.ao((x - 3, y - 6, x + w + 4, y - 1), 1, .7)


def door(A, x, y, w, h, col, style="panel"):
    A.rect([x - 2, y - 2, x + w + 2, y + h], (52, 40, 36, 255))
    A.rect([x, y, x + w, y + h], col)
    if style == "panel":
        hw = w // 2
        for dx in (0, hw):
            A.line([(x + dx, y), (x + dx, y + h)], mul(col, .6))
            for y0, y1 in ((y + 4, y + h // 2 - 2), (y + h // 2 + 2, y + h - 4)):
                A.rect([x + dx + 3, y0, x + dx + hw - 3, y1], mul(col, .84))
                A.line([(x + dx + 3, y0), (x + dx + hw - 3, y0)], mul(col, .62))
        A.rect([x + hw - 2, y + h // 2, x + hw - 1, y + h // 2 + 2], (220, 190, 110, 255))
    elif style == "besi":
        for bx in range(x + 3, x + w, 4):
            A.line([(bx, y), (bx, y + h)], mul(col, .7))
        A.rect([x, y + h // 2 - 2, x + w, y + h // 2], mul(col, .6))
    A.ao((x, y, x + w + 1, y + 8), .6, 1)


def rolling(A, x, y, w, h, col, open_h=0):
    """Rolling door; bagian bawah setinggi open_h dibiarkan berlubang (melihat interior)."""
    A.rect([x - 3, y - 6, x + w + 3, y], mul(col, .6))
    for yy in range(y, y + h - open_h, 3):
        A.line([(x, yy), (x + w, yy)], mul(col, 1.08))
        A.line([(x, yy + 1), (x + w, yy + 1)], mul(col, .84))
        A.line([(x, yy + 2), (x + w, yy + 2)], mul(col, .7))
    A.grain((x, y, x + w + 1, y + h - open_h), .07, x + y, 2)
    if open_h:
        A.rect([x, y + h - open_h - 3, x + w, y + h - open_h - 1], (60, 58, 62, 255))
        hole(A, [x, y + h - open_h, x + w, y + h])
    A.streaks((x, y, x + w, y + h - open_h), w // 8, x, .82)


def ac(A, x, y):
    A.rect([x, y, x + 22, y + 15], (194, 192, 184, 255))
    A.ell([x + 3, y + 2, x + 14, y + 13], (70, 72, 78, 255))
    for k in range(4):
        A.line([(x + 4 + k * 2, y + 3), (x + 12 - k * 2, y + 12)], (120, 122, 128, 255))
    A.rect([x + 16, y + 3, x + 20, y + 12], (160, 158, 150, 255))
    A.rect([x - 1, y + 15, x + 23, y + 16], (90, 88, 86, 255))
    A.line([(x + 20, y + 16), (x + 20, y + 40)], (60, 120, 160, 255))           # selang air AC
    A.ao((x, y + 16, x + 23, y + 24), .65, 1)


def pipe(A, x, y0, y1, c=(150, 146, 136)):
    A.rect([x, y0, x + 2, y1], c + (255,))
    A.line([(x, y0), (x, y1)], mul(c, 1.2))
    for y in range(y0 + 10, y1, 28):
        A.rect([x - 1, y, x + 3, y + 1], mul(c, .6))


def meter(A, x, y):
    A.rect([x, y, x + 9, y + 13], (184, 182, 176, 255))
    A.rect([x + 2, y + 2, x + 7, y + 6], (40, 50, 60, 255))
    A.line([(x + 4, y), (x + 4, y - 30)], (20, 18, 24, 255))


def ad_wall(A, box, bg, lines, seed):
    """Iklan dicat di dinding, pudar."""
    x0, y0, x1, y1 = box
    A.rect(box, bg)
    for s, dy, col, font in lines:
        A.text((x0 + x1) // 2, y0 + dy, s, col, font)
    A.grain((x0, y0, x1 + 1, y1 + 1), .16, seed, 3)
    A.streaks((x0, y0, x1, y1), (x1 - x0) // 5, seed, .78)
    r = random.Random(seed)
    for _ in range((x1 - x0) // 14):
        x, y = r.randint(x0, x1 - 8), r.randint(y0, y1 - 6)
        A.rect([x, y, x + r.randint(3, 9), y + r.randint(2, 5)], (150, 140, 128, 255))


def plant_ledge(A, x, y, n, seed):
    r = random.Random(seed)
    for i in range(n):
        px = x + i * 11
        T.foliage(A, px + 4, y - 5, 5, 5, 16, seed + i, r.random() < .4)
        A.rect([px, y - 2, px + 8, y + 3], (160, 90, 62, 255))


def wall(w, h, col, seed, moss=True):
    A = Art(w, h)
    T.plaster(A, [0, 0, w - 1, h - 1], col, seed)
    if not moss:
        A.rect([0, h - 8, w - 1, h - 1], mul(col, .75))
    return A


def parapet(A, w, c):
    A.rect([0, 0, w - 1, 6], mul(c, 1.12))
    A.rect([0, 6, w - 1, 8], mul(c, .55))
    A.ao((0, 8, w, 18), .55, 1)


def wires_on(A, pts, c=(16, 14, 22, 255)):
    A.line(pts, c)


# ---------------------------------------------------------------- massa bangunan (volume)
def top_of(A, k=.7):
    """Tinggi dunia bagian padat fasad (abaikan ornamen/papan yang mencuat di atas)."""
    a = np.array(A.im)[..., 3] > 110
    rows = np.where(a.mean(1) >= k)[0]
    return (A.h - (rows[0] if len(rows) else 0)) * TX


def fasad_belakang(w, h, col, seed, lit=.35, toko=False):
    """Fasad rumah/ruko baris belakang atau sisi bangunan: jendela per lantai, AC, pipa, list lantai, noda."""
    A = wall(w, h, col, seed)
    r = random.Random(seed)
    curtains = [(150, 60, 70, 255), (80, 120, 150, 255), (200, 180, 120, 255), (120, 150, 100, 255)]
    y = 16
    while y < h - (70 if toko else 40):
        x = 8 + r.randint(0, 10)
        while x < w - 34:
            k = r.random()
            if k < .62:
                ww = r.choice((22, 28, 34))
                window(A, x, y, ww, 24, r.random() < lit, curtain=r.choice(curtains), bars=r.random() < .6, seed=seed + x + y)
                x += ww + r.randint(14, 26)
            elif k < .78 and x < w - 30:
                ac(A, x, y + 4)
                x += 34
            else:
                x += r.randint(16, 30)
        A.rect([0, y + 34, w - 1, y + 36], mul(col, .7))
        A.ao((0, y + 37, w, y + 44), .5, 1)
        y += 64
    if toko:
        y0 = h - 62
        for x in range(4, w - 40, 62):
            if r.random() < .5:
                rolling(A, x, y0, 54, 62, mul(col, .7), 0)
            else:
                door(A, x + 10, y0 + 6, 30, 56, r.choice([(90, 70, 56, 255), (60, 90, 86, 255)]))
    for _ in range(max(1, w // 90)):
        pipe(A, r.randint(4, max(5, w - 6)), 8, h - 2)
    parapet(A, w, col)
    A.streaks((0, 8, w, h), max(2, w // 12), seed, .84)
    return A


def segitiga(A):
    """Potong tekstur menjadi segitiga (dinding pelana): puncak di tengah atas."""
    arr = np.array(A.im)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    half = (yy + 1) / h * (w / 2)
    arr[np.abs(xx + .5 - w / 2) > half, 3] = 0
    A.im.paste(Image.fromarray(arr))
    em = np.array(A.e)
    em[arr[..., 3] == 0] = 0
    A.e.paste(Image.fromarray(em))
    return A


def pelana_tex(w, h, col, seed):
    A = wall(w, h, col, seed, moss=False)
    cx = w // 2
    if h > 26:
        for k in range(3):                                   # roster ventilasi di tengah pelana
            A.rect([cx - 7 + k * 5, h - 18, cx - 4 + k * 5, h - 12], mul(col, .45))
    A.rect([0, h - 3, w, h], mul(col, .6))
    return segitiga(A)


def lisplang(w, c=(230, 226, 214, 255)):
    A = Art(w, 4)
    A.rect([0, 0, w, 3], c)
    A.line([(0, 3), (w, 3)], mul(c, .6))
    return A


def toren(c=(214, 116, 44)):
    A = Art(24, 36)
    for x in (3, 19):                                        # kaki besi
        A.rect([x, 22, x + 1, 35], (60, 60, 66, 255))
    A.rect([2, 22, 21, 23], (70, 70, 76, 255))
    A.ell([2, 2, 21, 8], mul(c, 1.15))
    A.rect([2, 5, 21, 21], c + (255,))
    for y in (9, 14, 19):
        A.line([(2, y), (21, y)], mul(c, .78))
    A.rect([2, 5, 5, 21], mul(c, .7))
    A.rect([16, 5, 18, 21], mul(c, 1.25))
    A.rect([10, 0, 13, 3], mul(c, .8))
    return A.outline()


def antena():
    A = Art(34, 60)
    d = (40, 40, 48, 255)
    A.line([(17, 59), (17, 4)], d)
    for i, y in enumerate((6, 12, 18, 24)):
        hw = 15 - i * 3
        A.line([(17 - hw, y), (17 + hw, y)], d)
    A.line([(17, 30), (3, 59)], (60, 60, 70, 255))
    return A


class Massa:
    """Pembuat volume bangunan: fasad, dua sisi, dinding belakang, atap dak/pelana, toren & antena."""

    def __init__(self, B):
        self.B = B
        self.jejak = []            # (x0, x1, z0, z1, y0, puncak, seed): diperiksa periksa_tumpang()

    def blok(self, x0, x1, z0, z1, y0, h, col, seed, front="auto", sides=(True, True), back=True,
             roof="dak", roof_col=(150, 74, 54, 255), rh=60, eave=10, extras=(), lit=.35, toko=False):
        B, S = self.B, self.B.S
        self.jejak.append((min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), y0, y0 + h, seed))
        top = y0 + h
        w, d = x1 - x0, z1 - z0
        col = tuple(col[:3]) + (255,)
        if front == "auto":
            front = fasad_belakang(tx(w), tx(h), col, seed, lit, toko)
        if front is not None:
            S.add(front, (x0, top, z0), (w, 0, 0), (0, -h, 0))
        for k, (on, x, f) in enumerate(((sides[0], x0, -1), (sides[1], x1, +1))):
            if on:
                A = fasad_belakang(tx(d), tx(h), mul(col, .9), seed + 11 + k, lit * .6)
                A.side((0, 0, A.w, A.h), .75 if f < 0 else 1.0, 1.0 if f < 0 else .75)
                B.side_fit(A, x, z0, z1, y0, top, f)
        if back:
            B.plate(mul(col, .55), x0, x1, y0, top, z1, seed)
        if roof == "pelana_x":                                  # bubungan sejajar jalan
            zm = (z0 + z1) / 2
            for ze_ in (z0 - eave, z1 + eave):
                L = math.hypot(rh, abs(zm - ze_))
                R = roof_tex(tx(w + 2 * eave), tx(L), roof_col, seed + int(ze_))
                S.add(R, (x0 - eave, top + rh, zm), (w + 2 * eave, 0, 0), (0, -rh, ze_ - zm), two=True)
            for x, f in ((x0, -1), (x1, +1)):
                B.side_fit(pelana_tex(tx(d), tx(rh), mul(col, .92), seed + 3), x, z0, z1, top, top + rh, f, two=True)
            S.add(lisplang(tx(w + 2 * eave)), (x0 - eave, top + 2, z0 - eave), (w + 2 * eave, 0, 0), (0, -4, 0))
        elif roof == "pelana_z":                                # bubungan tegak lurus jalan, pelana menghadap jalan
            xm = (x0 + x1) / 2
            L = math.hypot(rh, w / 2 + eave)
            for xe_, sgn in ((x0 - eave, -1), (x1 + eave, 1)):
                R = roof_tex(tx(d + 2 * eave), tx(L), roof_col, seed + int(xe_))
                S.add(R, (xm, top + rh, z0 - eave), (0, 0, d + 2 * eave), (xe_ - xm, -rh, 0), two=True)
            for z in (z0, z1):
                G = pelana_tex(tx(w), tx(rh), mul(col, 1.0), seed + 5)
                S.add(G, (x0, top + rh, z), (w, 0, 0), (0, -rh, 0), two=True)
            S.add(lisplang(tx(w / 2 + eave + 4)), (x0 - eave, top, z0 - eave - .5), (w / 2 + eave, rh, 0), (0, -3, 0), two=True)
            S.add(lisplang(tx(w / 2 + eave + 4)), (xm, top + rh, z0 - eave - .5), (w / 2 + eave, -rh, 0), (0, -3, 0), two=True)
        r = random.Random(seed)
        for e in extras:
            if e == "toren":
                c = r.choice([(214, 116, 44), (60, 110, 170), (226, 222, 210)])
                B.bill(toren(c), x0 + w * r.uniform(.2, .8), top, z0 + d * r.uniform(.3, .7), shadow=0)
            elif e == "antena":
                B.bill(antena(), x0 + w * r.uniform(.15, .85), top + (rh if roof.startswith("pelana") else 0) - 6,
                       z0 + d * .5, shadow=0)
        return top + (rh if roof.startswith("pelana") else 0)

    def mundur(self, x0, x1, z0, jarak=4.0):
        """z depan paling dekat untuk blok baru di x0..x1 supaya berada di belakang semua blok yang sudah ada."""
        for (bx0, bx1, bz0, bz1, *_r) in self.jejak:
            if min(x1, bx1) - max(x0, bx0) > .5 and bz0 < z0 + 140 and bz1 > z0:
                z0 = bz1 + jarak
        return z0

    def periksa_tumpang(self, papan=(), tol=.5):
        """Aturan tata letak: bangunan tidak boleh saling menimpa dan papan nama tidak boleh tertutup.

        1. Jejak dua blok (x-z) tidak boleh beririsan bila rentang tingginya juga beririsan (bersentuhan boleh).
        2. Papan/fasad (x0, x1, z, y0, y1, pemilik) tidak boleh berada di dalam atau di belakang muka blok lain yang
           menutup rentang x-nya: blok dengan z0 < z (yang lebih maju) dan z1 > z - tol.
        3. Dua papan milik bangunan berbeda tidak boleh bertumpuk dilihat dari depan (x dan y beririsan).
        Mengembalikan daftar pelanggaran; kosong = lolos."""
        salah = []
        J = self.jejak

        def iris(a0, a1, b0, b1):
            return min(a1, b1) - max(a0, b0) > tol

        for i in range(len(J)):
            for k in range(i + 1, len(J)):
                a, b = J[i], J[k]
                if iris(a[0], a[1], b[0], b[1]) and iris(a[2], a[3], b[2], b[3]) and iris(a[4], a[5], b[4], b[5]):
                    salah.append("blok %d x%.0f-%.0f z%.0f-%.0f menimpa blok %d x%.0f-%.0f z%.0f-%.0f"
                                 % (a[6], a[0], a[1], a[2], a[3], b[6], b[0], b[1], b[2], b[3]))
        for (x0, x1, z, y0, y1, nama) in papan:
            for (bx0, bx1, bz0, bz1, by0, by1, seed) in J:
                if bz0 < z - tol and bz1 > z - tol and iris(x0, x1, bx0, bx1) and iris(y0, y1, by0, by1):
                    salah.append("papan %s x%.0f-%.0f z%.0f tertutup blok %d x%.0f-%.0f z%.0f-%.0f"
                                 % (nama, x0, x1, z, seed, bx0, bx1, bz0, bz1))
        for i in range(len(papan)):
            for k in range(i + 1, len(papan)):
                a, b = papan[i], papan[k]
                if a[5] != b[5] and iris(a[0], a[1], b[0], b[1]) and iris(a[3], a[4], b[3], b[4]):
                    salah.append("papan %s dan %s bertumpuk" % (a[5], b[5]))
        return salah


# ---------------------------------------------------------------- bangunan pembentuk scene
class Builder:
    def __init__(self):
        self.S = Scene(D)
        self.shadows = self.S.shadows
        self.attach = []           # titik kabel di fasad
        self.notes = []

    # --- primitif -------------------------------------------------------
    def front(self, A, x0, y0, z, **kw):
        return self.S.front(A, x0, y0, z, s=TX, **kw)

    def side(self, A, x, z0, y0, facing, **kw):
        return self.S.side(A, x, z0, y0, facing, s=TX, **kw)

    def floor(self, A, x0, z_near, y, s=1.0, wet=.3, **kw):
        return self.S.floor(A, x0, z_near, y, sx=s, sz=s, wet=wet, **kw)

    def ceil(self, A, x0, z_near, y, s=TX):
        return self.S.ceiling(A, x0, z_near, y, sx=s, sz=s)

    def tilt(self, A, x0, x1, y_front, z_front, y_back, z_back, two=True):
        """Bidang miring (atap, kanopi) dari tepi depan ke tepi belakang."""
        return self.S.add(A, (x0, y_back, z_back), (x1 - x0, 0, 0), (0, y_front - y_back, z_front - z_back), two=two)

    def tilt_side(self, A, x, z0, z1, y_top, y_out, out, facing):
        """Kanopi pada dinding samping (sejajar z), menjorok sejauh 'out' ke arah facing."""
        if facing > 0:
            return self.S.add(A, (x, y_top, z0), (0, 0, z1 - z0), (out, y_out - y_top, 0), two=True)
        return self.S.add(A, (x, y_top, z1), (0, 0, z0 - z1), (-out, y_out - y_top, 0), two=True)

    def bill(self, A, cx, y0, z, s=None, shadow=.5):
        s = s or TX                    # ukuran dunia tetap (bukan ukuran layar tetap)
        q = self.S.bill(A, cx, y0, z, s=s)
        if shadow:
            w = A.w * s
            self.shadows.append((cx, z + 2, w * .55, 7, shadow))
        return q

    def light(self, p, c, r, k=1.0, flick=0.0):
        self.S.light(p, c, r, k, flick)

    def plate(self, c, x0, x1, y0, y1, z, seed=0):
        """Bidang depan polos berukuran pas (dinding penutup)."""
        A = Art(max(2, int((x1 - x0) / TX)), max(2, int((y1 - y0) / TX)))
        A.rect([0, 0, A.w, A.h], c)
        A.grain((0, 0, A.w, A.h), .1, seed)
        return self.S.add(A, (x0, y1, z), (x1 - x0, 0, 0), (0, -(y1 - y0), 0))

    def side_fit(self, A, x, z0, z1, y0, y1, facing, two=False):
        """Dinding samping yang direntang pas ke z0..z1, y0..y1."""
        if facing > 0:
            return self.S.add(A, (x, y1, z0), (0, 0, z1 - z0), (0, y0 - y1, 0), two=two)
        return self.S.add(A, (x, y1, z1), (0, 0, z0 - z1), (0, y0 - y1, 0), two=two)

    def box(self, x0, x1, z0, z1, y0, y1, front=None, left=None, right=None, top=None):
        if front is not None:
            self.front(front, x0, y0, z0)
        if left is not None:
            self.side(left, x0, z0, y0, -1)
        if right is not None:
            self.side(right, x1, z0, y0, +1)
        if top is not None:
            self.S.floor(top, x0, z0, y1, sx=(x1 - x0) / top.w, sz=(z1 - z0) / top.h, wet=.0)

    def recess(self, x0, x1, y0, y1, zf, zb, back, wall_col, seed, light=None, side_art=(None, None),
               floor_col=(88, 82, 80), tutup=True):
        """Ruang menjorok ke dalam. tutup=False bila dinding belakang berlubang (pintu ke ruang berikutnya)."""
        w, h, dz = x1 - x0, y1 - y0, zb - zf
        if tutup:
            self.plate(mul(wall_col, .7), x0 - 2, x1 + 2, y0, y1 + 2, zb + .8)   # penutup belakang, cegah bolong
        self.front(back, x0, y0, zb)
        for k, (x, f) in enumerate(((x0, +1), (x1, -1))):
            A = side_art[k] or wall(tx(dz), tx(h), wall_col, seed + k)
            A.ao((0, 0, A.w, A.h), 1, 1)
            A.side((0, 0, A.w, A.h), .55 if f > 0 else 1.0, 1.0 if f > 0 else .55)
            self.side(A, x, zf, y0, f)
        C = Art(tx(w), tx(dz))
        C.rect([0, 0, C.w, C.h], mul(wall_col, .62))
        for xx in range(0, C.w, 18):
            C.line([(xx, 0), (xx, C.h)], mul(wall_col, .5))
        self.ceil(C, x0, zf, y1)
        F = Art(int(w), int(dz))
        r = random.Random(seed)
        for yy in range(0, F.h, 10):
            for xx in range(0, F.w, 10):
                F.rect([xx, yy, xx + 9, yy + 9], mul(floor_col, r.uniform(.86, 1.1)))
        F.ao((0, 0, F.w, F.h), .45, 1)
        self.S.floor(F, x0, zf, y0, sx=1, sz=1, wet=.05)
        if light:
            p, c, rr, k = light
            self.light(p, c, rr, k)


# ---------------------------------------------------------------- lantai & kanstin
def sidewalk_tex(x0, x1, z0, z1, fronts, seed=1):
    """Trotoar: ubin 30x30, garis kuning pemandu, noda, daun. fronts = [(xa, xb, z_fasad)] untuk AO."""
    w, L = int(x1 - x0), int(z1 - z0)
    A = Art(w, L)
    r = random.Random(seed)
    base = (112, 106, 108)
    A.rect([0, 0, w, L], (60, 56, 64, 255))
    for zz in range(0, L, 30):
        for xx in range(-(zz // 30 % 2) * 15, w, 30):
            c = mul(base, r.uniform(.84, 1.14))
            A.rect([xx + 1, zz + 1, xx + 29, zz + 29], c)
            A.line([(xx + 1, zz + 1), (xx + 28, zz + 1)], mul(c, 1.15))
            if r.random() < .08:
                A.line([(xx + 3, zz + r.randint(4, 26)), (xx + 15, zz + r.randint(4, 26)), (xx + 27, zz + r.randint(4, 26))],
                       mul(c, .6))
            if r.random() < .05:
                A.rect([xx + 2, zz + 2, xx + 28, zz + 28], mul(c, .78))
    zt = L - int(-30 - z0)                                  # garis kuning pemandu di z=-30..-22
    for xx in range(0, w, 30):
        A.rect([xx + 1, L - int(-22 - z0), xx + 29, L - int(-30 - z0)], (168, 138, 52, 255))
        for k in range(xx + 4, xx + 28, 5):
            A.line([(k, L - int(-22 - z0) + 1), (k, L - int(-30 - z0) - 1)], (130, 104, 40, 255))
    A.grain((0, 0, w, L), .1, seed + 1)
    for xa, xb, zf in fronts:                               # AO di kaki fasad
        v = L - int(zf - z0)
        A.ao((int(xa - x0), max(0, v), int(xb - x0), min(L, v + 22)), .35, 1)
    for _ in range(w // 9):                                  # noda, daun, kerikil, puntung
        x, y = r.randrange(w), r.randrange(L)
        k = r.random()
        if k < .4:
            A.ell([x, y, x + r.randint(6, 26), y + r.randint(3, 9)], (78, 74, 80, 255))
        elif k < .7:
            A.rect([x, y, x + 2, y + 1], r.choice([(96, 116, 60), (150, 110, 60), (120, 80, 50)]) + (255,))
        else:
            A.rect([x, y, x + 1, y], (210, 206, 196, 255))
    A.grain((0, 0, w, L), .06, seed + 2, 8)
    return A


def asphalt_tex(w, L, seed, lines=None):
    """Aspal: butiran agregat, tambalan baru (gelap) dan lama (pudar), retak bercabang, noda oli."""
    A = Art(w, L)
    A.rect([0, 0, w, L], (76, 76, 84, 255))
    A.grain((0, 0, w, L), .28, seed)
    A.grain((0, 0, w, L), .12, seed + 1, 6)
    A.grain((0, 0, w, L), .08, seed + 2, 24)
    r = random.Random(seed)
    for _ in range(w * L // 7000):                         # tambalan
        x, y = r.randrange(w), r.randrange(L)
        ww, hh = r.randint(20, 80), r.randint(10, 40)
        baru = r.random() < .6
        c = (56, 56, 64, 255) if baru else (92, 92, 96, 255)
        A.rect([x, y, x + ww, y + hh], c)
        A.grain((x, y, x + ww, y + hh), .2, x + y)
        A.line([(x, y), (x + ww, y)], (40, 40, 48, 255) if baru else (108, 108, 112, 255))
    for _ in range(w * L // 26):                           # butiran agregat terang / gelap
        x, y = r.randrange(w), r.randrange(L)
        A.rect([x, y, x, y], r.choice([(128, 128, 134, 255), (112, 112, 120, 255), (146, 142, 136, 255), (40, 40, 46, 255)]))
    for _ in range(w * L // 3500):                         # retak bercabang
        x, y = r.randrange(w), r.randrange(L)
        pts = [(x, y)]
        for _k in range(r.randint(2, 5)):
            x, y = x + r.randint(-14, 14), y + r.randint(3, 12)
            pts.append((x, y))
        A.line(pts, (34, 34, 40, 255))
        if r.random() < .5:
            bx, by = pts[len(pts) // 2]
            A.line([(bx, by), (bx + r.randint(-12, 12), by + r.randint(4, 10))], (30, 30, 36, 255))
    for _ in range(w * L // 30000):                        # noda oli
        x, y = r.randrange(w), r.randrange(L)
        A.ell([x, y, x + r.randint(10, 30), y + r.randint(4, 9)], (48, 46, 56, 255))
        A.ell([x + 3, y + 1, x + 8, y + 3], (84, 74, 100, 255))
    if lines:
        lines(A)
    return A


def curb_tex(w, h=10, seed=2):
    A = Art(w, h)
    for i, x in enumerate(range(0, w, 20)):
        A.rect([x, 0, x + 19, h - 1], (210, 206, 198, 255) if i % 2 else (40, 38, 44, 255))
        A.line([(x, 0), (x + 19, 0)], (230, 226, 220, 255) if i % 2 else (70, 68, 74, 255))
    A.grain((0, 0, w, h), .14, seed)
    A.ao((0, 0, w, h), 1, .6)
    return A


# ---------------------------------------------------------------- fasad
def rumah_tingkat():
    w, h = 200, 214
    c = (150, 128, 108, 255)
    A = wall(w, h, c, 10)
    parapet(A, w, c)
    window(A, 24, 34, 50, 44, True, curtain=(150, 60, 70, 255))
    window(A, 120, 34, 50, 44, False, curtain=(90, 110, 90, 255))
    ac(A, 84, 40)
    A.rect([0, 92, w - 1, 98], (112, 100, 92, 255))                   # lis lantai 2
    A.ao((0, 99, w, 112), .5, 1)
    door(A, 22, 128, 46, 86, (66, 104, 94, 255))
    A.rect([46, 115, 62, 123], (214, 210, 196, 255))
    A.text(54, 114, "07", (28, 36, 56, 255))
    window(A, 92, 132, 72, 44, True, curtain=(200, 190, 150, 255), seed=2)
    A.ell([76, 122, 82, 128], (255, 232, 170, 255), 255)
    T.bricks(A, [0, 196, w - 1, 213], (120, 74, 60, 255), 3)
    meter(A, 180, 150)
    pipe(A, 194, 6, 196)
    return A


JEMURAN_BALKON = ((40, (206, 200, 188)), (64, (150, 68, 88)), (140, (60, 90, 140)))


def balkon():
    w, h = 200, 40
    A = Art(w, h)
    for x in range(2, w, 7):
        A.line([(x, 6), (x, 34)], (44, 48, 56, 255))
    A.line([(0, 6), (w, 6)], (70, 74, 84, 255), 2)
    A.rect([0, 34, w - 1, 39], (120, 108, 98, 255))
    # jemuran dibuat sebagai quad terpisah (lihat JEMURAN_BALKON) supaya bisa bergoyang di Godot
    for x in (8, 170):
        T.foliage(A, x + 8, 27, 9, 7, 30, x, True)
        A.rect([x + 2, 28, x + 14, 34], (160, 90, 62, 255))
    return A


def warung_front():
    w, h = 186, 214
    c = (66, 122, 112, 255)
    A = wall(w, h, c, 20)
    parapet(A, w, c)
    window(A, 20, 30, 46, 40, False, curtain=(200, 160, 90, 255))
    window(A, 120, 30, 46, 40, True, curtain=(80, 120, 160, 255), seed=4)
    T.signboard(A, [8, 84, 178, 116], (236, 222, 180, 255),
                [("WARUNG BU SARI", 1, (158, 34, 30, 255), T.FX), ("SEMBAKO - PULSA - GAS 3KG", 20, (30, 72, 60, 255), T.F)])
    hole(A, [10, 132, 136, 213])                                       # bukaan toko
    rolling(A, 142, 128, 40, 85, (70, 96, 120, 255), open_h=0)
    T.poster(A, 146, 170, 4)
    A.rect([4, 126, 9, 213], mul(c, .8))
    A.rect([137, 126, 141, 213], mul(c, .8))
    pipe(A, 182, 8, 213)
    return A


WARNA_BARANG = [(188, 54, 46), (54, 106, 158), (228, 184, 50), (72, 134, 74), (226, 220, 206), (164, 84, 140)]


def rak_barang(A, x0, y0, x1, y1, seed, glow=100, jenis=("botol", "dus", "kaleng", "toples"), jarak=13,
               papan=(112, 74, 46, 255)):
    """Rak dinding. Tiap baris berisi satu jenis barang: botol, dus, kaleng, toples, atau gelas."""
    r = random.Random(seed)
    for i, sy in enumerate(range(y0 + jarak - 2, y1 + 1, jarak)):
        j = jenis[i % len(jenis)]
        x = x0 + 1
        while x < x1 - 5:
            c = r.choice(WARNA_BARANG) + (255,)
            if r.random() < .08:                                        # sela kosong, barang habis
                x += 4
                continue
            if j == "botol":
                bw, bh = 3, r.randint(9, 10)
                A.rect([x, sy - bh + 3, x + bw, sy], c, glow)
                A.rect([x + 1, sy - bh, x + bw - 1, sy - bh + 2], mul(c, .75), glow)
                A.rect([x + 1, sy - bh, x + bw - 1, sy - bh], (236, 230, 214, 255), glow)
                A.rect([x, sy - 5, x + bw, sy - 3], (236, 230, 214, 255), glow)
                A.line([(x + bw, sy - bh + 3), (x + bw, sy)], mul(c, .6), g=glow)
            elif j == "kaleng":
                bw = 4
                for k in range(r.randint(1, 2)):                        # kaleng ditumpuk
                    y = sy - k * 5
                    A.rect([x, y - 4, x + bw, y], c, glow)
                    A.line([(x, y - 4), (x + bw, y - 4)], (206, 208, 212, 255), g=glow)
                    A.line([(x, y - 2), (x + bw, y - 2)], mul(c, 1.35), g=glow)
                    A.line([(x + bw, y - 3), (x + bw, y)], mul(c, .6), g=glow)
            elif j == "toples":
                bw = 6
                bulat(A, [x, sy - 8, x + bw, sy], 2, (170, 200, 204, 255), glow)
                A.rect([x + 1, sy - 5, x + bw - 1, sy - 1], r.choice([(226, 170, 84), (196, 120, 70), (236, 214, 180)]) + (255,), glow)
                A.rect([x + 1, sy - 10, x + bw - 1, sy - 8], c, glow)
            elif j == "gelas":
                bw = 3
                for k in range(r.randint(1, 2)):                        # gelas ditumpuk terbalik
                    y = sy - k * 4
                    A.rect([x, y - 3, x + bw, y], (150, 180, 186, 255), glow // 2)
                    A.line([(x, y - 3), (x + bw, y - 3)], (206, 226, 228, 255), g=glow // 2)
            else:                                                       # dus
                bw, bh = r.randint(4, 7), r.randint(6, 10)
                A.rect([x, sy - bh, x + bw, sy], c, glow)
                A.line([(x + bw, sy - bh), (x + bw, sy)], mul(c, .6), g=glow)
                A.rect([x + 1, sy - bh + 3, x + bw - 1, sy - bh + 5], mul(c, 1.35), glow)
            x += bw + 2
        A.rect([x0, sy + 1, x1, sy + 2], papan, 40)
        A.line([(x0, sy + 3), (x1, sy + 3)], mul(papan, .6))


def jam_dinding(A, x, y, glow=80):
    A.ell([x, y, x + 10, y + 10], (70, 52, 44, 255))
    A.ell([x + 1, y + 1, x + 9, y + 9], (236, 232, 220, 255), glow)
    A.line([(x + 5, y + 5), (x + 5, y + 2)], (30, 26, 32, 255), g=glow)
    A.line([(x + 5, y + 5), (x + 7, y + 6)], (158, 34, 30, 255), g=glow)


def kalender(A, x, y, glow=60):
    A.rect([x, y, x + 11, y + 15], (236, 232, 220, 255), glow)
    A.rect([x, y, x + 11, y + 4], (188, 54, 46, 255), glow)
    for yy in range(y + 7, y + 15, 3):
        for xx in range(x + 2, x + 10, 3):
            A.rect([xx, yy, xx, yy], (60, 60, 70, 255), glow)
    A.rect([x + 5, y - 1, x + 6, y - 1], (30, 26, 32, 255))


def bingkai(A, x, y, w, h, isi=(120, 150, 170, 255), glow=40):
    A.rect([x, y, x + w, y + h], (70, 52, 44, 255))
    A.rect([x + 1, y + 1, x + w - 1, y + h - 1], isi, glow)
    A.rect([x + 1, y + h - 3, x + w - 1, y + h - 1], mul(isi, .6), glow)
    A.rect([x + w // 2 - 1, y + 3, x + w // 2 + 1, y + h - 3], (226, 190, 150, 255), glow)   # sosok di foto


def warung_back():
    """Dinding belakang warung (penuh sampai plafon): rak barang, pintu ke ruang belakang, jam, neon."""
    w, h = 127, 82
    A = Art(w, h)
    A.rect([0, 0, w, h], (220, 196, 150, 255), 40)
    A.rect([0, 0, w, 8], (190, 166, 124, 255), 30)
    A.line([(0, 9), (w, 9)], (160, 136, 100, 255), g=40)
    rak_barang(A, 34, 14, 57, 70, 7, 80, ("dus", "botol", "kaleng", "toples"))
    rak_barang(A, 93, 14, 124, 70, 9, 80, ("botol", "toples", "dus", "kaleng"))
    for x0, x1 in ((34, 57), (93, 124)):                                # lemari bawah rak
        A.rect([x0, 70, x1, h], (138, 86, 52, 255), 20)
        A.rect([x0, 70, x1, 71], (196, 140, 88, 255), 40)
        for x in range(x0 + 7, x1 - 2, 8):
            A.line([(x, 72), (x, h)], (96, 58, 38, 255))
    A.rect([34, 11, 57, 12], (255, 250, 220, 255), 255)                 # neon di atas rak
    A.rect([96, 11, 121, 12], (255, 250, 220, 255), 255)
    A.rect([59, 23, 91, h], (96, 60, 40, 255))                          # kusen pintu
    A.line([(59, 23), (91, 23)], (140, 92, 60, 255))
    hole(A, [62, 26, 88, h])
    jam_dinding(A, 70, 11)
    A.rect([4, 11, 30, 21], (200, 40, 40, 255), 80)                     # papan harga pulsa di atas kulkas
    A.text(17, 11, "PULSA", (246, 240, 226, 255), T.F, g=120)
    A.ao((0, 0, w, 14), .72, 1)
    return A


def ruang_belakang():
    """Ruang keluarga di balik pintu warung: TV menyala di atas bufet, foto keluarga."""
    w, h = 27, 56
    A = Art(w, h)
    A.rect([0, 0, w, h], (132, 150, 140, 255), 20)
    A.rect([0, 44, w, h], (112, 128, 120, 255), 10)
    bingkai(A, 4, 8, 9, 11)
    bingkai(A, 16, 10, 7, 9, (170, 140, 110, 255))
    A.rect([3, 26, 23, 40], (30, 30, 38, 255))                          # TV tabung
    A.rect([5, 28, 18, 38], (150, 190, 255, 255), 230)
    A.rect([7, 33, 12, 38], (96, 140, 220, 255), 200)
    A.rect([13, 30, 16, 32], (236, 240, 255, 255), 255)
    A.rect([20, 30, 21, 31], (188, 54, 46, 255), 200)
    A.line([(9, 26), (5, 20)], (30, 30, 38, 255))                       # antena dalam
    A.line([(13, 26), (18, 20)], (30, 30, 38, 255))
    A.rect([1, 40, 25, h], (120, 80, 50, 255))                          # bufet
    A.rect([1, 40, 25, 41], (172, 112, 66, 255))
    A.line([(13, 42), (13, h)], (86, 54, 38, 255))
    for x in (9, 16):
        A.rect([x, 47, x + 1, 48], (214, 170, 70, 255))
    return A


def tirai(w=13, h=50):
    """Tirai kain di pintu, tersibak ke satu sisi."""
    A = Art(w, h)
    c = (150, 62, 50, 255)
    A.poly([(0, 0), (w - 1, 0), (w - 3, h - 12), (w - 6, h - 1), (0, h - 1)], c, 30)
    for x in range(2, w - 2, 3):
        A.line([(x, 1), (x - 1 if x > 6 else x, h - 2)], mul(c, .78), g=30)
    for y in range(5, h - 4, 8):
        for x in range(1, w - 4, 4):
            A.rect([x, y, x, y], (226, 190, 110, 255), 30)
    A.rect([0, 0, w - 1, 1], (70, 52, 44, 255))
    return A


def dinding_warung(L, h, col, seed, kanan=False):
    """Dinding samping dalam warung. Kiri: rak sepanjang dinding. Kanan: rak rokok, sandal gantung, dus air."""
    A = wall(L, h, col, seed, moss=False)
    A.de.rectangle([0, 0, L, h], fill=30)
    if not kanan:                                                       # u=0 di depan
        rak_barang(A, 6, 16, L - 6, 70, seed + 3, 80, ("kaleng", "dus", "botol", "toples"))
        A.rect([6, 70, L - 6, h - 1], (138, 86, 52, 255), 20)
        for x in range(14, L - 8, 9):
            A.line([(x, 71), (x, h - 1)], (96, 58, 38, 255))
        return A
    r = random.Random(seed)                                             # u=0 di belakang
    A.line([(6, 20), (L - 34, 20)], (60, 44, 36, 255))                  # tali gantungan
    for x in range(8, L - 40, 9):                                       # sandal jepit sepasang
        c = r.choice(WARNA_BARANG[:4]) + (255,)
        A.line([(x + 2, 20), (x + 2, 23)], (60, 44, 36, 255))
        bulat(A, [x, 23, x + 2, 32], 1, c, 50)
        bulat(A, [x + 3, 24, x + 5, 33], 1, mul(c, .8), 50)
    for k, y in enumerate((h - 12, h - 24, h - 35)):                    # dus air mineral ditumpuk
        for x in range(8 + k * 4, L - 44 - k * 5, 17):
            A.rect([x, y, x + 15, y + 10], (70, 120, 176, 255), 40)
            A.rect([x, y, x + 15, y + 1], (120, 170, 214, 255), 40)
            A.rect([x + 3, y + 4, x + 12, y + 7], (226, 232, 236, 255), 50)
            A.line([(x + 15, y + 1), (x + 15, y + 10)], (44, 80, 124, 255))
    x0 = L - 30                                                         # rak rokok dekat meja
    A.rect([x0 - 1, 22, x0 + 23, 50], (96, 60, 40, 255))
    for j, y in enumerate(range(24, 48, 9)):
        for i, x in enumerate(range(x0 + 1, x0 + 21, 5)):
            c = [(226, 220, 206), (188, 54, 46), (54, 106, 158), (40, 44, 52)][(i + j) % 4] + (255,)
            A.rect([x, y, x + 3, y + 6], c, 80)
            A.rect([x, y, x + 3, y + 1], (236, 230, 214, 255), 80)
    A.rect([x0 + 4, 56, x0 + 5, 60], (236, 232, 220, 255))              # sakelar
    A.line([(x0 + 4, 56), (x0 + 4, 51)], (20, 18, 24, 255))
    return A


def kulkas_minum():
    """Lemari pendingin minuman berpintu kaca."""
    w, h = 27, 58
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (224, 226, 224, 255), 30)
    A.rect([0, 0, w - 1, 8], (196, 44, 44, 255), 110)
    A.rect([4, 2, w - 5, 3], (250, 246, 236, 255), 200)                 # logo: dua garis putih
    A.rect([8, 5, w - 9, 6], (250, 246, 236, 255), 200)
    A.rect([2, 10, w - 3, 51], (150, 156, 164, 255), 60)
    A.rect([3, 11, w - 4, 50], (190, 220, 230, 255), 110)
    cols = [(150, 84, 40), (228, 140, 40), (72, 134, 74), (60, 40, 40), (90, 160, 214), (188, 54, 46)]
    for j, sy in enumerate(range(20, 51, 10)):
        for i, x in enumerate(range(4, w - 6, 4)):
            c = cols[(i // 2 + j) % len(cols)] + (255,)
            A.rect([x, sy - 6, x + 2, sy], c, 90)
            A.rect([x + 1, sy - 8, x + 1, sy - 7], mul(c, .7), 90)
            A.rect([x, sy - 3, x + 2, sy - 2], (240, 240, 232, 255), 100)
        A.line([(3, sy + 1), (w - 4, sy + 1)], (150, 170, 180, 255), g=120)
    A.line([(5, 12), (11, 30)], (240, 250, 250, 255), g=140)            # kilap kaca
    A.rect([w - 5, 24, w - 4, 38], (96, 100, 110, 255))                 # gagang
    A.rect([0, 52, w - 1, h - 1], (60, 62, 70, 255))
    for x in range(2, w - 2, 3):
        A.line([(x, 54), (x, h - 2)], (30, 30, 38, 255))
    return A


def kulkas_sisi(w=20, h=58):
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (196, 198, 198, 255))
    A.rect([0, 0, w - 1, 8], (160, 38, 40, 255))
    A.rect([0, 52, w - 1, h - 1], (60, 62, 70, 255))
    A.side((0, 0, w, h), .8, 1.05)
    return A


def karung():
    """Karung beras ditumpuk."""
    A = Art(34, 36)
    for k, (x, y, c) in enumerate(((1, 24, (54, 106, 158)), (3, 13, (188, 54, 46)), (0, 2, (72, 134, 74)))):
        A.d.rounded_rectangle([x, y, x + 30, y + 11], 4, fill=(220, 210, 186, 255))
        A.rect([x + 9, y + 3, x + 21, y + 8], c + (255,))
        A.rect([x + 11, y + 5, x + 19, y + 6], (236, 230, 214, 255))
        A.line([(x + 3, y + 10), (x + 27, y + 10)], (176, 164, 140, 255))
        A.rect([x, y + 1, x + 1, y + 3], (176, 164, 140, 255))
    return A.outline()


def tabung_gas():
    """Tabung elpiji 3 kg ditumpuk."""
    A = Art(32, 36)
    for x, y in ((1, 19), (17, 19), (9, 2)):
        A.d.rounded_rectangle([x, y + 4, x + 13, y + 16], 5, fill=(84, 156, 82, 255))
        A.rect([x + 3, y, x + 10, y + 4], (60, 112, 62, 255))
        A.rect([x + 5, y + 1, x + 8, y + 2], (16, 13, 22, 255))
        A.line([(x + 2, y + 8), (x + 2, y + 13)], (150, 208, 140, 255))
        A.rect([x + 5, y + 8, x + 10, y + 11], (236, 230, 214, 255))
    return A.outline()


def timbangan():
    A = Art(18, 15)
    A.poly([(2, 3), (15, 3), (13, 5), (4, 5)], (176, 180, 188, 255))    # piring timbang
    A.rect([8, 5, 9, 6], (120, 124, 132, 255))
    A.rect([3, 7, 14, 14], (54, 106, 158, 255))
    A.ell([5, 7, 12, 14], (236, 232, 220, 255), 60)
    A.line([(8, 11), (10, 9)], (158, 34, 30, 255))
    A.rect([2, 14, 15, 14], (34, 66, 100, 255))
    return A


def telur():
    A = Art(24, 9)
    A.rect([0, 5, 23, 8], (150, 132, 110, 255))
    A.line([(0, 8), (23, 8)], (112, 96, 80, 255))
    for i, x in enumerate(range(1, 22, 4)):
        A.ell([x, 1, x + 3, 6], (236, 214, 180, 255) if i % 3 else (214, 170, 130, 255), 40)
    return A


def lampu_gantung(kabel=10):
    """Lampu bohlam bertudung seng, tergantung pada kabel."""
    A = Art(15, kabel + 10)
    A.line([(7, 0), (7, kabel)], (20, 18, 24, 255))
    A.poly([(5, kabel), (9, kabel), (14, kabel + 5), (0, kabel + 5)], (52, 86, 78, 255))
    A.line([(1, kabel + 5), (13, kabel + 5)], (30, 52, 48, 255))
    A.ell([4, kabel + 3, 10, kabel + 9], (255, 236, 180, 255), 255)
    return A


def kerupuk_gantung():
    """Bungkusan kerupuk dan camilan digantung berjajar."""
    A = Art(46, 20)
    A.line([(0, 1), (46, 1)], (50, 36, 30, 255))
    for i, x in enumerate(range(1, 42, 9)):
        c = [(236, 214, 170), (226, 150, 70), (236, 226, 200), (214, 110, 70), (228, 184, 50)][i % 5] + (255,)
        A.line([(x + 3, 1), (x + 3, 4)], (50, 36, 30, 255))
        bulat(A, [x, 4, x + 7, 17 + i % 2 * 2], 2, c, 40)
        A.rect([x + 1, 8, x + 6, 10], (188, 54, 46, 255) if i % 2 else (54, 106, 158, 255), 40)
        A.line([(x + 1, 5), (x + 1, 15)], (250, 246, 236, 255), g=50)
    return A


def etalase(w=126, h=26):
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (138, 86, 52, 255))
    A.rect([0, 0, w - 1, 3], (196, 140, 88, 255), 40)
    A.rect([6, 6, 70, 22], (132, 176, 176, 255), 70)
    r = random.Random(4)
    for x in range(9, 68, 7):
        for y in (12, 20):
            A.rect([x, y - 5, x + 4, y], r.choice([(188, 54, 46), (54, 106, 158), (228, 184, 50), (72, 134, 74)]) + (255,), 80)
    A.line([(8, 7), (28, 21)], (220, 240, 240, 255), g=90)
    for x in (78, 96, 112):
        A.line([(x, 4), (x, h - 1)], (96, 58, 38, 255))
    return A


def etalase_warung(w=126, h=26):
    """Etalase Warung Bu Sari: seperti etalase(), ditambah rangka, rak kaca, dan stiker."""
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (138, 86, 52, 255))
    A.rect([0, 0, w - 1, 3], (196, 140, 88, 255), 40)
    A.rect([5, 5, 71, 23], (150, 156, 164, 255))                        # rangka aluminium
    A.rect([6, 6, 70, 22], (132, 176, 176, 255), 70)
    r = random.Random(4)
    for x in range(9, 68, 7):
        for y in (12, 20):
            c = r.choice([(188, 54, 46), (54, 106, 158), (228, 184, 50), (72, 134, 74)]) + (255,)
            A.rect([x, y - 5, x + 4, y], c, 80)
            A.rect([x, y - 5, x + 4, y - 4], (240, 236, 224, 255), 80)  # pita atas bungkus rokok
    A.line([(6, 13), (70, 13)], (176, 206, 206, 255), g=80)             # rak kaca
    A.line([(8, 7), (28, 21)], (220, 240, 240, 255), g=90)
    for x in (78, 96, 112):
        A.line([(x, 4), (x, h - 1)], (96, 58, 38, 255))
    A.rect([81, 8, 93, 14], (228, 184, 50, 255), 40)                    # stiker operator dan harga
    A.rect([83, 10, 91, 11], (158, 34, 30, 255), 40)
    A.rect([99, 9, 109, 17], (226, 220, 206, 255), 30)
    for y in (11, 13, 15):
        A.line([(100, y), (107, y)], (90, 90, 100, 255))
    A.rect([0, h - 2, w - 1, h - 1], (86, 54, 38, 255))
    return A


def toples():
    A = Art(30, 18)
    for x in (2, 16):
        A.d.rounded_rectangle([x, 3, x + 11, 17], 3, fill=(170, 200, 204, 255))
        A.ell([x + 2, 7, x + 9, 14], (226, 170, 84, 255), 60)
        A.rect([x + 2, 0, x + 9, 3], (188, 54, 46, 255))
    return A


def saset():
    A = Art(60, 22)
    cols = [(188, 54, 46), (54, 106, 158), (228, 184, 50), (72, 134, 74), (164, 84, 140)]
    A.line([(0, 1), (60, 1)], (50, 36, 30, 255))
    for i, x in enumerate(range(2, 58, 5)):
        for k in range(2 + i % 3):
            A.rect([x, 3 + k * 6, x + 3, 7 + k * 6], cols[(i + k) % 5] + (255,), 120)
    return A


def awning_tex(w, h, a, b, scallop=True):
    A = Art(w, h)
    for i, x in enumerate(range(0, w, 10)):
        c = a if i % 2 else b
        A.rect([x, 0, x + 9, h - 1], c)
        A.line([(x + 8, 0), (x + 8, h - 1)], mul(c, .8))
    A.ao((0, 0, w, h), 1.15, .7)
    if scallop:
        for i, x in enumerate(range(0, w, 10)):
            A.d.pieslice([x, h - 6, x + 9, h + 3], 0, 180, fill=(0, 0, 0, 0))
    return A


def awning_valance(w, a, b):
    A = Art(w, 8)
    for i, x in enumerate(range(0, w, 10)):
        c = a if i % 2 else b
        A.rect([x, 0, x + 9, 4], mul(c, .85))
        A.d.pieslice([x, 1, x + 9, 8], 0, 180, fill=mul(c, .78))
    return A


def blade_sign(lines, bg, fg, w=None, lit=True, post=False):
    w = w or 14 + max(int(ImageDraw.Draw(Image.new("1", (1, 1))).textlength(s, font=T.F)) for s, *_ in lines)
    h = 8 + 11 * len(lines)
    A = Art(w, h + (6 if post else 0))
    A.rect([0, 0, w - 1, h - 1], (30, 28, 34, 255))
    A.rect([2, 2, w - 3, h - 3], bg, 110 if lit else 0)
    for i, (s, *rest) in enumerate(lines):
        A.text(w // 2, 3 + 11 * i, s, rest[0] if rest else fg, T.F, g=200 if lit else 0)
    A.grain((0, 0, w, h), .06, w, 2)
    return A


def gang_side(L, h, col, seed, lit=True, door_col=(110, 70, 50, 255), extra=None):
    """Fasad rumah yang menghadap gang (dilihat menyamping)."""
    A = wall(L, h, col, seed)
    r = random.Random(seed)
    x = 10
    while x < L - 40:
        k = r.random()
        if k < .4:
            door(A, x, h - 70, 30, 70, door_col)
            A.ell([x + 34, h - 80, x + 39, h - 75], (255, 230, 160, 255), 255)
            x += 48
        elif k < .8:
            window(A, x, h - 62, 32, 30, lit and r.random() < .65, curtain=r.choice([(150, 60, 70, 255), (80, 120, 150, 255), (200, 180, 120, 255)]), seed=x)
            x += 44
        else:
            ac(A, x, h - 92)
            pipe(A, x + 26, 6, h)
            x += 36
    if h > 120:
        for wx in range(16, L - 40, 52):
            window(A, wx, 20, 30, 28, r.random() < .4, curtain=(140, 120, 90, 255), seed=wx + seed)
        A.rect([0, h - 104, L - 1, h - 100], mul(col, .7))
    if extra:
        extra(A)
    return A


def gang_end():
    w, h = 64, 130
    A = wall(w, h, (120, 112, 140, 255), 77)
    window(A, 8, 40, 22, 22, True, curtain=(150, 70, 70, 255))
    door(A, 36, 70, 22, 60, (80, 60, 50, 255))
    A.ell([30, 62, 34, 66], (255, 230, 160, 255), 255)
    return A


def portal_gang():
    w, h = 62, 26
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (206, 188, 130, 255))
    A.rect([2, 2, w - 3, h - 3], (26, 82, 66, 255))
    A.text(w // 2, 3, "GG. MELATI", (244, 238, 212, 255), T.F)
    A.text(w // 2, 13, "RT 04/02", (230, 224, 204, 255), T.F)
    A.grain((0, 0, w, h), .08, 4, 2)
    return A


def pillar(h, seed, red=True):
    A = Art(7, h)
    for y in range(0, h, 12):
        A.rect([0, y, 6, y + 11], (160, 38, 40, 255) if (y // 12) % 2 == 0 and red else (214, 208, 196, 255))
    A.grain((0, 0, 7, h), .1, seed)
    return A


def pagar(w, h, col=(40, 46, 60, 255)):
    A = Art(w, h)
    A.rect([0, h - 14, w - 1, h - 1], (150, 140, 128, 255))
    T.plaster(A, [0, h - 14, w - 1, h - 1], (150, 140, 128, 255), 5)
    for x in range(2, w, 6):
        A.line([(x, 4), (x, h - 14)], col)
        A.poly([(x - 1, 4), (x, 0), (x + 1, 4)], col)
    A.line([(0, 10), (w, 10)], col, 2)
    A.line([(0, h - 22), (w, h - 22)], col, 2)
    for x in range(0, w, 24):
        A.rect([x, 0, x + 4, h - 1], (150, 140, 128, 255))
    return A


def rumah_satu():
    w, h = 150, 96
    c = (198, 178, 136, 255)
    A = wall(w, h, c, 31)
    door(A, 16, 30, 34, 66, (62, 98, 92, 255))
    window(A, 64, 34, 34, 30, True, curtain=(170, 70, 70, 255))
    window(A, 108, 34, 34, 30, False, curtain=(90, 120, 90, 255))
    A.ell([54, 26, 59, 31], (255, 232, 170, 255), 255)
    A.rect([0, 0, w - 1, 10], mul(c, .55))
    for x in range(4, w, 26):                                            # ventilasi roster
        for k in range(3):
            A.rect([x + k * 6, 14, x + k * 6 + 4, 18], mul(c, .5))
    return A


def roof_tex(w, h, c, seed):
    A = Art(w, h)
    r = random.Random(seed)
    A.rect([0, 0, w, h], mul(c, .55))
    for j, y in enumerate(range(0, h, 5)):
        for x in range((j % 2) * 3, w, 7):
            k = r.uniform(.8, 1.15) * (.78 + .3 * y / h)
            A.rect([x, y, x + 5, y + 3], mul(c, k))
            A.ell([x, y + 2, x + 5, y + 6], mul(c, k * .86))
            A.line([(x, y), (x + 5, y)], mul(c, k * 1.3))
    for _ in range(w * h // 300):                                         # lumut, genteng pecah
        x, y = r.randrange(w), r.randrange(h)
        A.rect([x, y, x + r.randint(2, 6), y + 2], r.choice([(60, 74, 50), (50, 40, 38)]) + (255,))
    return A


def seng_tex(w, h, c, seed):
    A = Art(w, h)
    T.seng(A, 0, w, 0, h - 3, c, seed)
    return A


def bengkel_front():
    w, h = 140, 170
    c = (146, 128, 92, 255)
    A = wall(w, h, c, 30)
    parapet(A, w, c)
    window(A, 16, 24, 40, 34, False)
    window(A, 84, 24, 40, 34, True, curtain=(110, 140, 110, 255))
    T.signboard(A, [6, 72, 134, 98], (232, 188, 46, 255),
                [("TAMBAL BAN", 0, (34, 28, 30, 255), T.FX), ("PRES - ISI ANGIN - OLI", 17, (150, 30, 30, 255), T.F)], False)
    hole(A, [8, 108, 132, 169])
    A.rect([4, 104, 8, 169], mul(c, .8))
    A.rect([132, 104, 136, 169], mul(c, .8))
    return A


def bengkel_back():
    w, h = 124, 61
    A = Art(w, h)
    A.rect([0, 0, w, h], (90, 80, 72, 255))
    A.grain((0, 0, w, h), .14, 3)
    for x in (8, 30, 52):
        A.ell([x, 6, x + 20, 26], (26, 24, 30, 255))
        A.ell([x + 6, 12, x + 14, 20], (90, 80, 72, 255))
    for x in range(80, 116, 4):
        A.line([(x, 8), (x, 22)], (170, 174, 186, 255))
    A.rect([78, 6, 118, 26], (60, 56, 60, 255))
    for x in range(80, 116, 4):
        A.line([(x, 8), (x, 22)], (170, 174, 186, 255))
    A.rect([6, 30, 120, 34], (120, 90, 60, 255))
    T.poster(A, 94, 34, 8)
    return A


def ban_stack():
    A = Art(30, 30)
    for y in range(26, 0, -6):
        A.ell([1, y - 5, 29, y + 3], (24, 22, 28, 255))
        A.ell([8, y - 3, 22, y + 1], (52, 48, 52, 255))
        A.line([(4, y - 4), (26, y - 4)], (60, 58, 66, 255))
    return A.outline()


def kompresor():
    A = Art(26, 22)
    A.rect([2, 10, 24, 20], (170, 52, 44, 255))
    A.ell([4, 0, 22, 14], (190, 66, 54, 255))
    A.ell([6, 18, 11, 22], (24, 22, 28, 255))
    A.ell([17, 18, 22, 22], (24, 22, 28, 255))
    A.line([(22, 8), (26, 4)], (30, 30, 34, 255), 2)
    return A.outline()


def warkop_upper():
    w, h = 214, 86
    c = (168, 102, 68, 255)
    A = wall(w, h, c, 40)
    parapet(A, w, c)
    for x in (12, 80, 148):
        window(A, x, 18, 50, 34, x == 80, curtain=(220, 200, 150, 255), seed=x)
    for i, x in enumerate(range(4, w, 11)):
        A.poly([(x, 64), (x + 8, 64), (x + 4, 70)], (196, 44, 44, 255) if i % 2 else (232, 228, 220, 255))
    A.line([(0, 63), (w, 63)], (30, 26, 32, 255))
    return A


def warkop_fascia():
    w, h = 214, 26
    A = Art(w, h)
    A.rect([0, 0, w, h], (34, 66, 58, 255), 40)
    A.rect([0, 0, w, 2], (60, 100, 90, 255))
    A.text(w // 2, 2, "WARKOP KENANGAN", (246, 220, 150, 255), T.FB, g=200)
    A.text(w // 2, 15, "KOPI - INDOMIE - ROTI BAKAR - GORENGAN", (236, 232, 220, 255), T.F, g=150)
    A.grain((0, 0, w, h), .06, 9, 2)
    return A


def kedai_back():
    """Dinding belakang kios mie ayam: bata, papan menu, rak, lambrisering."""
    w, h = 214, 64
    A = Art(w, h)
    A.rect([0, 0, w, h], (232, 160, 84, 255), 90)
    T.bricks(A, [0, 0, w - 1, 40], (156, 90, 62, 255), 14)
    A.de.rectangle([0, 0, w, 40], fill=60)
    A.rect([16, 6, 60, 32], (40, 52, 46, 255), 20)
    for y in range(10, 30, 5):
        A.line([(20, y), (40, y)], (214, 220, 206, 255), g=60)
        A.line([(46, y), (56, y)], (240, 200, 110, 255), g=60)
    T.shelves(A, 120, 2, 206, 34, 19, 100)
    A.rect([0, 40, w, 64], (112, 72, 48, 255), 10)
    A.rect([0, 40, w, 43], (172, 112, 66, 255), 40)
    for x in range(4, w, 12):
        A.line([(x, 44), (x, 64)], (86, 54, 38, 255))
    A.rect([80, 30, 98, 40], (160, 164, 174, 255), 40)
    for x in (110, 118, 130):
        A.rect([x, 35, x + 5, 40], (236, 232, 220, 255), 90)
    return A


def lambrisering(A, y, w, h):
    A.rect([0, y, w, h], (112, 72, 48, 255), 10)
    A.rect([0, y, w, y + 3], (172, 112, 66, 255), 40)
    for x in range(4, w, 12):
        A.line([(x, y + 4), (x, h)], (86, 54, 38, 255))


def warkop_dinding():
    """Dinding belakang warkop setinggi ruangan: pintu dapur, papan menu, TV, rak gelas dan toples."""
    w, h = 214, 112
    A = Art(w, h)
    T.bricks(A, [0, 0, w - 1, 72], (156, 90, 62, 255), 14)
    A.de.rectangle([0, 0, w, 72], fill=50)
    lambrisering(A, 72, w, h)
    A.rect([9, 31, 47, h], (70, 44, 32, 255))                           # kusen pintu dapur
    A.line([(9, 31), (47, 31)], (120, 80, 50, 255))
    hole(A, [13, 35, 43, h])
    A.rect([14, 20, 42, 28], (70, 44, 32, 255))                         # lubang angin di atas pintu
    for x in range(16, 41, 4):
        A.rect([x, 22, x + 1, 26], (200, 226, 214, 255), 150)
    A.rect([58, 17, 102, 18], (255, 250, 220, 255), 255)                # neon di atas papan menu
    A.rect([56, 16, 57, 19], (160, 164, 174, 255))
    A.rect([103, 16, 104, 19], (160, 164, 174, 255))
    A.rect([54, 23, 106, 63], (120, 80, 50, 255))                       # papan menu kapur
    A.rect([56, 25, 104, 61], (40, 52, 46, 255), 20)
    A.text(80, 24, "MENU", (236, 232, 214, 255), T.FB, g=70)
    A.line([(62, 39), (98, 39)], (236, 232, 214, 255), g=50)
    for y in range(44, 60, 5):
        A.line([(60, y), (84 - (y % 3) * 3, y)], (214, 220, 206, 255), g=60)
        A.line([(91, y), (100, y)], (240, 200, 110, 255), g=60)
    A.rect([57, 62, 62, 62], (236, 232, 220, 255))                      # kapur di bingkai
    jam_dinding(A, 111, 20)
    bingkai(A, 110, 36, 11, 13, (150, 150, 140, 255))
    kalender(A, 110, 54)
    A.rect([150, 14, 184, 31], (30, 30, 38, 255))                       # TV: siaran bola
    A.rect([152, 16, 182, 29], (64, 150, 84, 255), 220)
    A.rect([152, 16, 182, 19], (90, 110, 150, 255), 200)
    A.line([(167, 20), (167, 29)], (220, 240, 220, 255), g=230)
    for x, y in ((158, 23), (163, 26), (172, 22), (177, 25)):
        A.rect([x, y, x, y + 1], (240, 240, 232, 255) if x < 167 else (200, 50, 46, 255), 255)
    A.rect([165, 31, 169, 33], (30, 30, 38, 255))
    rak_barang(A, 126, 31, 208, 70, 19, 100, ("gelas", "toples", "kaleng"))
    A.ao((0, 0, w, 22), .6, 1)
    return A


def dapur_back():
    """Dapur warkop: dinding keramik, rak piring, wajan gantung, kompor dengan dandang."""
    w, h = 31, 77
    A = Art(w, h)
    A.rect([0, 0, w, h], (204, 220, 212, 255), 35)
    for x in range(0, w, 6):
        A.line([(x, 0), (x, h)], (176, 196, 188, 255), g=35)
    for y in range(4, h, 6):
        A.line([(0, y), (w, y)], (176, 196, 188, 255), g=35)
    A.rect([2, 22, 28, 23], (112, 74, 46, 255))                         # rak piring
    for x in range(4, 16, 3):
        A.rect([x, 14, x + 1, 21], (240, 240, 232, 255), 80)
    A.rect([18, 16, 26, 21], (176, 180, 188, 255), 60)
    A.rect([17, 15, 27, 16], (206, 208, 212, 255), 60)
    A.line([(2, 28), (28, 28)], (60, 60, 70, 255))                      # gantungan
    A.ell([3, 30, 12, 39], (40, 40, 48, 255))                           # wajan
    A.line([(7, 28), (7, 30)], (40, 40, 48, 255))
    A.line([(16, 28), (16, 40)], (160, 164, 174, 255))                  # sutil
    A.rect([15, 38, 17, 42], (160, 164, 174, 255))
    A.line([(22, 28), (22, 38)], (150, 104, 66, 255))                   # centong
    A.ell([20, 37, 24, 41], (150, 104, 66, 255))
    A.rect([5, 45, 21, 57], (176, 180, 188, 255), 40)                   # dandang
    A.rect([4, 44, 22, 46], (206, 208, 212, 255), 40)
    A.rect([2, 48, 4, 50], (120, 124, 132, 255))
    A.rect([22, 48, 24, 50], (120, 124, 132, 255))
    A.line([(7, 48), (7, 55)], (226, 230, 232, 255), g=60)
    A.rect([6, 58, 20, 59], (90, 150, 255, 255), 230)                   # api kompor
    A.rect([3, 60, 23, 63], (40, 40, 48, 255))
    A.rect([0, 64, w, h], (150, 150, 156, 255), 20)                     # meja keramik
    A.rect([0, 64, w, 65], (206, 208, 212, 255), 30)
    A.d.rounded_rectangle([24, 50, 30, 63], 2, fill=(84, 156, 82, 255))  # tabung gas
    A.rect([26, 47, 28, 50], (60, 112, 62, 255))
    return A


def dinding_warkop(L, h, col, seed, kanan=False):
    """Dinding samping dalam warkop. Kiri: jendela berjeruji, poster. Kanan: meteran, kalender, plang wifi."""
    A = wall(L, h, col, seed, moss=False)
    lambrisering(A, 74, L, h)
    if not kanan:                                                       # u=0 di depan
        window(A, 30, 28, 34, 28, False, curtain=(170, 60, 50, 255), seed=seed)
        T.poster(A, 84, 30, 5)
        T.poster(A, 112, 40, 8)
        A.rect([78, 62, 124, 63], (112, 74, 46, 255))                   # rak kecil: helm titipan
        A.d.pieslice([82, 51, 96, 71], 180, 360, fill=(40, 44, 52, 255))
        A.rect([84, 58, 94, 61], (120, 150, 170, 255))
        A.d.pieslice([102, 51, 116, 71], 180, 360, fill=(188, 54, 46, 255))
        A.rect([104, 58, 114, 61], (120, 150, 170, 255))
    else:                                                               # u=0 di belakang
        meter(A, L - 26, 34)
        kalender(A, L - 52, 34)
        A.rect([18, 30, 62, 42], (34, 66, 58, 255))
        A.rect([19, 31, 61, 41], (236, 226, 196, 255))
        A.text(40, 31, "ADA WIFI", (34, 66, 58, 255), T.F)
        T.poster(A, 30, 48, 12)
        for x in (72, 80):                                              # gantungan jaket
            A.rect([x, 44, x + 1, 46], (60, 44, 36, 255))
        A.poly([(70, 46), (84, 46), (86, 68), (68, 68)], (60, 84, 112, 255))
        A.line([(77, 47), (77, 67)], (40, 58, 80, 255))
    return A


def meja_saji(w=89, h=26):
    """Meja saji warkop dari kayu, dengan serbet tergantung."""
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (138, 86, 52, 255), 10)
    A.rect([0, 0, w - 1, 3], (196, 140, 88, 255), 40)
    for x in range(9, w, 10):
        A.line([(x, 4), (x, h - 1)], (96, 58, 38, 255))
    A.rect([0, h - 3, w - 1, h - 1], (86, 54, 38, 255))
    for y in range(4, 14, 2):                                           # serbet kotak-kotak
        for x in range(62, 72, 2):
            A.rect([x, y, x + 1, y + 1], (226, 220, 206, 255) if (x + y) % 4 else (188, 54, 46, 255))
    A.rect([14, 8, 34, 17], (228, 184, 50, 255), 30)                    # stiker mie instan
    A.rect([16, 11, 32, 14], (188, 54, 46, 255), 30)
    A.ao((0, 4, w, 9), .7, 1)
    return A


def meja_saji_sisi(w=17, h=26):
    A = Art(w, h)
    A.rect([0, 0, w - 1, h - 1], (120, 74, 46, 255))
    A.rect([0, 0, w - 1, 3], (172, 120, 76, 255))
    A.rect([0, h - 3, w - 1, h - 1], (76, 48, 34, 255))
    return A


def saji_depan(w=89, h=24):
    """Di atas meja saji, baris depan: etalase gorengan, kompor dan ceret, gelas."""
    A = Art(w, h)
    A.rect([3, 6, 37, 23], (160, 164, 174, 255))                        # etalase kaca gorengan
    A.rect([4, 7, 36, 22], (250, 214, 150, 255), 150)
    A.line([(4, 15), (36, 15)], (206, 208, 212, 255), g=120)
    r = random.Random(6)
    for y in (14, 22):
        for x in range(6, 34, 5):
            c = r.choice([(206, 144, 60), (176, 112, 50), (224, 170, 80), (150, 96, 50)]) + (255,)
            A.ell([x, y - 4, x + 4, y], c, 110)
    A.line([(6, 8), (14, 20)], (255, 244, 220, 255), g=190)
    A.rect([44, 20, 62, 23], (40, 40, 48, 255))                         # kompor
    A.rect([48, 18, 58, 19], (90, 150, 255, 255), 230)
    A.d.rounded_rectangle([46, 7, 60, 17], 4, fill=(176, 180, 188, 255))   # ceret
    A.rect([51, 4, 55, 6], (120, 124, 132, 255))
    A.line([(60, 11), (64, 7)], (176, 180, 188, 255), 2)
    A.line([(48, 9), (48, 14)], (226, 230, 232, 255))
    A.d.arc([47, 0, 59, 10], 180, 360, fill=(40, 40, 48, 255))
    for i, x in enumerate(range(68, 86, 5)):                            # gelas kopi dan teh
        A.rect([x, 16, x + 3, 23], (190, 214, 216, 255), 40)
        if i != 2:
            A.rect([x, 18, x + 3, 23], (70, 44, 32, 255) if i % 2 == 0 else (176, 96, 40, 255), 40)
        A.line([(x, 16), (x, 23)], (236, 244, 244, 255), g=60)
    return A


def saji_belakang(w=89, h=26):
    """Di atas meja saji, baris belakang: toples kerupuk, termos, dus mie."""
    A = Art(w, h)
    for x in (2, 18):                                                   # toples kerupuk besar
        A.d.rounded_rectangle([x, 6, x + 13, 25], 3, fill=(170, 200, 204, 255))
        A.rect([x + 2, 10, x + 11, 23], (236, 214, 170, 255), 60)
        A.rect([x + 2, 2, x + 11, 6], (188, 54, 46, 255) if x == 2 else (54, 106, 158, 255))
        A.line([(x + 1, 8), (x + 1, 22)], (226, 240, 240, 255), g=60)
    for x, c in ((38, (188, 54, 46)), (46, (54, 106, 158))):            # termos
        A.rect([x, 6, x + 5, 25], c + (255,))
        A.rect([x, 3, x + 5, 6], (206, 208, 212, 255))
        A.rect([x + 1, 0, x + 4, 3], (40, 40, 48, 255))
        A.line([(x + 1, 8), (x + 1, 23)], mul(c, 1.4))
    for k, (x, y) in enumerate(((58, 14), (72, 14), (64, 3))):          # dus mie instan
        A.rect([x, y, x + 13, y + 11], (228, 184, 50, 255) if k % 2 == 0 else (214, 150, 60, 255), 30)
        A.rect([x + 2, y + 4, x + 11, y + 7], (188, 54, 46, 255), 30)
        A.line([(x + 13, y + 1), (x + 13, y + 11)], (150, 110, 40, 255))
    return A


def bangku_bar(n=3):
    """Bangku bulat tinggi di depan meja saji."""
    A = Art(n * 24, 24)
    for i in range(n):
        x = 2 + i * 24
        c = [(178, 52, 46, 255), (50, 110, 170, 255), (72, 134, 74, 255)][i % 3]
        A.d.rounded_rectangle([x, 0, x + 15, 4], 2, fill=c)
        A.line([(x + 2, 1), (x + 12, 1)], mul(c, 1.3))
        A.line([(x + 3, 5), (x + 1, 23)], (150, 154, 164, 255), 2)
        A.line([(x + 12, 5), (x + 14, 23)], (150, 154, 164, 255), 2)
        A.line([(x + 3, 15), (x + 12, 15)], (110, 114, 124, 255))
    return A.outline()


def krat_botol():
    """Krat minuman botol ditumpuk."""
    A = Art(28, 36)
    for k, y in enumerate((24, 13, 2)):
        c = (178, 52, 46, 255) if k != 1 else (50, 110, 170, 255)
        A.rect([1, y, 26, y + 10], c)
        A.rect([1, y, 26, y + 1], mul(c, 1.3))
        for x in range(4, 24, 6):
            A.rect([x, y + 4, x + 3, y + 7], mul(c, .55))
        A.line([(26, y + 1), (26, y + 10)], mul(c, .7))
    for x in range(4, 24, 4):                                           # leher botol di krat teratas
        A.rect([x, 0, x + 1, 2], (120, 70, 40, 255))
    return A.outline()


def dispenser():
    A = Art(16, 46)
    A.d.rounded_rectangle([2, 1, 13, 17], 4, fill=(74, 144, 198, 255))  # galon terbalik
    for y in (6, 11):
        A.line([(3, y), (12, y)], (130, 196, 232, 255))
    A.rect([5, 17, 10, 19], (62, 120, 170, 255))
    A.rect([1, 20, 14, 45], (226, 226, 220, 255))
    A.rect([1, 20, 14, 22], (246, 246, 240, 255))
    A.rect([3, 25, 12, 31], (60, 62, 70, 255))
    A.rect([4, 27, 5, 29], (188, 54, 46, 255), 120)
    A.rect([9, 27, 10, 29], (54, 106, 158, 255), 120)
    A.line([(14, 23), (14, 45)], (176, 176, 170, 255))
    return A.outline()


def pisang_gantung():
    A = Art(16, 20)
    A.line([(8, 0), (8, 5)], (50, 36, 30, 255))
    A.rect([7, 5, 9, 7], (96, 110, 50, 255))
    for i, x in enumerate(range(1, 14, 3)):
        y0, y1 = 7 + abs(2 - i) * 2, 18 - abs(2 - i) * 2
        A.rect([x, y0, x + 2, y1], (232, 196, 60, 255) if i % 2 else (206, 168, 46, 255), 40)
        A.rect([x, y1, x + 2, y1], (110, 84, 40, 255))
    return A


def apotek_front():
    w, h = 190, 214
    c = (206, 206, 198, 255)
    A = wall(w, h, c, 60)
    parapet(A, w, c)
    for x in (16, 106):
        window(A, x, 30, 64, 40, x == 16, frame=(90, 100, 110), curtain=(120, 160, 170, 255), bars=False, seed=x)
    T.signboard(A, [10, 86, 180, 112], (40, 140, 90, 255),
                [("APOTEK SEHAT", 1, (246, 246, 236, 255), T.FX), ("BUKA 24 JAM", 18, (230, 250, 230, 255), T.F)])
    hole(A, [12, 134, 112, 213])
    rolling(A, 118, 128, 64, 85, (150, 150, 156, 255), open_h=26)
    T.poster(A, 150, 150, 12)
    return A


def apotek_back():
    w, h = 72, 57
    A = Art(w, h)
    A.rect([0, 0, w, h], (220, 236, 230, 255), 100)
    T.shelves(A, 2, 2, w - 3, h - 4, 31, 110)
    return A


def kios_front(w, h, c, seed, title, sub, bg, fg, open_=True):
    A = wall(w, h, c, seed)
    parapet(A, w, c)
    for x in range(14, w - 40, 60):
        window(A, x, 26, 40, 34, (x + seed) % 3 == 0, curtain=(150, 120, 90, 255), seed=x + seed)
    T.signboard(A, [8, 76, w - 8, 100], bg, [(title, 1, fg, T.FB), (sub, 15, fg, T.F)], open_)
    if open_:
        hole(A, [10, 118, w - 10, h - 1])
    else:
        rolling(A, 10, 116, w - 20, h - 116, mul(c, .7), 0)
    return A


def pos_ronda_tex():
    w, h = 90, 64
    A = Art(w, h)
    A.rect([0, 0, w, h], (0, 0, 0, 0))
    A.rect([0, 22, w - 1, 52], (70, 88, 66, 255))
    for x in range(2, w, 6):
        A.line([(x, 22), (x, 52)], (52, 68, 50, 255), 2)
    A.grain((0, 22, w, 53), .12, 5)
    A.rect([22, 26, 68, 36], (222, 214, 190, 255))
    A.text(45, 26, "POS RONDA", (38, 60, 40, 255))
    A.rect([72, 26, 86, 42], (214, 206, 180, 255))
    for y in range(29, 40, 3):
        A.line([(74, y), (84, y)], (90, 80, 90, 255))
    hole(A, [0, 0, w, 21])
    for x in (0, w - 5):
        A.rect([x, 0, x + 4, h - 1], (124, 84, 54, 255))
    A.rect([0, 52, w - 1, 57], (148, 102, 66, 255))
    hole(A, [5, 58, w - 6, h - 1])
    return A


def kentongan():
    A = Art(8, 26)
    A.line([(4, 0), (4, 6)], (20, 16, 20, 255))
    A.d.rounded_rectangle([1, 6, 7, 25], 3, fill=(168, 118, 68, 255))
    A.line([(4, 10), (4, 21)], (52, 34, 22, 255), 2)
    return A


def street_far(L, h, col, seed, title=None, sign_col=None, lit_p=.5):
    """Deretan ruko di jalan samping: fasad sepanjang L texel."""
    A = wall(L, h, col, seed)
    r = random.Random(seed)
    for x in range(10, L - 30, 46):
        window(A, x, 16, 30, 26, r.random() < lit_p, curtain=r.choice([(160, 80, 70, 255), (90, 130, 150, 255), (200, 180, 120, 255)]), seed=x + seed)
    y0 = h - 64
    A.rect([0, y0 - 6, L, y0 - 2], mul(col, .65))
    for x in range(6, L - 50, 70):
        k = r.random()
        if k < .4:
            rolling(A, x, y0 + 8, 56, h - y0 - 8, mul(col, .7), 0)
        elif k < .75:
            A.rect([x, y0 + 8, x + 56, h - 1], (240, 190, 110, 255), 140)
            T.shelves(A, x + 2, y0 + 10, x + 54, h - 12, seed + x, 120)
        else:
            door(A, x + 12, y0 + 14, 30, h - y0 - 14, (90, 70, 56, 255))
    if title:
        T.signboard(A, [10, y0 - 22, min(L - 10, 10 + len(title) * 8 + 20), y0 - 8], sign_col, [(title, 1, (250, 244, 220, 255), T.F)], True)
    return A


def masjid_tex():
    A = Art(220, 200)
    c = (64, 66, 104, 255)
    A.rect([30, 110, 190, 199], c)
    A.d.pieslice([56, 40, 164, 160], 180, 360, fill=c)
    A.line([(110, 40), (110, 20)], c, 2)
    A.d.arc([104, 6, 118, 20], 40, 300, fill=(230, 204, 120, 255), width=2)
    A.de.arc([104, 6, 118, 20], 40, 300, fill=200, width=2)
    A.rect([196, 30, 208, 199], c)
    A.d.pieslice([194, 18, 210, 40], 180, 360, fill=c)
    for x in range(44, 186, 18):
        A.d.pieslice([x, 130, x + 10, 150], 180, 360, fill=(214, 176, 100, 255))
        A.rect([x, 140, x + 10, 160], (214, 176, 100, 255), 160)
        A.de.pieslice([x, 130, x + 10, 150], 180, 360, fill=160)
    A.rect([199, 44, 205, 50], (240, 220, 150, 255), 200)
    return A


def skyline_tex(seed, col, n=1400, h=260, win=.25):
    A = Art(n, h)
    r = random.Random(seed)
    x = -10
    while x < n:
        w, top = r.randint(40, 90), r.randint(40, 130)
        A.rect([x, top, x + w, h], col)
        if r.random() < .5:
            A.poly([(x - 4, top), (x + w // 2, top - 22), (x + w + 4, top)], mul(col, 1.1))
        for wx in range(x + 6, x + w - 8, 12):
            for wy in range(top + 10, h - 10, 18):
                if r.random() < win * .3:
                    A.rect([wx, wy, wx + 4, wy + 6], (206, 154, 92, 255), 150)
        if r.random() < .25:
            A.rect([x + 8, top - 14, x + 22, top], mul(col, 1.15))
        if r.random() < .15:
            A.line([(x + 30, top), (x + 30, top - 40)], mul(col, 1.3))
            A.rect([x + 29, top - 41, x + 31, top - 39], (255, 60, 50, 255), 255)
        if r.random() < .5:
            for _ in range(40):
                px, py = x + w + r.randint(-22, 22), top + 20 + r.randint(-20, 14)
                A.ell([px - 8, py - 6, px + 8, py + 6], mul(col, r.uniform(.7, .9)))
        x += w - 4
    return A


# ---------------------------------------------------------------- props kecil
def motor_rear(c=(40, 40, 52, 255)):
    A = Art(22, 34)
    A.ell([7, 22, 15, 34], (20, 18, 24, 255))
    A.poly([(4, 10), (18, 10), (17, 26), (5, 26)], c)
    A.rect([5, 12, 17, 14], mul(c, 1.4))
    A.rect([8, 20, 14, 23], (200, 40, 40, 255), 120)
    A.line([(2, 4), (20, 4)], (30, 30, 36, 255), 2)
    A.rect([7, 6, 15, 10], (30, 28, 34, 255))
    return A.outline()


def motor_front_rider():
    A = Art(30, 56)
    A.ell([10, 42, 20, 56], (20, 18, 24, 255))
    A.poly([(6, 30), (24, 30), (22, 46), (8, 46)], (150, 40, 44, 255))
    A.rect([11, 32, 19, 38], (255, 244, 210, 255), 255)
    A.line([(0, 28), (30, 28)], (30, 30, 36, 255), 2)
    A.poly([(8, 8), (22, 8), (25, 30), (5, 30)], (60, 70, 110, 255))
    A.ell([9, 0, 21, 12], (30, 30, 40, 255))
    A.rect([11, 4, 19, 8], (120, 140, 170, 255))
    return A.outline()


def lamp_head():
    A = Art(18, 8)
    A.poly([(2, 0), (16, 0), (18, 6), (0, 6)], (80, 86, 98, 255))
    A.rect([3, 5, 15, 7], (255, 236, 180, 255), 255)
    return A


def wall_lamp():
    A = Art(8, 10)
    A.rect([3, 0, 4, 3], (30, 30, 36, 255))
    A.d.pieslice([0, 2, 8, 10], 180, 360, fill=(70, 74, 84, 255))
    A.ell([2, 5, 6, 9], (255, 232, 170, 255), 255)
    return A


def lampion():
    A = Art(14, 20)
    A.line([(7, 0), (7, 4)], (30, 26, 30, 255))
    A.ell([1, 4, 13, 16], (200, 50, 40, 255), 220)
    A.rect([4, 3, 10, 5], (60, 40, 30, 255))
    A.line([(7, 16), (7, 20)], (214, 170, 70, 255))
    return A


def jemuran_gang(w):
    A = Art(w, 34)
    A.line([(0, 2), (w // 2, 6), (w, 2)], (30, 28, 34, 255))
    r = random.Random(w)
    x = 4
    while x < w - 16:
        c = r.choice([(206, 200, 188), (150, 68, 88), (60, 90, 140), (200, 170, 60), (90, 130, 90)])
        y = 3 + int(4 * math.sin(math.pi * x / w))
        ww, hh = r.randint(8, 14), r.randint(12, 26)
        A.rect([x, y, x + ww, y + hh], c + (255,))
        A.line([(x + 2, y + 2), (x + 2, y + hh - 2)], mul(c, .75))
        x += ww + r.randint(2, 6)
    return A


def bendera_tali(w):
    A = Art(w, 12)
    A.line([(0, 1), (w // 2, 4), (w, 1)], (30, 28, 34, 255))
    for i, x in enumerate(range(2, w - 4, 8)):
        y = 1 + int(3 * math.sin(math.pi * x / w))
        A.poly([(x, y), (x + 6, y), (x + 3, y + 7)], (196, 44, 44, 255) if i % 2 else (232, 228, 220, 255))
    return A


def polisi_tidur(w):
    A = Art(w, 5)
    for i, x in enumerate(range(0, w, 8)):
        A.rect([x, 0, x + 7, 4], (210, 180, 40, 255) if i % 2 else (30, 28, 32, 255))
    return A


def pohon_layer(seed, w=150, h=120, flowers=True, dark=1.0):
    A = Art(w, h)
    r = random.Random(seed)
    for _ in range(4):
        T.foliage(A, r.randint(30, w - 30), r.randint(30, h - 30), r.randint(26, 44), r.randint(18, 30), 220, r.randint(0, 999), flowers)
    if dark != 1.0:
        a = np.array(A.im)
        a[..., :3] = (a[..., :3] * dark).astype(np.uint8)
        A.im.paste(Image.fromarray(a))
    return A


def batang():
    """Batang pohon trembesi: kulit kayu beralur, akar melebar, cabang ke tajuk, kaki dicat kapur putih."""
    w, h = 40, 170
    A = Art(w, h)
    r = random.Random(17)
    base = (112, 90, 72)
    out = [(4, h - 1), (9, h - 10), (12, h - 40), (13, 70), (9, 40), (2, 14), (6, 10), (14, 34), (17, 22),
           (16, 2), (22, 2), (21, 30), (26, 16), (33, 4), (37, 8), (27, 40), (26, 70), (27, h - 40), (31, h - 10),
           (37, h - 1)]
    A.poly(out, base + (255,))
    m = np.array(A.im)[..., 3] > 0
    arr = np.array(A.im)
    yy, xx = np.mgrid[0:h, 0:w]
    # alur kulit kayu: garis vertikal bergelombang
    for k in range(16):
        x = r.uniform(6, 34)
        ph = r.uniform(0, 6)
        y0, y1 = r.randint(30, 100), r.randint(110, h)
        for y in range(y0, y1):
            xi = int(x + math.sin(y * .13 + ph) * 1.2)
            if 0 <= xi < w and m[y, xi]:
                arr[y, xi, :3] = mul(base, .58)[:3]
                if xi + 1 < w and m[y, xi + 1]:
                    arr[y, xi + 1, :3] = mul(base, 1.18)[:3]
    # bayangan silindris: kiri gelap, kanan terang
    cols = np.where(m.any(0))[0]
    for y in range(h):
        row = np.where(m[y])[0]
        if len(row) < 3:
            continue
        a, b = row[0], row[-1]
        t = (np.arange(a, b + 1) - a) / max(1, b - a)
        k = .62 + .62 * np.clip(np.sin(t * math.pi * .9 + .25), 0, 1)
        arr[y, a:b + 1, :3] = np.clip(arr[y, a:b + 1, :3] * k[:, None], 0, 255)
        arr[y, b, :3] = (176, 150, 120)                    # tepi terkena lampu gerobak
    # lumut & bintik
    for _ in range(120):
        x, y = r.randrange(w), r.randrange(40, h)
        if m[y, x]:
            arr[y, x, :3] = r.choice([(86, 104, 62), (70, 88, 54), (140, 124, 100), (60, 48, 40)])
    # kaki pohon dicat kapur putih (kebiasaan di Indonesia)
    for y in range(h - 34, h):
        row = np.where(m[y])[0]
        if len(row):
            a, b = row[0], row[-1]
            t = (np.arange(a, b + 1) - a) / max(1, b - a)
            k = .7 + .4 * np.sin(t * math.pi)
            arr[y, a:b + 1, :3] = np.clip(np.array((214, 210, 196)) * k[:, None], 0, 255)
    for x in range(0, w, 3):                               # cat luntur menetes
        y = h - 34 - r.randint(0, 5)
        if m[y, x]:
            arr[y:h - 34, x, :3] = (190, 186, 172)
    A.im.paste(Image.fromarray(arr))
    return A.outline()


def planter():
    A = Art(50, 16)
    T.bricks(A, [0, 2, 49, 15], (132, 78, 62, 255), 3)
    A.rect([0, 0, 49, 3], (150, 132, 116, 255))
    return A


def kabel_coil():
    A = Art(24, 30)
    for k in range(4):
        A.d.arc([1 + k, 2 + k * 2, 22 - k, 26 + k], 0, 360, fill=(16, 14, 20, 255))
    return A


def tiang_tex():
    A = Art(7, 200)
    A.rect([0, 0, 6, 199], (104, 102, 108, 255))
    A.side((0, 0, 7, 200), 1.3, .6)
    A.grain((0, 0, 7, 200), .12, 3)
    for y, c in ((120, (224, 214, 178)), (134, (232, 232, 226)), (146, (196, 74, 62))):
        A.rect([0, y, 6, y + 10], c + (255,))
    A.rect([0, 182, 6, 199], (188, 170, 70, 255))
    A.line([(0, 186), (6, 190)], (30, 28, 34, 255), 2)
    return A


def palang():
    A = Art(44, 8)
    A.rect([0, 4, 43, 7], (70, 66, 74, 255))
    for x in (1, 40):
        A.rect([x, 0, x + 2, 3], (196, 196, 186, 255))
    return A


def puddle_noise(seed=5):
    r = np.random.default_rng(seed)
    small = Image.fromarray((r.random((40, 90)) * 255).astype(np.uint8))
    big = np.array(small.resize((1800, 800), Image.BICUBIC), np.float32) / 255
    det = Image.fromarray((r.random((160, 360)) * 255).astype(np.uint8))
    big = big * .8 + np.array(det.resize((1800, 800), Image.BICUBIC), np.float32) / 255 * .2

    def f(x, z):
        xi = (np.nan_to_num(x).astype(np.int64)) % 1800
        zi = (np.nan_to_num(z * 2).astype(np.int64)) % 800
        v = big[zi, xi]
        return np.clip((v - .52) * 4.0, 0, .85)
    f.peta = np.clip((big - .52) * 4.0, 0, .85)      # peta 1800x800 (x, z*2) untuk diekspor ke Godot
    return f


# ---------------------------------------------------------------- susun dunia
def build():
    B = Builder()
    S = B.S
    MS = Massa(B)
    fronts = []
    P = lambda *a: np.array(a, float)

    # ---------- langit jauh, gunung, siluet kota
    S.add(skyline_tex(5, (44, 48, 80, 255), 1600, 300), (-1800, 900, 2600), (6400, 0, 0), (0, -1000, 0))
    S.add(skyline_tex(9, (34, 36, 62, 255), 1400, 240, .35), (-1200, 520, 1700), (4800, 0, 0), (0, -540, 0))
    S.front(masjid_tex(), 860, -10, 1650, s=3.2)

    # ---------- A. rumah tingkat (x -140..140)
    x0, z = -140.0, 100.0
    A = rumah_tingkat()
    B.front(A, x0, 0, z)
    xa1 = x0 + A.w * TX
    fronts.append((x0, xa1, z))
    B.front(balkon(), x0, 134, z - 34)                        # balkon menjorok
    for k, (jx, jc) in enumerate(JEMURAN_BALKON):             # jemuran tergantung di pagar balkon
        B.front(KD.kain(jc, seed=k), x0 + jx * TX, 134 + 10 * TX, z - 34.6, tag="goyang")
    S.floor(solid((110, 100, 92, 255)), x0, z - 34, 134, sx=A.w * TX, sz=34, wet=0)
    B.S.ceiling(solid((70, 62, 60)), x0, z - 34, 133, sx=A.w * TX, sz=34)
    B.side(wall(tx(34), tx(10), (112, 100, 92, 255), 3), xa1, z - 34, 128, +1)
    canopy = roof_tex(tx(80), tx(30), (146, 72, 52, 255), 2)
    B.tilt(canopy, x0 + 20, x0 + 110, 112, z - 26, 124, z)
    MS.blok(x0, xa1, z, z + 220, 0, top_of(A), (140, 118, 98), 11, front=None, sides=(True, False),
            extras=("toren", "antena"))
    B.attach.append(P(x0 + 260, 250, z))
    B.light(P(x0 + 112, 150, z - 12), (255, 214, 150), 120, .9)
    B.light(P(x0 + 180, 160, z - 10), (255, 180, 100), 110, .9)

    # ---------- B. warung Bu Sari (x 140..400)
    x0 = xa1
    A = warung_front()
    B.front(A, x0, 0, z)
    xb1 = x0 + A.w * TX
    fronts.append((x0, xb1, z))
    ox0, ox1 = x0 + 10 * TX, x0 + 137 * TX
    zwb = z + 120                                             # dinding belakang warung
    wc = (200, 180, 140, 255)
    B.recess(ox0, ox1, 0, 82 * TX, z, zwb, warung_back(), wc, 21, tutup=False,
             side_art=(dinding_warung(tx(zwb - z), 82, wc, 21), dinding_warung(tx(zwb - z), 82, wc, 22, kanan=True)))
    B.light(P(ox0 + 96, 84, z + 46), (255, 206, 140), 230, 1.7)
    B.light(P(ox0 + 70, 70, zwb - 34), (255, 214, 160), 120, .45)
    # ruang keluarga di balik pintu, diterangi TV
    B.recess(ox0 + 62 * TX, ox0 + 89 * TX, 0, 56 * TX, zwb, zwb + 44, ruang_belakang(), (132, 150, 140, 255), 24,
             light=(P(ox0 + 72 * TX, 30, zwb + 30), (130, 170, 255), 80, 1.1), floor_col=(120, 80, 60))
    B.front(tirai(), ox0 + 62 * TX, 6 * TX, zwb - .8)
    # kulkas minuman di sudut kiri belakang
    kx0, kx1, kh = ox0 + 3 * TX, ox0 + 30 * TX, 58 * TX
    B.box(kx0, kx1, zwb - 27, zwb - 1, 0, kh, front=kulkas_minum(), right=kulkas_sisi(), top=solid((206, 208, 206, 255)))
    B.light(P((kx0 + kx1) / 2, 40, zwb - 40), (200, 235, 255), 70, .45)
    # barang di lantai, dari depan ke belakang
    B.front(karung(), ox0 + 6, 0, z + 46)
    B.front(T.kardus(), ox0 + 52, 0, z + 64)
    B.front(tabung_gas(), ox0 + 46 * TX, 0, zwb - 14)
    B.front(kerupuk_gantung(), ox0 + 30, 62, z + 84)
    B.front(lampu_gantung(), ox0 + 87, 74, z + 46)
    # meja etalase dan isinya
    B.front(etalase_warung(), ox0, 0, z + 14)
    S.floor(solid((186, 132, 84, 255)), ox0, z + 14, 26 * TX, sx=126 * TX, sz=24, wet=0)
    B.front(timbangan(), ox0 + 10, 26 * TX, z + 22)
    B.front(telur(), ox0 + 56, 26 * TX, z + 28)
    B.front(toples(), ox0 + 120, 26 * TX, z + 24)
    B.front(saset(), ox0 + 8, 82, z + 6)
    aw = awning_tex(tx(ox1 - ox0 + 30), tx(44), (40, 88, 150, 255), (222, 216, 202, 255))
    B.tilt(aw, ox0 - 15, ox1 + 15, 108, z - 40, 124, z)
    B.front(awning_valance(aw.w, (40, 88, 150, 255), (222, 216, 202, 255)), ox0 - 15, 97, z - 40)
    B.side(gang_side(tx(170), tx(300), (60, 112, 102, 255), 22, extra=lambda A: (
        ad_wall(A, [16, 60, 100, 108], (190, 60, 40, 255), [("CAT TEMBOK", 4, (250, 236, 200, 255), T.FB),
                                                             ("ANTI BOCOR", 22, (250, 236, 200, 255), T.F)], 4))),
           xb1, z, 0, +1)
    MS.blok(x0, xb1, z, z + 170 * 1.0, 0, top_of(A), (60, 112, 102), 23, front=None, sides=(False, False),
            extras=("toren",))
    B.front(blade_sign([("PULSA", (240, 240, 230, 255)), ("TOKEN", (240, 240, 230, 255))], (200, 40, 40, 255), None),
            xb1 - 40, 150, z - 34)
    B.light(P(xb1 - 22, 170, z - 40), (255, 90, 80), 60, .5)
    B.attach.append(P(x0 + 150, 260, z))

    # ---------- C. Gang Melati (x 400..480), lantai ke z=900
    g0, g1, gz = xb1, xb1 + 80, 900.0
    gf = Art(80, int(gz - 60))
    gf.rect([0, 0, 80, gf.h], (96, 94, 96, 255))
    for yy in range(0, gf.h, 40):
        gf.line([(0, yy), (80, yy)], (70, 68, 72, 255))
    gf.grain((0, 0, 80, gf.h), .16, 3)
    gf.rect([0, 0, 10, gf.h], (40, 44, 48, 255))                       # got terbuka
    for yy in range(0, gf.h, 60):
        gf.rect([0, yy, 10, yy + 28], (110, 106, 104, 255))
    rr = random.Random(8)
    for _ in range(90):
        x, y = rr.randrange(80), rr.randrange(gf.h)
        gf.line([(x, y), (x + rr.randint(-8, 8), y + rr.randint(3, 14))], (64, 62, 66, 255))
    gf.ao((0, 0, 12, gf.h), .6, 1)
    gf.ao((68, 0, 80, gf.h), 1, .6)
    B.floor(gf, g0, 60, 0, wet=.35)
    B.front(polisi_tidur(tx(80)), g0, 0, 150)
    S.floor(solid((190, 160, 40, 255)), g0, 150, 5 * TX, sx=80, sz=6, wet=0)
    # dinding kiri gang (menghadap +x) sudah ada: sisi warung z 100..340; lanjutkan lebih dalam
    segs_l = [(340, 520, 230, (160, 140, 120, 255)), (520, 700, 190, (130, 150, 160, 255)), (700, 900, 250, (170, 130, 110, 255))]
    for k, (a, b, hgt, c) in enumerate(segs_l):
        xw = g0 - (6 if k % 2 else 0)
        B.side(gang_side(tx(b - a), tx(hgt), c, 50 + k), xw, a, 0, +1)
        MS.blok(xw - 150, xw, a, b, 0, hgt, c, 150 + k, sides=(False, False), back=False,
                roof="pelana_z", rh=46, eave=12, roof_col=[(150, 74, 54, 255), (120, 66, 56, 255), (96, 90, 96, 255)][k % 3],
                extras=("antena",) if k == 1 else ())
    segs_r = [(330, 430, 260, (120, 130, 150, 255)), (430, 620, 200, (176, 160, 130, 255)),
              (620, 900, 240, (130, 120, 110, 255))]
    for k, (a, b, hgt, c) in enumerate(segs_r):
        xw = g1 + (6 if k == 1 else 0)
        B.side(gang_side(tx(b - a), tx(hgt), c, 70 + k), xw, a, 0, -1)
        MS.blok(xw, xw + 150, a, b, 0, hgt, c, 170 + k, sides=(False, False), back=False,
                roof="pelana_z" if k != 0 else "dak", rh=44, eave=12, roof_col=(140, 70, 52, 255),
                extras=("toren",) if k == 0 else ())
    B.front(gang_end(), g0, 0, gz)
    MS.blok(g0 - 90, g1 + 90, gz + 2, gz + 160, 0, 200, (118, 110, 136), 190, front="auto", sides=(False, False),
            roof="pelana_x", rh=56, eave=14, extras=("antena",))
    # portal gang
    for px in (g0 + 2, g1 - 12):
        B.front(pillar(tx(150), int(px)), px, 0, 92)
        B.side(pillar(tx(150), int(px) + 1), px + 7 * TX, 92, 0, +1)
        B.side(pillar(tx(150), int(px) + 2), px, 92, 0, -1)
    B.front(portal_gang(), g0 + 1, 150, 92)
    for k, zz in enumerate((230, 410, 600, 800)):
        side_x, f = (g0, +1) if k % 2 else (g1, -1)
        B.front(wall_lamp(), side_x + f * 8 - 4, 118, zz)
        B.light(P(side_x + f * 14, 112, zz), (255, 196, 120), 150, 1.3, .02)
    B.front(jemuran_gang(tx(80)), g0, 120, 330, tag="goyang")
    B.front(bendera_tali(tx(80)), g0, 175, 200)
    B.front(bendera_tali(tx(80)), g0, 160, 520)
    for zz, c in ((300, (40, 40, 52, 255)), (650, (130, 40, 40, 255))):
        B.bill(motor_rear(c), g1 - 22, 0, zz)
    for zz in (180, 260, 470, 560, 760):
        B.bill(T.pot(zz, zz % 2 == 0), g0 + 16 if zz % 3 else g1 - 16, 0, zz, s=1.3)

    # ---------- D. pos ronda + rumah berpagar (x 480..720)
    x0 = g1
    A = rumah_satu()
    B.front(A, x0 + 10, 0, 170)
    xr1 = x0 + 10 + A.w * TX
    MS.blok(x0 + 10, xr1, 170, 330, 0, A.h * TX, (198, 178, 136), 32, front=None, sides=(True, True),
            roof="pelana_x", rh=70, eave=20, roof_col=(150, 74, 54, 255))
    B.side(wall(tx(70), tx(60), (150, 140, 128, 255), 33), x0, 100, 0, -1)
    # dinding samping kanan gang di depan rumah (pagar tembok) sampai segmen berikutnya
    B.side(gang_side(tx(160), tx(70), (150, 136, 112, 255), 34, lit=False), g1, 170, 0, -1)
    yard = Art(int(xr1 - x0 + 20), 70)
    yard.rect([0, 0, yard.w, 70], (88, 92, 70, 255))
    yard.grain((0, 0, yard.w, 70), .2, 5)
    for xx in range(30, 120, 12):
        yard.rect([xx, 10, xx + 9, 60], (120, 116, 110, 255))
    B.floor(yard, x0, 100, 0, wet=.2)
    pg = pagar(tx(xr1 - x0 + 20), tx(64))
    hole(pg, [tx(30), 0, tx(80), tx(64) - 15])
    B.front(pg, x0, 0, 100)
    for zz, xx in ((130, x0 + 120), (140, x0 + 200), (160, x0 + 30)):
        B.bill(T.pot(int(xx), True), xx, 0, zz, s=1.4)
    B.light(P(x0 + 70, 120, 160), (255, 230, 170), 110, 1.0)
    # pos ronda: kotak 3D kecil di trotoar
    px0, px1, pz0, pz1 = x0 + 120, x0 + 230, 12.0, 70.0
    pr = pos_ronda_tex()
    back = Art(pr.w, pr.h)
    back.rect([0, 0, back.w, back.h], (0, 0, 0, 0))
    back.rect([0, 22, back.w - 1, 52], (62, 78, 58, 255))
    for xx in range(2, back.w, 6):
        back.line([(xx, 22), (xx, 52)], (46, 60, 44, 255), 2)
    B.front(back, px0, 0, pz1)
    B.front(pr, px0, 0, pz0 + 30)
    S.floor(solid((148, 102, 66)), px0, pz0 + 30, 52 * TX - 26, sx=pr.w * TX, sz=40, wet=0)
    sideb = Art(tx(40), pr.h)
    sideb.rect([0, 0, sideb.w, sideb.h], (0, 0, 0, 0))
    for xx in (0, sideb.w - 4):
        sideb.rect([xx, 0, xx + 3, sideb.h - 1], (110, 74, 48, 255))
    sideb.rect([0, 22, sideb.w - 1, 52], (60, 76, 56, 255))
    B.side(sideb, px0, pz0 + 30, 0, -1)
    B.side(sideb, px0 + pr.w * TX, pz0 + 30, 0, +1)
    B.tilt(seng_tex(tx(px1 - px0 + 20), tx(50), (150, 92, 66, 255), 9), px0 - 10, px0 + pr.w * TX + 10, 92, pz0 + 18, 104, pz1 + 6)
    B.front(kentongan(), px0 + pr.w * TX - 14, 54, pz0 + 29)
    B.light(P(px0 + 60, 84, pz0 + 46), (255, 196, 110), 120, 1.3, .03)
    B.front(wall_lamp(), px0 + 56, 82, pz0 + 40)

    # ---------- E. bengkel (x 720..900)
    x0 = xr1 + 20
    A = bengkel_front()
    ze = 90.0
    B.front(A, x0, 0, ze)
    xe1 = x0 + A.w * TX
    fronts.append((x0, xe1, ze))
    B.recess(x0 + 8 * TX, x0 + 132 * TX, 0, 61 * TX, ze, ze + 90, bengkel_back(), (110, 100, 90, 255), 41,
             light=(P(x0 + 98, 80, ze + 50), (190, 220, 255), 200, 1.5))
    B.front(kompresor(), x0 + 120, 0, ze + 30)
    for zz, xx in ((60, x0 + 20), (70, x0 + 52)):
        B.bill(ban_stack(), xx, 0, zz, s=1.3)
    B.bill(MB.parkir(MB.VARIAN["beat_hitam"]), x0 + 140, 0, 50, s=1.0)
    B.attach.append(P(x0 + 100, 230, ze))
    MS.blok(x0, xe1, ze, ze + 160, 0, max(top_of(A), 232), (146, 128, 92), 42, front=None, sides=(True, False),
            extras=("toren",))

    # ---------- F. Jalan Kenanga (persimpangan): lebar 240 = trotoar 40 + aspal 160 + trotoar 40
    sl0 = xe1                                 # tepi kiri jalan samping (kaki dinding)
    sr1 = sl0 + 240                           # tepi kanan jalan samping (kaki dinding)
    r0, r1 = sl0 + SW_SIMPANG, sr1 - SW_SIMPANG   # badan jalan (aspal) di antara dua trotoar
    zfar = 1500.0
    # dinding kiri jalan samping (menghadap +x): sisi bengkel lalu deretan ruko
    B.side(gang_side(tx(160), tx(240), (140, 120, 90, 255), 81, extra=lambda A: (
        ad_wall(A, [10, 40, 106, 86], (40, 90, 140, 255), [("SEDOT WC", 3, (250, 240, 120, 255), T.FB),
                                                          ("0812-0000-123", 20, (250, 250, 240, 255), T.F)], 7))),
           sl0, ze, ROAD, +1)
    zz = ze + 160
    k = 0
    names = [("TOKO EMAS", (160, 120, 30, 255)), ("FOTOKOPI", (40, 80, 150, 255)), ("WARTEG BAHARI", (150, 40, 40, 255)),
             ("KONTER HP", (40, 120, 90, 255)), ("SALON", (150, 60, 120, 255))]
    while zz < zfar:
        L = random.Random(k).randint(170, 260)
        hgt = random.Random(k + 9).choice((220, 260, 300))
        nm = names[k % len(names)]
        cc = random.Random(k).choice([(150, 130, 110, 255), (120, 136, 150, 255), (170, 150, 120, 255)])
        A = street_far(tx(L), tx(hgt), cc, 90 + k, nm[0], nm[1])
        B.side(A, sl0, zz, ROAD, +1)
        MS.blok(sl0 - 170, sl0, zz, zz + L, ROAD, A.h * TX, cc, 200 + k, sides=(False, False), back=False,
                extras=("toren", "antena") if k % 2 else ("toren",))
        if k % 2 == 0:
            bs = blade_sign([(nm[0].split()[0], (250, 240, 220, 255))], nm[1], None)
            B.front(bs, sl0 + 2, 150, zz + 40)
            B.light(P(sl0 + 20, 150, zz + 36), (255, 210, 160), 90, .7)
        B.tilt_side(awning_tex(tx(L - 20), tx(30), (60, 110, 150, 255) if k % 2 else (170, 60, 50, 255), (220, 214, 200, 255), False),
                    sl0, zz + 10, zz + L - 10, 96, 84, 28, +1)
        B.light(P(sl0 + 20, 60, zz + L / 2), (255, 190, 110), 140, 1.1)
        zz += L
        k += 1
    # dinding kanan jalan samping (menghadap -x)
    zz = zt1_ = 470.0                          # mulai setelah dinding samping warkop (hindari dua bidang menumpuk)
    k = 0
    while zz < zfar:
        L = random.Random(k + 40).randint(170, 280)
        hgt = random.Random(k + 49).choice((200, 240, 280))
        nm = names[(k + 2) % len(names)]
        cc = random.Random(k + 3).choice([(160, 150, 130, 255), (110, 120, 130, 255), (150, 110, 90, 255)])
        A = street_far(tx(L), tx(hgt), cc, 140 + k, nm[0], nm[1])
        B.side(A, sr1, zz, ROAD, -1)
        MS.blok(sr1, sr1 + 170, zz, zz + L, ROAD, A.h * TX, cc, 230 + k, sides=(False, False), back=False,
                extras=("toren",) if k % 2 == 0 else ("antena",))
        if k % 2:
            bs = blade_sign([(nm[0].split()[0], (250, 240, 220, 255))], nm[1], None)
            B.front(bs, sr1 - 2 - bs.w * TX, 140, zz + 50)
        B.tilt_side(awning_tex(tx(L - 20), tx(30), (60, 140, 90, 255) if k % 2 else (190, 150, 50, 255), (220, 214, 200, 255), False),
                    sr1, zz + 10, zz + L - 10, 96, 84, 28, -1)
        B.light(P(sr1 - 20, 60, zz + L / 2), (255, 190, 110), 140, 1.0)
        zz += L
        k += 1
    B.front(street_far(tx(sr1 - sl0 + 200), tx(260), (110, 100, 120, 255), 200, "MINIMARKET 24 JAM", (40, 100, 160, 255), .7),
            sl0 - 100, ROAD, zfar)
    B.light(P((sl0 + sr1) / 2, 60, zfar - 30), (220, 240, 255), 300, 1.2)
    # lantai jalan samping
    def zebra(A):
        for x in range(30, A.w - 30, 18):
            A.rect([x, A.h - 98, x + 10, A.h - 8], (200, 200, 196, 255))
        cx = A.w // 2
        A.rect([cx + 6, A.h - 112, A.w - 30, A.h - 106], (214, 212, 204, 255))   # garis henti lajur keluar
        for y in range(0, A.h - 140, 50):
            A.rect([cx - 2, y, cx + 2, y + 24], (210, 200, 150, 255))
        for x in (6, A.w - 9):                              # garis tepi putus-putus + genangan di kaki dinding
            for y in range(0, A.h - 120, 30):
                A.rect([x, y, x + 2, y + 16], (150, 150, 146, 255))
        A.rect([0, 0, 4, A.h], (34, 34, 42, 255))
        A.rect([A.w - 4, 0, A.w, A.h], (34, 34, 42, 255))
        A.grain((0, 0, A.w, A.h), .12, 9)
    B.floor(asphalt_tex(int(r1 - r0) + 4, int(zfar + 50), 21, zebra), r0 - 2, -50, ROAD, wet=.4)
    # trotoar kiri & kanan jalan samping, menyambung dari trotoar utama, dengan muka kanstin menghadap aspal
    for xa, xb, xc, f, sd in ((sl0, r0, r0, +1, 31), (r1, sr1, r1, -1, 32)):
        B.floor(sidewalk_tex(xa, xb, CURB, zfar, [], sd), xa, CURB, 0, wet=.22)
        B.side_fit(curb_tex(int(zfar - CURB)), xc, CURB, zfar, ROAD, 0, f)
    cs = Art(int(60 - CURB), 34)                            # profil tangga warkop dilihat dari jalan samping
    steps = ((CURB, 30, 10), (30, 45, 18), (45, 60, 26), (60, 62, 34))
    for za_, zb_, hh in steps:
        cs.rect([int(za_ - CURB), 34 - hh, int(zb_ - CURB), 34], (150, 140, 130, 255))
        cs.line([(int(za_ - CURB), 34 - hh), (int(zb_ - CURB), 34 - hh)], (190, 182, 170, 255))
    cs.rect([0, 24, int(30 - CURB), 34], (210, 206, 198, 255))
    for x in range(0, int(30 - CURB), 20):
        cs.rect([x, 24, x + 9, 34], (40, 38, 44, 255))
    cs.grain((0, 0, cs.w, cs.h), .12, 4)
    cs.ao((0, 0, cs.w, cs.h), .4, 1)
    B.side_fit(cs, sr1, CURB, 62, ROAD, 24, -1)
    # motor di jalan samping, lampu
    for zz, xx in ((420, r0 + 24), (800, r1 - 24)):
        B.bill(motor_rear((50, 50, 64, 255)), xx, ROAD, zz, s=1.0)
    B.light(P(r0 + 120, 40, 250), (255, 240, 200), 90, .8)

    # ---------- G. Warkop Kenangan berteras (x 1110..1410)
    x0 = sr1
    zt0, zt1, zw = 30.0, 60.0, 250.0                          # zw: dinding belakang warkop
    W = 214 * TX
    xg1 = x0 + W
    for i, (zz, yy) in enumerate(((zt0, 0), (zt0 + 15, 8), (zt1, 16))):    # anak tangga
        st = Art(tx(W), 6)
        st.rect([0, 0, st.w, 5], (150, 140, 130, 255))
        st.line([(0, 0), (st.w, 0)], (190, 182, 170, 255))
        st.grain((0, 0, st.w, 6), .1, i)
        B.front(st, x0, yy, zz)
        tp = Art(int(W), 15 if i < 2 else int(zw - zt1))
        tp.rect([0, 0, tp.w, tp.h], (150, 140, 130, 255))
        if i == 2:
            rr = random.Random(4)
            for yq in range(0, tp.h, 20):
                for xq in range(0, tp.w, 20):
                    tp.rect([xq + 1, yq + 1, xq + 19, yq + 19], mul((160, 120, 100), rr.uniform(.85, 1.12)))
            tp.ao((0, 0, tp.w, 30), .5, 1)
        B.floor(tp, x0, zz, yy + 8, wet=.15)
    fronts.append((x0, xg1, zt0))
    B.front(warkop_dinding(), x0, 24, zw)
    B.light(P(x0 + 140, 110, 150), (255, 170, 90), 230, 1.5)
    ceil_ = Art(tx(W), tx(zw - zt1))
    ceil_.rect([0, 0, ceil_.w, ceil_.h], (96, 70, 56, 255))
    for xx in range(0, ceil_.w, 10):
        ceil_.line([(xx, 0), (xx, ceil_.h)], (70, 50, 40, 255))
    B.ceil(ceil_, x0, zt1, 170)
    B.front(warkop_fascia(), x0, 170, zt1 - 1)
    B.front(warkop_upper(), x0, 170 + 26 * TX, zt1)
    for px in (x0 + 4, x0 + W / 2 - 5, xg1 - 14):                           # tiang teras
        col = pillar(tx(150), int(px), red=False)
        B.front(col, px, 24, zt1 + 2)
        B.side(col, px + 7 * TX, zt1 + 2, 24, +1)
        B.side(col, px, zt1 + 2, 24, -1)
    lw = gang_side(tx(410), tx(180), (150, 92, 62, 255), 64, extra=lambda A: (
        ad_wall(A, [150, 36, 250, 80], (40, 70, 140, 255), [("KOPI KAPAL", 4, (250, 236, 200, 255), T.FB),
                                                          ("NIKMATNYA ASLI", 22, (250, 236, 200, 255), T.F)], 9)))
    B.side_fit(lw, x0, zt1, 470, ROAD, 170, -1)
    B.side_fit(wall(tx(50), tx(170), (150, 92, 62, 255), 63), xg1, zt1, 110, 0, 170, +1)
    MS.blok(x0, xg1, zt1, 470, 170, 170 + 26 * TX + warkop_upper().h * TX - 170, (150, 92, 62), 66, front=None,
            sides=(True, True), extras=("toren", "antena"))
    # interior warkop: dinding belakang penuh sampai plafon + dinding dalam kiri/kanan
    for xi, f in ((x0 + .6, +1), (xg1 - .6, -1)):
        iw = dinding_warkop(tx(zw - zt1), tx(148), (176, 120, 86, 255), 65 + f, kanan=f < 0)
        iw.ao((0, 0, iw.w, iw.h), 1, 1)
        iw.side((0, 0, iw.w, iw.h), .5 if f > 0 else 1.0, 1.0 if f > 0 else .5)
        B.side_fit(iw, xi, zt1, zw + 1, 24, 172, f)
    aw = awning_tex(tx(W), tx(34), (176, 58, 46, 255), (224, 214, 196, 255))
    B.tilt(aw, x0, xg1, 146, zt1 - 34, 168, zt1)
    B.front(awning_valance(aw.w, (176, 58, 46, 255), (224, 214, 196, 255)), x0, 135, zt1 - 34)
    for lx in (x0 + 80, x0 + 220):
        B.front(lampion(), lx, 112, zt1 + 30)
        B.light(P(lx + 10, 110, zt1 + 28), (255, 120, 60), 170, 1.6, .06)
    for tx_, tz in ((x0 + 60, 110), (x0 + 210, 120), (x0 + 112, 172)):
        B.bill(T.kursi(), tx_, 24, tz, s=1.5)
    # dapur di balik pintu, bercahaya neon dingin
    B.recess(x0 + 13 * TX, x0 + 44 * TX, 24, 24 + 77 * TX, zw, zw + 70, dapur_back(), (196, 212, 204, 255), 67,
             light=(P(x0 + 28 * TX, 100, zw + 34), (200, 245, 225), 120, 1.0), floor_col=(120, 124, 122))
    # meja saji di depan rak, bangku bar, dan barang di atas meja
    mx0, mx1, mz0, mz1, my = x0 + 152, x0 + 152 + 89 * TX, 205.0, 227.0, 24 + 26 * TX
    B.box(mx0, mx1, mz0, mz1, 24, my, front=meja_saji(), left=meja_saji_sisi(), top=solid((186, 132, 84, 255)))
    B.front(saji_depan(), mx0, my, mz0 + 5)
    B.front(saji_belakang(), mx0, my, mz1 - 4)
    B.bill(bangku_bar(), (mx0 + mx1) / 2 - 8, 24, mz0 - 9)
    B.front(pisang_gantung(), mx1 - 26, 118, mz0 + 6)
    B.front(lampu_gantung(14), mx0 + 62, 112, mz0 + 10)
    B.light(P(mx0 + 70, 112, mz0 + 4), (255, 200, 120), 150, 1.2)
    # sudut kiri belakang: krat botol dan dispenser
    B.bill(krat_botol(), x0 + 86, 24, zw - 12)
    B.bill(dispenser(), x0 + 118, 24, zw - 9)
    B.attach.append(P(x0 + 120, 280, zt1))
    B.light(P(x0 + 150, 160, zt1 + 40), (255, 190, 110), 160, .8)

    # ---------- H. pohon besar + apotek (x 1410..1700)
    x0 = xg1
    za = 110.0
    A = apotek_front()
    B.front(A, x0, 0, za)
    xh1 = x0 + A.w * TX
    fronts.append((x0, xh1, za))
    B.recess(x0 + 12 * TX, x0 + 112 * TX, 0, 80 * TX, za, za + 70, apotek_back(), (220, 230, 226, 255), 71,
             light=(P(x0 + 90, 100, za + 35), (210, 250, 230), 200, 1.6))
    B.front(blade_sign([("+", (250, 250, 250, 255))], (40, 150, 90, 255), None, w=20), xh1 - 30, 170, za - 34)
    B.light(P(xh1 - 20, 175, za - 40), (120, 255, 170), 80, .7, .0)
    MS.blok(x0, xh1, za, za + 200, 0, top_of(A), (190, 190, 182), 72, front=None, sides=(False, True),
            extras=("toren",))
    tr_x = x0 + 40
    B.front(planter(), tr_x - 35, 0, -36)
    B.front(batang(), tr_x - 26, 0, -31)
    for k, (dz, dy, dx, dk) in enumerate(((-24, 150, -70, .8), (-10, 165, 40, .9), (-34, 178, -10, 1.0), (-16, 196, 60, .85), (-42, 160, -110, .75))):
        B.front(pohon_layer(300 + k, dark=dk), tr_x + dx - 105, dy, dz)
    B.front(T.gerobak(), tr_x + 90, 0, 0 + 22)
    uap_bakso = (tr_x + 90 + 73 * TX, (96 - 27) * TX, 21.0)       # atas panci kuah
    B.light(P(tr_x + 150, 80, 20), (255, 196, 110), 130, 1.3)
    B.bill(MB.parkir(MB.VARIAN["activa_biru"]), x0 + 230, 0, 60, s=1.0)
    B.attach.append(P(x0 + 140, 280, za))

    # ---------- I. kios tutup + kios terbuka (x 1700..2100)
    x0 = xh1
    A = kios_front(150, 200, (130, 140, 120, 255), 81, "BAN DALAM & AKI", "SERVIS KILAT", (200, 170, 40, 255), (30, 30, 30, 255), False)
    B.front(A, x0, 0, 90)
    x1 = x0 + A.w * TX
    A2 = kios_front(170, 214, (170, 120, 110, 255), 82, "MIE AYAM PAK NO", "BAKSO - ES JERUK", (150, 40, 40, 255), (250, 230, 200, 255))
    B.front(A2, x1, 0, 100)
    x2 = x1 + A2.w * TX
    B.recess(x1 + 10 * TX, x2 - 10 * TX, 0, 96 * TX, 100, 170, kedai_back(), (210, 160, 120, 255), 83,
             light=(P(x1 + 120, 100, 135), (255, 190, 110), 190, 1.5))
    B.side(wall(tx(10), tx(200), (130, 140, 120, 255), 84), x1, 90, 0, +1)
    fronts += [(x0, x1, 90), (x1, x2, 100)]
    MS.blok(x0, x1, 90, 280, 0, top_of(A), (130, 140, 120), 85, front=None, sides=(True, False), extras=("antena",))
    MS.blok(x1, x2, 100, 300, 0, top_of(A2), (170, 120, 110), 86, front=None, sides=(True, True), extras=("toren",))

    # ---------- baris belakang: rumah & ruko di balik deretan depan agar langit tidak bolong di sela bangunan
    rb = random.Random(404)
    skip = [(g0 - 160, g1 + 160), (sl0 - 180, sr1 + 180)]
    xb = -420.0
    palette = [(112, 104, 120), (96, 108, 124), (130, 112, 96), (104, 116, 104), (124, 100, 104), (90, 96, 112)]
    while xb < 2200:
        wb = rb.randint(110, 210)
        if any(a < xb + wb and xb < b for a, b in skip):
            xb = min(b for a, b in skip if a < xb + wb and xb < b)
            continue
        zb0 = rb.choice((330, 360, 390))
        hb = rb.choice((330, 370, 410, 450))
        zb0 = MS.mundur(xb, xb + wb, zb0)          # jangan menembus blok depan yang lebih dalam
        rf = rb.choice(("dak", "dak", "pelana_x", "pelana_z"))
        MS.blok(xb, xb + wb, zb0, zb0 + 140, 0, hb, rb.choice(palette), 500 + int(xb), sides=(True, True), back=False,
                roof=rf, rh=rb.randint(40, 64), eave=12, roof_col=rb.choice([(130, 66, 50, 255), (100, 60, 52, 255), (84, 84, 96, 255)]),
                lit=.3, extras=rb.choice([("toren",), ("antena",), ("toren", "antena"), ()]))
        xb += wb

    # ---------- trotoar utama, kanstin, jalan
    sw = sidewalk_tex(-400, sl0, CURB, 260, fronts, 1)
    B.floor(sw, -400, CURB, 0, wet=.22)
    sw2 = sidewalk_tex(sr1, 2600, CURB, 260, fronts, 2)
    B.floor(sw2, sr1, CURB, 0, wet=.22)
    B.front(curb_tex(tx(r0 + 400)), -400, ROAD, CURB)          # berhenti tepat di mulut persimpangan
    B.front(curb_tex(tx(2600 - r1)), r1, ROAD, CURB)

    def edge(A):
        """Baris texel 0 = z -50 (bawah kanstin), naik 1 unit per baris ke arah kamera."""
        r = random.Random(77)
        m0, m1 = int(r0 + 400) - 2, int(r1 + 400) + 2           # mulut persimpangan (texel x)
        bebas = lambda x0_, x1_: x1_ < m0 or x0_ > m1
        for x in range(0, A.w, 60):
            A.rect([x, A.h - 22, x + 34, A.h - 20], (190, 188, 180, 255))
        for x in range(0, A.w, 70):                                       # marka tengah putus-putus
            A.rect([x, 128, x + 36, 131], (200, 198, 186, 255))
            A.grain((x, 128, x + 36, 131), .25, x)
        A.rect([0, 0, m0, 9], (30, 30, 38, 255))                         # bayangan + air di kaki kanstin
        A.rect([m1, 0, A.w, 9], (30, 30, 38, 255))
        A.rect([0, 17, m0, 19], (176, 174, 166, 255))                    # marka tepi putih (terputus di persimpangan)
        A.rect([m1, 17, A.w, 19], (176, 174, 166, 255))
        for x in range(0, A.w, 7):
            if r.random() < .35 and bebas(x, x + 6):
                A.rect([x, 17, x + r.randint(2, 6), 19], (120, 120, 120, 255))
        for x in range(30, A.w, 190):                                     # kisi saluran air
            if not bebas(x, x + 34):
                continue
            A.rect([x, 1, x + 34, 8], (26, 26, 30, 255))
            for k in range(x + 2, x + 34, 4):
                A.line([(k, 2), (k, 7)], (92, 92, 96, 255))
        for x in range(140, A.w, 520):                                    # tutup gorong-gorong
            cy = 70 + r.randint(-6, 6)
            A.ell([x, cy - 9, x + 42, cy + 9], (70, 68, 72, 255))
            A.ell([x + 3, cy - 7, x + 39, cy + 7], (52, 50, 56, 255))
            for k in range(x + 8, x + 36, 5):
                A.line([(k, cy - 5), (k, cy + 5)], (84, 82, 86, 255))
        for y0 in (38, 96):                                               # jejak ban mengilap
            A.rect([0, y0, A.w, y0 + 14], (36, 36, 46, 255))
            A.grain((0, y0, A.w, y0 + 14), .08, y0)
        for _ in range(A.w // 14):                                        # daun, plastik, puntung dekat kanstin
            x, y = r.randrange(A.w), r.randrange(1, 30)
            if not bebas(x, x + 3):
                continue
            c = r.choice([(120, 96, 50), (150, 110, 56), (90, 110, 60), (200, 200, 196), (190, 60, 50)])
            A.rect([x, y, x + r.randint(1, 3), y + 1], c + (255,))
    B.floor(asphalt_tex(3000, 250, 7, edge), -400, -300, ROAD, wet=.32)

    # ---------- tiang listrik + kabel + lampu jalan
    poles = [(-40, -42), (sl0 - 20, -42), (r1 + 12, -42), (x0 - 10, -42), (2060, -42)]
    tops = []
    for k, (px, pz) in enumerate(poles):
        B.front(tiang_tex(), px, 0, pz)
        B.side(tiang_tex(), px + 7 * TX, pz, 0, +1)
        B.side(tiang_tex(), px, pz, 0, -1)
        for y in (262, 248):
            B.front(palang(), px - 26, y, pz - 2)
        if k % 2 == 0:
            B.front(kabel_coil(), px - 14, 170, pz - 3)
        tops.append((px + 5, pz))
        lh = lamp_head()                                    # lengan lampu ke arah jalan
        S.add(lh, (px - 10, 236, pz - 40), (lh.w * 1.4, 0, 0), (0, 0, 36), two=True)
        B.light(P(px + 2, 228, pz - 30), (255, 220, 160), 330, 1.6, .01)
        B.S.cable(P(px + 5, 240, pz), P(px + 2, 236, pz - 36), 1, (40, 42, 50), 2)
    for k in range(len(tops) - 1):
        (ax, az), (bx, bz) = tops[k], tops[k + 1]
        for j, (dy, dx) in enumerate(((264, -22), (264, 20), (250, -20), (250, 18), (226, 0), (210, 4))):
            B.S.cable(P(ax + dx, dy, az), P(bx + dx, dy + (j % 2) * 2, bz), 8 + j * 3 + (bx - ax) * .012)
    for a in B.attach:                                      # sambungan rumah
        best = min(tops, key=lambda t: abs(t[0] - a[0]))
        B.S.cable(P(best[0], 246, best[1]), a, 6)
        B.S.cable(P(best[0] + 4, 226, best[1]), a + P(8, -10, 0), 9)
    for zz in (380, 760, 1150):                             # tiang di jalan samping
        for xs, f in ((sl0 + 6, +1), (sr1 - 12, -1)):
            if (zz // 380 + (f > 0)) % 2:
                continue
            B.front(tiang_tex(), xs, 0, zz)
            B.light(P(xs, 228, zz), (255, 210, 150), 260, 1.4)
            S.add(lamp_head(), (xs - 12, 236, zz - 10), (24, 0, 0), (0, 0, 20), two=True)
    a_, b_ = sl0 + 10, sr1 - 8
    B.S.cable(P(sl0 - 15, 262, -42), P(a_, 252, 760), 30)
    B.S.cable(P(sl0 - 15, 250, -42), P(a_, 240, 760), 40)
    B.S.cable(P(r1 + 17, 262, -42), P(b_, 252, 380), 22)
    B.S.cable(P(r1 + 17, 248, -42), P(b_, 238, 380), 28)
    B.S.cable(P(b_, 252, 380), P(b_, 252, 1150), 50)
    B.S.cable(P(a_, 252, 760), P(b_, 252, 1150), 40)
    B.S.cable(P(a_, 240, 760), P(b_, 240, 380), 34)
    for zz in (160, 360, 560, 780):                         # kabel melintang gang
        B.S.cable(P(g0, 210 + (zz % 3) * 10, zz), P(g1, 200, zz + 30), 8)
    B.S.cable(P(tops[1][0], 262, -42), P(g0 + 40, 230, 300), 14)
    B.S.cable(P(tops[1][0], 248, -42), P(g1, 210, 500), 20)

    # ---------- props trotoar (depan karakter)
    # props diletakkan di belakang jalur MC (z > 0) agar MC tidak tertutup
    B.bill(T.tong(), 540, 0, 46, s=1.25)
    B.bill(T.sampah(), 510, 0, 40, s=1.25)
    B.bill(T.plang(["NGEBUT", "BENJOL"], (206, 170, 46, 255), (36, 28, 30, 255), 18), g1 + 22, 0, 40, s=1.25)
    B.bill(T.plang(["ES TEH", "3000"], (164, 124, 82, 255), (250, 240, 214, 255), 10), 372, 0, 42, s=1.25)
    B.bill(T.kardus(), 300, 0, 30, s=1.3)
    B.bill(T.galon(), 330, 0, 60, s=1.35)
    B.bill(MB.parkir(MB.VARIAN["scoopy_krem"]), 40, 0, 62, s=1.0)
    B.bill(T.pot(1), -80, 0, 70, s=1.35)
    B.bill(T.pot(2, True), 110, 0, 78, s=1.35)
    B.bill(T.sangkar(), -20, 130, 70, s=1.35, shadow=0)
    B.bill(T.kucing(), xr1 - 10, 0, 40, s=1.3)
    B.bill(T.plang(["JL. KENANGA"], (30, 110, 70, 255), (240, 240, 230, 255), 0), r1 + 20, 196, -44, s=1.25, shadow=0)
    B.bill(T.pot(3, True), x2 - 30, 0, 70, s=1.35)
    B.light(P(1000, 230, -20), (255, 200, 60), 90, .8, .5)       # lampu kuning berkedip di persimpangan
    # lampu jalan di seberang (di belakang kamera, tidak terlihat) menerangi aspal dekat kamera
    for k, lx in enumerate(range(-200, 2700, 460)):
        B.light(P(lx, 200, -330), (255, 214, 150) if k % 2 else (226, 236, 255), 260, .9)
    # properti di DEPAN jalur MC (z < 0): MC lewat di belakangnya, menambah lapisan kedalaman
    B.bill(T.pot(4, True), 60, 0, -30, s=1.35)
    B.bill(T.tong(), 172, 0, -26, s=1.25)
    B.bill(T.sampah(), 196, 0, -34, s=1.25)
    B.bill(KD.kursi_tumpuk(), 690, 0, -30, s=1.3)
    B.bill(MB.parkir(MB.VARIAN["maxi_abu"]), 760, 0, -40, s=1.0)
    B.bill(KD.ember_sapu(), 1205, 0, -26, s=1.3)
    B.bill(T.galon(), 1560, 0, -28, s=1.35)
    B.bill(T.pot(5, True), 1840, 0, -30, s=1.35)
    salah = MS.periksa_tumpang()
    if salah:
        raise SystemExit("Gang Melati: tata letak melanggar aturan tumpang-tindih:\n  " + "\n  ".join(salah))
    return B, dict(gang=(g0, g1), simpang=(r0, r1), simpang_dinding=(sl0, sr1), warkop=(sr1, xg1), pos_ronda=(px0, pz0), apotek=(xg1, xh1), uap_bakso=uap_bakso,
                   tree=tr_x, end=x2)
