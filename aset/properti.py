"""Properti jalan baru, digambar dengan Art seperti tekstur.py (tampak depan, warna + peta emisi + lampu, outline).

Dipasang di kota.py sebagai billboard: B.bill(prop, cx, y0, z, s=1.3 .. 1.5), sama seperti T.gerobak(), T.pot().
"""
import math
import random


import tekstur as T
from tekstur import Art, mul

KAYU = (130, 88, 56, 255)
KAYU_TUA = (96, 64, 42, 255)
BESI = (150, 154, 164, 255)


def gerobak_nasgor():
    """Gerobak nasi goreng: kompor + wajan berapi, etalase kaca berisi telur & sayur, atap seng, lampu bohlam."""
    A = Art(110, 98)
    body = (170, 56, 40, 255)
    A.rect([6, 4, 92, 12], (40, 40, 46, 255), 30)
    A.text(49, 3, "NASGOR PAK MAN", (250, 210, 90, 255), g=150)
    for x in (10, 86):
        A.rect([x, 13, x + 2, 54], KAYU)
    A.rect([12, 26, 54, 54], (196, 210, 200, 255), 70)                         # etalase
    A.line([(16, 28), (30, 52)], (236, 246, 246, 255), 2, 90)
    for x, y in ((18, 49), (25, 49), (32, 49), (22, 44), (29, 44)):         # telur
        A.ell([x - 3, y - 3, x + 3, y + 3], (236, 226, 200, 255), 50)
    for x in range(36, 52, 4):                                                # kol & sawi
        A.ell([x - 2, 44, x + 3, 52], (110, 170, 80, 255), 40)
    A.rect([12, 39, 54, 40], KAYU_TUA)
    for x in range(15, 52, 6):                                                # botol kecap/saus
        A.rect([x, 31, x + 3, 38], [(60, 30, 26), (200, 60, 40), (230, 200, 120)][x % 3] + (255,), 40)
    # kompor + wajan
    A.rect([60, 46, 86, 54], (60, 60, 68, 255))
    A.poly([(62, 46), (66, 38), (72, 42), (76, 34), (80, 41), (84, 46)], (255, 150, 50, 255), 255)   # api
    A.poly([(66, 46), (70, 41), (74, 44), (77, 39), (81, 46)], (255, 230, 140, 255), 255)
    A.d.chord([56, 30, 90, 46], 0, 180, fill=(40, 40, 46, 255))               # wajan
    A.line([(56, 37), (90, 37)], (70, 70, 78, 255))
    A.line([(88, 36), (100, 30)], KAYU_TUA, 2)
    A.light(73, 42, 40, 30, (255, 150, 70), 1.2)
    A.ell([70, 16, 76, 22], (255, 228, 160, 255), 255)
    A.light(73, 24, 60, 50, (255, 192, 108), 1.0)
    A.rect([4, 54, 94, 80], body)
    A.rect([4, 54, 94, 57], mul(body, 1.35))
    A.rect([12, 61, 86, 74], (240, 226, 190, 255), 30)
    A.text(49, 61, "NASI - MIE", (150, 34, 30, 255), g=30)
    A.grain((4, 58, 95, 81), .08, 3)
    T.wheel(A, 22, 85, 11)
    T.wheel(A, 76, 85, 11)
    A.line([(94, 62), (108, 52)], KAYU, 3)
    A.line([(92, 80), (94, 96)], KAYU_TUA, 3)
    return A.outline()


