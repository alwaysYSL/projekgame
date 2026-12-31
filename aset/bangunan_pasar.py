"""Fasad bangunan baru untuk lokasi kedua (jalan pertokoan / pasar malam), gaya sama dengan kota.py.

Setiap fungsi mengembalikan dict:
  depan  : Art fasad (texel = 1.3 unit dunia, seperti kota.TX), bagian berlubang = bukaan toko
  dalam  : Art dinding belakang interior (dipasang mundur di belakang lubang), atau None
  lubang : kotak bukaan (x0, y0, x1, y1) dalam texel fasad, tempat interior terlihat
  atap   : jenis atap untuk Massa.blok ('dak' / 'pelana_x' / None)
Dipakai oleh kota.py lewat Builder.front + Builder.recess saat integrasi.
"""
import random

from PIL import ImageDraw


import kota as K
import tekstur as T
from tekstur import Art, mul

wall, window, door, rolling, ac, pipe, meter, hole, parapet = (K.wall, K.window, K.door, K.rolling, K.ac, K.pipe,
                                                               K.meter, K.hole, K.parapet)


def _papan_led(A, box, bg, judul, sub, fg, led=(255, 70, 60, 255), font=None):
    """Papan nama dengan bingkai lampu LED berjalan (titik-titik menyala)."""
    x0, y0, x1, y1 = box
    T.signboard(A, box, bg, [(judul, 1, fg, font or T.FX), (sub, 19, fg, T.F)])
    for x in range(x0 + 1, x1, 4):
        A.rect([x, y0 - 2, x + 1, y0 - 1], led, 255)
        A.rect([x, y1 + 1, x + 1, y1 + 2], led, 255)
    for y in range(y0 + 1, y1, 4):
        A.rect([x0 - 2, y, x0 - 1, y + 1], led, 255)
        A.rect([x1 + 1, y, x1 + 2, y + 1], led, 255)


def _tralis(A, x0, y0, x1, y1, c=(44, 48, 56, 255)):
    for x in range(x0, x1 + 1, 6):
        A.line([(x, y0), (x, y1)], c)
    A.line([(x0, y0), (x1, y0)], mul(c, 1.3), 2)
    A.line([(x0, y1), (x1, y1)], mul(c, 1.3), 2)


def _hp(A, x, y, c):
    A.rect([x, y, x + 5, y + 9], (30, 30, 36, 255), 60)
    A.rect([x + 1, y + 1, x + 4, y + 7], c, 200)


# ---------------------------------------------------------------- 1. ruko konter HP
def ruko_konter():
    w, h = 196, 214
    c = (160, 162, 170, 255)
    A = wall(w, h, c, 101)
    parapet(A, w, c)
    window(A, 18, 30, 56, 40, True, frame=(90, 96, 106), curtain=(80, 120, 160, 255), bars=False, seed=7)
    ac(A, 90, 36)
    window(A, 126, 30, 52, 40, False, frame=(90, 96, 106), curtain=(160, 90, 90, 255), bars=False, seed=8)
    A.rect([0, 82, w - 1, 88], (120, 122, 130, 255))
    A.ao((0, 88, w, 100), .5, 1)
    _papan_led(A, [10, 94, 186, 122], (30, 70, 160, 255), "JAYA CELL", "PULSA - KUOTA - SERVIS HP",
               (250, 240, 120, 255), led=(255, 220, 80, 255))
    lub = (10, 136, 140, 213)
    hole(A, list(lub))
    rolling(A, 146, 130, 44, 83, (120, 124, 134, 255), open_h=0)
    for i, col in enumerate(((220, 50, 50), (240, 200, 40), (60, 110, 200), (40, 160, 90))):   # spanduk provider
        A.rect([150, 140 + i * 16, 186, 152 + i * 16], col + (255,), 60)
        A.rect([154, 144 + i * 16, 182, 147 + i * 16], (250, 250, 240, 255), 60)
    pipe(A, 192, 8, 213)
    # interior: dinding poster + etalase kaca HP menyala
    D = Art(130, 77)
    D.rect([0, 0, 130, 77], (230, 232, 236, 255), 120)
    r = random.Random(3)
    for x in range(4, 126, 16):
        D.rect([x, 6, x + 12, 22], r.choice([(220, 60, 60), (60, 110, 200), (240, 200, 40), (40, 160, 90)]) + (255,), 140)
        D.rect([x + 2, 9, x + 10, 12], (250, 250, 250, 255), 160)
    for x in range(6, 124, 8):
        for y in (30, 42):
            D.rect([x, y, x + 5, y + 7], r.choice([(40, 40, 46), (200, 200, 200), (120, 60, 140)]) + (255,), 120)
    D.rect([0, 52, 130, 77], (70, 74, 86, 255), 40)                    # etalase
    D.rect([2, 54, 128, 66], (150, 210, 230, 255), 170)
    for x in range(6, 124, 9):
        _hp(D, x, 55, r.choice([(120, 200, 255, 255), (200, 255, 200, 255), (255, 220, 160, 255)]))
    D.line([(4, 55), (30, 65)], (240, 255, 255, 255), g=220)
    D.rect([50, 0, 80, 1], (255, 255, 255, 255), 255)
    return dict(depan=A, dalam=D, lubang=lub, atap="dak", nama="Ruko konter HP 'Jaya Cell'",
                balkon=(84, 0, 196))                 # (tinggi lantai balkon texel dari atas, x0, x1)