def angkringan():
    """Angkringan: gerobak kayu beratap terpal biru, tiga ceret di anglo, nasi kucing, sentir, bangku panjang."""
    A = Art(112, 92)
    tp = (44, 92, 160, 255)
    A.poly([(2, 12), (110, 12), (104, 2), (8, 2)], tp)                          # terpal
    A.line([(8, 3), (104, 3)], mul(tp, 1.4))
    for x in range(2, 110, 12):
        A.d.pieslice([x, 8, x + 12, 16], 0, 180, fill=(210, 120, 40, 255))   # rumbai oranye
    for x in (6, 104):
        A.rect([x, 12, x + 2, 66], KAYU_TUA)
    A.ell([30, 18, 36, 24], (255, 214, 140, 255), 255)                       # sentir
    A.line([(33, 13), (33, 18)], (40, 34, 30, 255))
    A.light(33, 26, 60, 46, (255, 190, 110), 1.1)
    A.rect([4, 44, 108, 47], KAYU)                                            # meja
    r = random.Random(4)
    for i in range(12):                                                       # nasi kucing (bungkus daun & kertas)
        x = 10 + i * 5
        A.rect([x, 39 - (i % 2) * 3, x + 4, 43 - (i % 2) * 3], r.choice([(90, 130, 70), (210, 190, 150)]) + (255,), 30)
    for i in range(5):                                                        # gorengan & sate
        x = 72 + i * 4
        A.ell([x, 39, x + 4, 43], (196, 132, 60, 255), 40)
    A.line([(70, 36), (74, 43)], (150, 104, 60, 255))
    A.line([(73, 35), (77, 43)], (150, 104, 60, 255))
    A.rect([86, 34, 102, 44], (60, 52, 50, 255))                              # anglo
    A.rect([88, 34, 100, 36], (255, 140, 50, 255), 230)
    for k, x in enumerate((86, 92, 98)):                                      # ceret
        A.d.chord([x - 1, 24, x + 6, 34], 180, 360, fill=(190, 186, 176, 255))
        A.rect([x - 1, 29, x + 6, 34], (176, 172, 162, 255))
        A.line([(x + 6, 31), (x + 9, 27)], (190, 186, 176, 255))
    A.light(94, 36, 30, 20, (255, 130, 60), .9)
    for x in range(40, 60, 5):                                                # gelas teh
        A.rect([x, 38, x + 3, 43], (226, 210, 170, 255), 30)
        A.rect([x, 40, x + 3, 43], (150, 80, 30, 255), 30)
    A.rect([4, 47, 108, 72], KAYU)
    for x in range(8, 108, 10):
        A.line([(x, 48), (x, 71)], KAYU_TUA)
    A.grain((4, 47, 109, 73), .1, 6)
    T.wheel(A, 18, 76, 10)
    T.wheel(A, 94, 76, 10)
    A.rect([14, 82, 98, 85], KAYU)                                            # bangku panjang
    for x in (18, 94):
        A.line([(x, 85), (x, 91)], KAYU_TUA, 2)
    return A.outline()


def etalase_rokok():
    """Etalase kaca rokok & permen beroda, lampu neon, papan 'ROKOK - PULSA'."""
    A = Art(46, 72)
    A.rect([2, 0, 43, 9], (200, 46, 40, 255), 60)
    A.text(23, 0, "ROKOK", (250, 240, 220, 255), g=160)
    A.rect([2, 10, 43, 52], (168, 172, 180, 255))
    A.rect([4, 12, 41, 50], (70, 82, 100, 255), 50)
    A.rect([5, 12, 40, 13], (230, 250, 255, 255), 255)                         # neon
    cols = [(200, 50, 50), (230, 190, 60), (60, 110, 190), (230, 228, 220), (70, 150, 80)]
    for row, y in enumerate((16, 26, 36)):
        for i in range(8):
            A.rect([5 + i * 4 + 1, y, 5 + i * 4 + 3, y + 6], cols[(i * 3 + row) % 5] + (255,), 120)
        A.line([(4, y + 7), (41, y + 7)], (150, 154, 160, 255))
    for i in range(4):                                                        # toples permen di atas
        A.rect([6 + i * 9, 44, 12 + i * 9, 50], (190, 214, 220, 255), 90)
        A.ell([7 + i * 9, 46, 11 + i * 9, 50], cols[i] + (255,), 90)
    A.line([(6, 14), (16, 48)], (220, 240, 250, 255), g=150)
    A.rect([2, 52, 43, 66], (150, 154, 162, 255))
    A.line([(2, 52), (43, 52)], (196, 200, 208, 255))
    A.rect([6, 56, 39, 62], (120, 124, 132, 255))
    for x in (6, 38):
        A.ell([x - 2, 66, x + 3, 71], (40, 40, 48, 255))
    A.light(23, 30, 30, 30, (220, 240, 255), .7)
    return A.outline()