# ---------------------------------------------------------------- 2. laundry kiloan
def laundry():
    w, h = 168, 200
    c = (120, 180, 196, 255)
    A = wall(w, h, c, 102)
    parapet(A, w, c)
    window(A, 20, 28, 48, 40, True, curtain=(240, 240, 230, 255), seed=4)
    window(A, 100, 28, 48, 40, False, curtain=(240, 240, 230, 255), seed=5)
    A.rect([16, 72, 152, 72], (40, 40, 44, 255))                        # kawat jemuran (kain = quad terpisah)
    T.signboard(A, [8, 96, 160, 122], (250, 250, 246, 255),
                [("LAUNDRY KILOAN", 1, (30, 110, 170, 255), T.FB), ("CUCI - SETRIKA - 7rb/kg", 15, (40, 60, 80, 255), T.F)])
    # bukaan kaca besar: ruang dalam (mesin cuci) dipasang menjorok di belakangnya
    x0, y0, x1, y1 = 10, 134, 112, 199
    A.rect([x0 - 3, y0 - 3, x1 + 3, y1], (60, 66, 76, 255))
    lub = (x0, y0, x1, y1)
    hole(A, list(lub))
    D = Art(x1 - x0 + 1, y1 - y0 + 1)
    D.rect([0, 0, D.w, D.h], (150, 174, 184, 255), 100)
    for i in range(4):
        mx = 3 + i * 25
        D.rect([mx, 20, mx + 21, D.h - 1], (196, 196, 192, 255), 90)
        D.ell([mx + 3, 28, mx + 18, 43], (80, 90, 110, 255), 100)
        D.ell([mx + 5, 30, mx + 16, 41], (120, 170, 220, 255), 150)
        D.rect([mx + 3, 22, mx + 9, 24], (60, 60, 70, 255), 80)
    for i in range(6):
        D.rect([3 + i * 16, 4, 15 + i * 16, 15],
               random.Random(i).choice([(240, 180, 200), (180, 220, 240), (250, 240, 200)]) + (255,), 120)
    D.rect([30, 0, 70, 1], (255, 255, 255, 255), 255)
    door(A, 124, 132, 34, 68, (210, 220, 226, 255), "besi")
    A.rect([128, 140, 154, 170], (150, 174, 184, 255), 110)
    meter(A, 150, 104)
    return dict(depan=A, dalam=D, lubang=lub, atap="dak", nama="Laundry kiloan",
                jemuran=((24, (220, 80, 80)), (42, (240, 230, 220)), (60, (80, 120, 200)), (104, (240, 200, 60)),
                         (122, (230, 230, 230))), jemuran_y=72)