def meja_kursi_plastik():
    """Meja plastik putih + bangku plastik pendek merah bertumpuk & biru (warung tenda)."""
    A = Art(76, 40)
    meja = (230, 226, 216, 255)
    A.rect([20, 10, 56, 13], meja)
    A.line([(20, 10), (56, 10)], (250, 248, 240, 255))
    for x0, x1 in ((23, 21), (53, 55)):
        A.line([(x0, 14), (x1, 39)], mul(meja, .8), 2)
    A.rect([28, 4, 31, 9], (200, 120, 60, 255))                               # botol kecap
    A.rect([29, 2, 30, 4], (40, 30, 26, 255))
    A.rect([36, 6, 40, 9], (200, 210, 220, 255))                              # gelas
    A.rect([44, 7, 50, 9], (236, 232, 222, 255))                              # piring
    for x, c, n in ((2, (200, 50, 46), 3), (60, (54, 110, 180), 1)):
        for k in range(n):
            y = 20 - k * 3
            A.d.rounded_rectangle([x, y, x + 14, y + 3], 1, fill=mul(c, 1 - k * .07))
        A.line([(x + 2, 24), (x, 39)], mul(c, .75), 2)
        A.line([(x + 12, 24), (x + 14, 39)], mul(c, .75), 2)
        A.line([(x + 2, 31), (x + 12, 31)], mul(c, .6))
    return A.outline()


def bangku_kayu():
    A = Art(64, 36)
    k = (146, 100, 62, 255)
    A.rect([2, 2, 62, 8], k)
    A.line([(2, 5), (62, 5)], mul(k, .75))
    A.rect([2, 16, 62, 20], mul(k, 1.12))
    A.line([(2, 16), (62, 16)], mul(k, 1.3))
    for x in (6, 56):
        A.rect([x, 2, x + 2, 35], KAYU_TUA)
    A.line([(8, 27), (56, 27)], KAYU_TUA)
    A.grain((2, 2, 63, 21), .12, 9)
    return A.outline()


def tempat_sampah_pilah():
    """Tiga tong sampah terpilah (organik, anorganik, B3) pada rangka besi."""
    A = Art(66, 48)
    for x in (1, 63):
        A.rect([x, 6, x + 1, 47], BESI)
    A.line([(1, 8), (64, 8)], BESI, 2)
    for i, c in enumerate(((60, 140, 70), (220, 180, 50), (190, 60, 50))):
        x = 4 + i * 20
        A.d.rounded_rectangle([x, 10, x + 17, 38], 3, fill=c + (255,))
        A.rect([x, 10, x + 17, 12], mul(c, 1.3))
        A.rect([x + 4, 14, x + 13, 16], (30, 28, 34, 255))
        A.rect([x + 4, 22, x + 13, 30], (236, 234, 226, 255))
        A.line([(x + 6, 25), (x + 11, 25)], mul(c, .7))
        A.side((x, 10, x + 18, 39), 1.1, .75)
    return A.outline()


def tong_drum():
    """Drum biru bekas dijadikan tong sampah, tutup miring, kantong menyembul."""
    A = Art(32, 44)
    b = (44, 84, 150, 255)
    A.poly([(3, 12), (29, 12), (28, 43), (4, 43)], b)
    A.side((3, 12, 30, 44), .7, 1.25)
    for y in (22, 33):
        A.line([(3, y), (29, y)], mul(b, .65), 2)
    A.ell([4, 7, 18, 15], (34, 32, 40, 255))
    A.poly([(6, 9), (12, 3), (16, 6), (14, 11)], (40, 40, 48, 255))            # kantong plastik
    A.poly([(14, 10), (30, 2), (31, 5), (16, 13)], mul(b, 1.2))                # tutup terbuka
    return A.outline()


def rak_galon():
    """Rak besi agen air & gas: galon biru dua tingkat + tabung gas melon."""
    A = Art(92, 62)
    rak = (60, 64, 72, 255)
    for y in (1, 30, 59):
        A.rect([0, y, 66, y + 1], rak)
    for x in (0, 65):
        A.rect([x, 1, x + 1, 61], rak)
    for lv, y0 in enumerate((3, 32)):
        for i in range(4):
            x = 3 + i * 16
            A.d.rounded_rectangle([x, y0 + 4, x + 13, y0 + 26], 4, fill=(74, 144, 198, 255))
            A.rect([x + 4, y0, x + 9, y0 + 4], (40, 90, 170, 255))
            for yy in (y0 + 11, y0 + 19):
                A.line([(x + 1, yy), (x + 12, yy)], (130, 196, 232, 255))
            A.line([(x + 2, y0 + 7), (x + 2, y0 + 24)], (170, 220, 246, 255))
    for x in (68, 80):                                                        # elpiji 3 kg
        A.d.rounded_rectangle([x, 40, x + 11, 61], 5, fill=(84, 156, 82, 255))
        A.rect([x + 3, 36, x + 8, 40], (60, 112, 62, 255))
        A.line([(x + 2, 44), (x + 2, 58)], (120, 190, 110, 255))
    return A.outline()