# ---------------------------------------------------------------- 3. rumah makan Minang (atap gonjong)
def rumah_makan():
    w, h = 214, 196
    top = 46                                                            # ruang ornamen gonjong di atas
    A = Art(w, h + top)
    c = (172, 152, 116, 255)
    body = wall(w, h, c, 103)
    parapet(body, w, mul(c, .9))
    A.paste(body, 0, top)
    gon = (130, 40, 36, 255)
    for cx, s in ((40, -1), (107, 0), (174, 1)):                       # tiga tanduk gonjong
        hh = 44 if s == 0 else 34
        A.poly([(cx - 34, top + 6), (cx + 34, top + 6), (cx + 14, top + 6 - hh * .55), (cx + 26 + s * 4, top + 6 - hh),
                (cx, top + 6 - hh * .45), (cx - 26 + s * 4, top + 6 - hh), (cx - 14, top + 6 - hh * .55)], gon)
        A.line([(cx - 26 + s * 4, top + 6 - hh), (cx - 14, top + 6 - hh * .55)], mul(gon, 1.4))
        A.line([(cx + 26 + s * 4, top + 6 - hh), (cx + 14, top + 6 - hh * .55)], mul(gon, 1.4))
        A.rect([cx - 34, top + 6, cx + 34, top + 12], (200, 160, 50, 255))
        for x in range(cx - 30, cx + 30, 6):                            # ukiran
            A.poly([(x, top + 7), (x + 3, top + 11), (x + 6, top + 7)], (120, 40, 34, 255))
    T.signboard(A, [10, top + 24, 204, top + 56], (170, 36, 30, 255),
                [("RM. MINANG RAYA", 1, (250, 220, 90, 255), T.FX), ("MASAKAN PADANG - BUKA SAMPAI MALAM", 20,
                                                                      (250, 240, 210, 255), T.F)])
    # etalase lauk bertumpuk
    ex0, ey0, ex1, ey1 = 12, top + 74, 104, top + 136
    A.rect([ex0 - 3, ey0 - 3, ex1 + 3, ey1 + 30], (120, 60, 40, 255))
    A.rect([ex0, ey0, ex1, ey1], (184, 162, 124, 255), 100)
    r = random.Random(11)
    lauk = [(150, 60, 30), (200, 120, 40), (230, 180, 60), (120, 40, 30), (80, 120, 50), (210, 90, 50)]
    for row, y in enumerate((ey1 - 8, ey1 - 20, ey1 - 32, ey1 - 44)):
        for k in range(5 - row):
            x = ex0 + 6 + row * 8 + k * 17
            A.ell([x, y, x + 14, y + 6], (214, 212, 206, 255), 110)
            A.ell([x + 2, y - 2, x + 12, y + 3], r.choice(lauk) + (255,), 100)
    A.line([(ex0 + 2, ey0 + 2), (ex0 + 30, ey1 - 2)], (240, 236, 226, 255), g=150)
    A.rect([ex0, ey1 + 4, ex1, ey1 + 26], (150, 80, 50, 255))
    T.poster(A, ex0 + 30, ey1 + 8, 21)
    lub = (114, top + 74, 204, h + top - 1)
    hole(A, list(lub))
    D = Art(90, h - 74)
    D.rect([0, 0, 90, D.h], (146, 124, 92, 255), 60)
    for x in (8, 50):                                                   # meja + kursi
        D.rect([x, D.h - 40, x + 32, D.h - 36], (130, 80, 50, 255), 60)
        D.rect([x + 2, D.h - 36, x + 4, D.h - 18], (100, 60, 40, 255), 40)
        D.rect([x + 28, D.h - 36, x + 30, D.h - 18], (100, 60, 40, 255), 40)
        D.ell([x + 6, D.h - 44, x + 14, D.h - 40], (240, 240, 236, 255), 120)
    D.rect([10, 10, 80, 40], (170, 150, 112, 255), 50)
    D.text(45, 18, "HALAL", (40, 120, 60, 255), T.FB, g=120)
    D.rect([30, 0, 60, 1], (255, 250, 230, 255), 255)
    return dict(depan=A, dalam=D, lubang=lub, atap="dak", nama="Rumah makan Minang (gonjong)",
                tenda=((170, 36, 30, 255), (236, 214, 170, 255)))