def krat_botol():
    A = Art(42, 34)
    for x, y, c in ((0, 18, (200, 50, 50)), (20, 18, (230, 186, 56)), (8, 3, (200, 50, 50))):
        A.rect([x, y, x + 20, y + 15], c + (255,))
        A.rect([x, y, x + 20, y + 2], mul(c, 1.3))
        A.rect([x + 5, y + 6, x + 15, y + 9], (40, 34, 40, 255))
        A.line([(x + 20, y + 2), (x + 20, y + 15)], mul(c, .65))
    for i, x in enumerate(range(10, 28, 5)):                                  # botol menyembul
        c = (70, 110, 60, 255) if i % 2 else (110, 70, 40, 255)
        A.rect([x, 0, x + 2, 4], c)
        A.line([(x, 0), (x, 3)], mul(c, 1.6))
    return A.outline()


def pot_lidah_mertua():
    A = Art(30, 52)
    r = random.Random(3)
    for i in range(8):                                                        # daun tegak bergaris kuning
        x = 6 + i * 2.4
        top = r.randint(2, 14)
        lean = r.choice([-3, -1, 1, 3])
        c = (58, 110, 58, 255) if i % 2 else (78, 130, 66, 255)
        A.poly([(x - 1.5, 32), (x + lean, top), (x + 2, 32)], c)
        A.line([(x + 1.5, 31), (x + lean + .5, top + 3)], (196, 190, 90, 255))
    A.rect([4, 31, 26, 51], (146, 146, 142, 255))
    A.rect([3, 30, 27, 33], (170, 170, 166, 255))
    A.side((4, 33, 27, 52), 1.15, .7)
    return A.outline()


def pot_bunga_kertas():
    A = Art(38, 50)
    T.foliage(A, 19, 18, 15, 13, 80, 7, False)
    r = random.Random(8)
    for _ in range(26):                                                       # bunga kertas magenta
        x, y = 19 + r.uniform(-14, 14), 18 + r.uniform(-12, 10)
        A.rect([int(x), int(y), int(x) + 1, int(y) + 1], (214, 60, 130, 255))
        if r.random() < .4:
            A.rect([int(x), int(y), int(x), int(y)], (250, 170, 200, 255))
    A.poly([(9, 34), (29, 34), (26, 49), (12, 49)], (170, 92, 62, 255))
    A.rect([8, 32, 30, 35], (196, 112, 76, 255))
    A.line([(12, 38), (14, 47)], (204, 128, 92, 255))
    return A.outline()


def sepeda_onthel():
    """Sepeda onthel hitam diparkir, keranjang rotan di depan, boncengan besi."""
    A = Art(76, 50)
    rg = (30, 34, 40, 255)
    for cx in (16, 60):
        A.ell([cx - 15, 20, cx + 15, 49], (24, 22, 28, 255))
        A.ell([cx - 13, 22, cx + 13, 47], (0, 0, 0, 0))
        A.d.ellipse([cx - 13, 22, cx + 13, 47], outline=(168, 172, 184, 255))
        for k in range(8):
            a = k * math.pi / 8
            A.line([(cx - math.cos(a) * 12, 34.5 - math.sin(a) * 12), (cx + math.cos(a) * 12, 34.5 + math.sin(a) * 12)],
                   (130, 134, 146, 255))
        A.ell([cx - 2, 33, cx + 2, 37], (200, 202, 210, 255))
    pts = dict(bb=(16, 34), pd=(36, 36), sd=(30, 14), hd=(54, 12), fd=(60, 34))
    for a, b in (("bb", "pd"), ("pd", "sd"), ("sd", "hd"), ("pd", "hd"), ("bb", "sd")):
        A.line([pts[a], pts[b]], rg, 2)
    A.line([(60, 34), (55, 8)], rg, 2)
    A.line([(50, 7), (58, 7)], (168, 172, 184, 255), 2)                         # setang
    A.d.rounded_rectangle([24, 10, 34, 13], 2, fill=(90, 60, 40, 255))           # sadel
    A.rect([6, 18, 24, 20], (168, 172, 184, 255))                                # boncengan
    A.d.rounded_rectangle([58, 8, 72, 18], 2, fill=(170, 130, 80, 255))         # keranjang
    for x in range(60, 72, 3):
        A.line([(x, 9), (x, 17)], (130, 96, 56, 255))
    A.ell([33, 33, 39, 39], (168, 172, 184, 255))                                # gir
    A.line([(36, 36), (34, 44)], rg)
    A.line([(34, 36), (40, 48)], rg)                                             # standar
    return A.outline()