# ---------------------------------------------------------------- 4. pangkas rambut
def pangkas_rambut():
    w, h = 140, 168
    c = (60, 90, 140, 255)
    A = wall(w, h, c, 104, moss=True)
    parapet(A, w, c)
    T.signboard(A, [8, 16, 132, 44], (240, 236, 226, 255),
                [("PANGKAS RAMBUT", 1, (190, 40, 40, 255), T.FB), ("MAS UDIN - DEWASA 15rb", 16, (40, 50, 90, 255), T.F)])
    x0, y0, x1, y1 = 10, 58, 108, 151
    A.rect([x0 - 2, y0 - 2, x1 + 2, y1], (40, 40, 46, 255))
    lub = (x0, y0, x1, y1)
    hole(A, list(lub))
    D = Art(x1 - x0 + 1, y1 - y0 + 1)
    D.rect([0, 0, D.w, D.h], (236, 230, 210, 255), 120)
    D.rect([6, 6, D.w - 7, 46], (170, 200, 214, 255), 150)                       # cermin
    D.line([(10, 8), (30, 44)], (240, 250, 255, 255), g=200)
    for cx in (26, 70):                                                          # kursi cukur
        D.rect([cx - 9, 50, cx + 9, 70], (150, 30, 30, 255), 70)
        D.rect([cx - 11, 66, cx + 11, 72], (170, 40, 40, 255), 70)
        D.rect([cx - 2, 72, cx + 2, D.h - 4], (160, 160, 170, 255), 50)
        D.rect([cx - 8, D.h - 4, cx + 8, D.h - 1], (120, 120, 130, 255), 50)
    D.rect([40, 0, 58, 1], (255, 255, 255, 255), 255)
    door(A, 112, 112, 24, 56, (180, 190, 200, 255), "besi")
    return dict(depan=A, dalam=D, lubang=lub, atap="dak", nama="Pangkas rambut")