def payung_tenda():
    """Payung tenda pedagang bergaris merah-putih, tiang di pemberat beton."""
    A = Art(92, 100)
    for i in range(8):
        x0 = 2 + i * 11
        c = (200, 60, 50, 255) if i % 2 else (236, 230, 214, 255)
        A.poly([(46, 2), (x0, 30), (x0 + 11, 30)], c)
    A.line([(2, 30), (90, 30)], (150, 46, 40, 255))
    for i in range(8):
        A.d.pieslice([2 + i * 11, 26, 13 + i * 11, 36], 0, 180, fill=(200, 60, 50, 255) if i % 2 else (220, 214, 198, 255))
    A.ao((2, 2, 91, 31), 1.15, .75)
    A.rect([45, 30, 47, 92], (150, 150, 156, 255))
    A.rect([38, 90, 54, 99], (130, 126, 120, 255))
    A.line([(38, 90), (54, 90)], (160, 156, 150, 255))
    A.ell([44, 0, 48, 4], (150, 150, 156, 255))
    return A.outline()


def kerucut_rambu():
    """Dua kerucut lalu lintas + papan lipat kuning 'HATI-HATI'."""
    A = Art(66, 34)
    for x in (2, 22):
        A.rect([x, 30, x + 16, 33], (30, 28, 34, 255))
        A.poly([(x + 3, 30), (x + 7, 2), (x + 9, 2), (x + 13, 30)], (236, 110, 30, 255))
        A.poly([(x + 5, 18), (x + 11, 18), (x + 12, 24), (x + 4, 24)], (240, 240, 230, 255), 90)
        A.side((x + 3, 2, x + 14, 31), 1.2, .75)
    A.poly([(44, 33), (48, 4), (60, 4), (64, 33)], (240, 200, 40, 255))
    A.poly([(48, 4), (60, 4), (61, 9), (47, 9)], (30, 28, 34, 255))
    A.text(54, 13, "!", (30, 28, 34, 255))
    A.line([(46, 26), (62, 26)], (30, 28, 34, 255))
    return A.outline()


def ember_jerigen():
    A = Art(48, 34)
    A.poly([(1, 10), (19, 10), (17, 33), (3, 33)], (60, 120, 190, 255))
    A.ell([1, 7, 19, 13], (80, 110, 140, 255))
    A.d.arc([2, 0, 18, 16], 180, 360, fill=(40, 40, 50, 255))
    A.poly([(18, 20), (30, 20), (29, 33), (19, 33)], (220, 80, 60, 255))
    A.rect([31, 6, 46, 33], (230, 226, 200, 255))
    A.rect([38, 2, 42, 6], (60, 60, 70, 255))
    A.rect([32, 6, 37, 10], (230, 226, 200, 255))
    A.side((31, 6, 47, 34), 1.1, .75)
    return A.outline()


def gerobak_sayur():
    """Gerobak sayur keliling yang ditutup terpal biru untuk malam."""
    A = Art(86, 50)
    A.d.chord([4, 2, 66, 30], 180, 360, fill=(60, 110, 170, 255))
    A.rect([4, 16, 66, 22], (60, 110, 170, 255))
    A.line([(10, 6), (60, 8)], (110, 160, 210, 255))
    for x in (12, 34, 56):
        A.line([(x, 4), (x, 22)], (200, 190, 160, 255))
    A.rect([2, 22, 68, 38], (150, 110, 70, 255))
    for x in range(6, 68, 8):
        A.line([(x, 23), (x, 37)], (110, 80, 50, 255))
    T.wheel(A, 16, 39, 10)
    T.wheel(A, 54, 39, 10)
    A.line([(68, 26), (84, 20)], KAYU_TUA, 3)
    A.line([(66, 38), (68, 49)], KAYU_TUA, 2)
    return A.outline()


PROPS = dict(gerobak_nasgor=gerobak_nasgor, angkringan=angkringan, etalase_rokok=etalase_rokok,
             meja_kursi_plastik=meja_kursi_plastik, bangku_kayu=bangku_kayu, tempat_sampah_pilah=tempat_sampah_pilah,
             tong_drum=tong_drum, rak_galon=rak_galon, krat_botol=krat_botol, pot_lidah_mertua=pot_lidah_mertua,
             pot_bunga_kertas=pot_bunga_kertas, sepeda_onthel=sepeda_onthel, payung_tenda=payung_tenda,
             kerucut_rambu=kerucut_rambu, ember_jerigen=ember_jerigen, gerobak_sayur=gerobak_sayur)