def tiang_barber():
    """Tiang lampu barber berputar (strip merah-putih-biru menyala), dipasang menonjol dari dinding."""
    A = Art(8, 56)
    for y in range(4, 52):
        k = (y // 3) % 3
        A.rect([1, y, 6, y], [(220, 40, 40), (240, 240, 240), (40, 80, 200)][k] + (255,), 200)
    A.rect([0, 0, 7, 4], (200, 200, 210, 255), 120)
    A.rect([0, 52, 7, 55], (200, 200, 210, 255), 120)
    return A


# ---------------------------------------------------------------- 5. rumah kampung berteras
def rumah_teras():
    w, h = 214, 132
    c = (226, 196, 150, 255)
    A = wall(w, h, c, 105)
    A.rect([0, 0, w - 1, 5], mul(c, .7))
    A.ao((0, 5, w, 20), .55, 1)
    window(A, 16, 30, 46, 46, True, frame=(120, 80, 50), curtain=(200, 80, 90, 255), seed=31)
    door(A, 84, 38, 44, 94, (120, 76, 50, 255))
    A.rect([100, 26, 112, 32], (220, 214, 200, 255))
    A.text(106, 24, "12", (40, 40, 60, 255))
    window(A, 150, 30, 46, 46, False, frame=(120, 80, 50), curtain=(90, 130, 90, 255), seed=32)
    A.rect([70, 22, 76, 28], (255, 232, 170, 255), 255)                       # lampu teras
    A.light(73, 30, 50, 40, (255, 200, 120), .9)
    # kalender & jam dinding, keset, sandal
    A.rect([134, 40, 144, 54], (240, 236, 226, 255))
    A.rect([134, 40, 144, 44], (200, 50, 50, 255))
    A.ell([66, 44, 76, 54], (240, 240, 230, 255))
    A.line([(71, 49), (71, 46)], (30, 30, 30, 255))
    A.rect([88, 128, 124, 131], (150, 60, 50, 255))
    for x in (132, 140, 150):
        A.rect([x, 128, x + 6, 130], (60, 90, 150, 255))
    T.bricks(A, [0, 104, 78, 131], (150, 110, 80, 255), 7)
    T.bricks(A, [136, 104, w - 1, 131], (150, 110, 80, 255), 8)
    meter(A, 198, 86)
    return dict(depan=A, dalam=None, lubang=None, atap="pelana_x", nama="Rumah kampung berteras")


# ---------------------------------------------------------------- 6. fotokopi & ATK
def fotokopi():
    w, h = 160, 190
    c = (196, 180, 96, 255)
    A = wall(w, h, c, 106)
    parapet(A, w, c)
    window(A, 20, 26, 40, 34, False, seed=41)
    window(A, 100, 26, 40, 34, True, curtain=(200, 200, 190, 255), seed=42)
    T.signboard(A, [6, 74, 154, 104], (200, 40, 40, 255),
                [("FOTOKOPI", 1, (255, 250, 230, 255), T.FX), ("ATK - JILID - PRINT - LAMINATING", 19,
                                                              (255, 240, 200, 255), T.F)])
    lub = (10, 120, 150, 189)
    rolling(A, 10, 116, 140, 74, (150, 150, 156, 255), open_h=48)
    D = Art(140, 48)
    D.rect([0, 0, 140, 48], (236, 236, 228, 255), 120)
    T.shelves(D, 80, 2, 138, 46, 51, 110)
    D.rect([8, 16, 52, 46], (200, 200, 196, 255), 80)                        # mesin fotokopi
    D.rect([10, 12, 50, 18], (160, 160, 160, 255), 80)
    D.rect([14, 22, 30, 26], (60, 200, 120, 255), 240)
    D.rect([36, 28, 50, 32], (120, 120, 120, 255), 70)
    D.rect([56, 26, 74, 46], (220, 220, 212, 255), 70)                       # tumpukan kertas
    for y in range(28, 46, 3):
        D.line([(56, y), (74, y)], (190, 190, 180, 255), g=60)
    D.rect([20, 0, 60, 1], (255, 255, 255, 255), 255)
    return dict(depan=A, dalam=D, lubang=(10, 142, 150, 189), atap="dak", nama="Fotokopi & ATK",
                tenda=((200, 40, 40, 255), (240, 236, 220, 255)))


# ---------------------------------------------------------------- 7. mushola kecil
def mushola():
    w, h = 190, 150
    top = 60
    A = Art(w, h + top)
    c = (196, 196, 190, 255)
    A.paste(wall(w, h, c, 107, moss=True), 0, top)
    hijau = (40, 120, 80, 255)
    A.d.pieslice([60, top - 50, 130, top + 20], 180, 360, fill=hijau)       # kubah
    A.poly([(95, top - 66), (91, top - 48), (99, top - 48)], hijau)
    A.ell([92, top - 72, 98, top - 66], (230, 200, 110, 255), 160)
    A.rect([60, top - 16, 130, top + 2], mul(hijau, .8))
    for x in range(64, 128, 8):
        A.rect([x, top - 12, x + 4, top - 2], (250, 240, 200, 255), 150)
    A.rect([0, top, w - 1, top + 8], hijau)
    T.signboard(A, [30, top + 16, 160, top + 38], hijau,
                [("MUSHOLA AL-IKHLAS", 4, (250, 240, 200, 255), T.FB)])
    for x in (18, 136):                                                       # jendela lengkung menyala
        A.d.pieslice([x, top + 50, x + 36, top + 86], 180, 360, fill=(250, 220, 150, 255))
        A.de.pieslice([x, top + 50, x + 36, top + 86], 180, 360, fill=170)
        A.rect([x, top + 68, x + 36, top + 104], (250, 220, 150, 255), 170)
        for xx in range(x + 6, x + 34, 7):
            A.line([(xx, top + 58), (xx, top + 104)], (40, 90, 60, 255))
    A.d.pieslice([70, top + 48, 120, top + 98], 180, 360, fill=(60, 50, 40, 255))   # pintu lengkung
    A.rect([70, top + 73, 120, h + top - 6], (60, 50, 40, 255))
    A.rect([74, top + 76, 94, h + top - 6], hijau)
    A.rect([96, top + 76, 116, h + top - 6], hijau)
    A.rect([0, h + top - 6, w - 1, h + top - 1], (180, 180, 172, 255))
    for i, x in enumerate(range(40, 70, 8)):                                  # sandal berjajar
        A.rect([x, h + top - 9, x + 5, h + top - 7], [(60, 90, 150), (40, 40, 44), (150, 60, 50), (200, 200, 190)][i] + (255,))
    A.rect([134, top + 112, 176, top + 116], (110, 80, 50, 255))             # rak sandal
    A.light(95, top + 60, 60, 50, (255, 210, 140), .8)
    return dict(depan=A, dalam=None, lubang=None, atap="dak", nama="Mushola kecil")


# ---------------------------------------------------------------- 8. toko kelontong
def kelontong():
    w, h = 186, 206
    c = (210, 110, 90, 255)
    A = wall(w, h, c, 108)
    parapet(A, w, c)
    window(A, 22, 28, 50, 40, True, curtain=(240, 200, 120, 255), seed=51)
    window(A, 114, 28, 50, 40, False, curtain=(120, 150, 100, 255), seed=52)
    T.signboard(A, [10, 80, 176, 106], (250, 236, 180, 255),
                [("TOKO BAROKAH", 1, (40, 90, 60, 255), T.FX), ("SEMBAKO - ROKOK - GAS - GALON", 18, (110, 40, 30, 255), T.F)])
    lub = (8, 132, 178, 205)
    hole(A, list(lub))
    A.rect([4, 128, 8, 205], mul(c, .8))
    A.rect([178, 128, 182, 205], mul(c, .8))
    D = Art(170, 74)
    D.rect([0, 0, 170, 74], (236, 214, 160, 255), 110)
    T.shelves(D, 4, 2, 120, 50, 61, 110)
    sa = K.saset()
    D.paste(sa, 4, 0)
    D.paste(sa, 64, 0)
    for i, x in enumerate((126, 142)):                                       # karung beras
        D.d.rounded_rectangle([x, 44, x + 14, 70], 3, fill=(236, 232, 214, 255))
        D.de.rounded_rectangle([x, 44, x + 14, 70], 3, fill=70)
        D.rect([x + 3, 52, x + 11, 58], (40, 120, 60, 255), 70)
    D.rect([0, 52, 120, 74], (140, 90, 56, 255), 40)                          # meja kasir/etalase
    D.rect([4, 55, 80, 66], (150, 200, 200, 255), 140)
    for x in range(8, 78, 7):
        D.rect([x, 58, x + 4, 64], random.Random(x).choice([(200, 60, 50), (60, 110, 180), (230, 190, 60)]) + (255,), 150)
    D.rect([60, 0, 100, 1], (255, 255, 240, 255), 255)
    return dict(depan=A, dalam=D, lubang=lub, atap="dak", nama="Toko kelontong 'Barokah'",
                tenda=((40, 110, 70, 255), (240, 236, 220, 255)))


def balkon_tex(w):
    """Pagar balkon besi (seperti kota.balkon, lebar bebas), dipasang menjorok ke depan fasad."""
    A = Art(w, 40)
    for x in range(2, w, 7):
        A.line([(x, 6), (x, 34)], (44, 48, 56, 255))
    A.line([(0, 6), (w, 6)], (70, 74, 84, 255), 2)
    A.rect([0, 34, w - 1, 39], (120, 122, 130, 255))
    for x in (8, w - 22):
        T.foliage(A, x + 8, 27, 9, 7, 30, x, True)
        A.rect([x + 2, 28, x + 14, 34], (160, 90, 62, 255))
    return A


# Kecerahan disamakan dengan Gang Melati (rata-rata luminans pratinjau sekitar 0,2): emisi ruang dalam dan fasad
# diredupkan, warna dinding yang sangat terang diturunkan sedikit.
EMISI_DALAM = .45
EMISI_DEPAN = .7


def _redup(fungsi):
    def f():
        d = fungsi()
        for kunci, k in (("dalam", EMISI_DALAM), ("depan", EMISI_DEPAN)):
            A = d.get(kunci)
            if A is not None:
                A.e = A.e.point(lambda v: int(v * k))
                A.de = ImageDraw.Draw(A.e)
        return d
    f.__name__ = fungsi.__name__
    return f


BANGUNAN = dict(ruko_konter=ruko_konter, laundry=laundry, rumah_makan=rumah_makan, pangkas_rambut=pangkas_rambut,
                rumah_teras=rumah_teras, fotokopi=fotokopi, mushola=mushola, kelontong=kelontong)
BANGUNAN = {k: _redup(v) for k, v in BANGUNAN.items()}
