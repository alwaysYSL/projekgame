"""Motor matic baru + pengendara, digambar dengan kode seperti kendaraan.py (Art: warna + peta emisi, outline).

Lima model: activa (bodi bulat, lampu di batok setang), scoopy (retro, lampu bulat di dek, jok cokelat),
listrik (sporty bersudut, sok belakang merah terlihat, motor di roda), beat (ramping), maxi (bongsor, kaca depan).

Arah (sama dengan kendaraan.py, arah kiri = cermin di Godot):
  samping        8 frame  menghadap kanan, roda berputar, pengendara bergetar naik-turun, bodi ikut suspensi
  depan          4 frame  menghadap kamera (getar)
  34             4 frame  depan-kanan, dipakai saat berbelok dari arah kamera ke samping
  34_belakang    4 frame  belakang-kanan, dipakai saat berbelok dari samping menjauhi kamera
  belakang       4 frame  membelakangi kamera
  parkir         1 frame  tanpa pengendara, standar samping
Ukuran frame: samping 92x86 (sama dengan motor lama), depan/belakang 48x88, 3/4 72x88. Telapak = baris paling bawah.
"""
import math
from dataclasses import dataclass, field

import tekstur as T
from tekstur import Art, mul

HITAM = (20, 18, 26, 255)
BAN = (28, 26, 34, 255)
BAN2 = (52, 50, 60, 255)
KROM = (168, 172, 184, 255)
GELAP = (44, 44, 54, 255)
MESIN = (80, 82, 92, 255)
LAMPU = (255, 244, 214, 255)
REM = (226, 44, 40, 255)
SEN = (240, 152, 40, 255)
KACA = (60, 76, 104, 255)

GETAR = [0, 1, 1, 0, 0, 1, 0, 0]          # pengendara (px) per frame jalan: getar mesin + jalan tidak rata
GETAR_BODI = [0, 0, 1, 0, 0, 0, 1, 0]     # bodi di atas suspensi


def c4(c):
    return tuple(c[:3]) + (255,)


@dataclass
class Pengendara:
    baju: tuple = (40, 62, 112)
    jenis: str = "ponco"          # ponco (jas hujan), jaket
    celana: tuple = (40, 44, 60)
    helm: tuple = (226, 224, 216)
    helm_jenis: str = "penuh"     # penuh (kaca gelap), terbuka (wajah terlihat)
    kulit: tuple = (176, 122, 88)
    hijab: tuple = None
    kotak: tuple = None           # kotak pesanan ojol di jok belakang
    ransel: tuple = None
    bonceng: "Pengendara" = None  # penumpang di belakang


@dataclass
class Motor:
    model: str
    cat: tuple
    cat2: tuple
    jok: tuple = (30, 26, 34)
    pengendara: Pengendara = field(default_factory=Pengendara)


# ---------------------------------------------------------------- bagian umum
def roda(A, x, y, r, sudut, gaya="bintang", pelek=(150, 154, 164)):
    """Roda samping: ban tebal dengan kilap basah dan alur, pelek, jari-jari berputar (simetri 5)."""
    A.ell([x - r, y - r, x + r, y + r], BAN)
    A.d.arc([x - r, y - r, x + r, y + r], 200, 330, fill=(76, 76, 88, 255))
    A.d.arc([x - r + 1, y - r + 1, x + r - 1, y + r - 1], 30, 140, fill=(40, 38, 48, 255))
    for k in range(10):                                            # alur ban
        a = sudut + k * 2 * math.pi / 10
        A.rect([int(x + math.cos(a) * (r - 1)), int(y + math.sin(a) * (r - 1))] * 2, BAN2)
    pr = r - 3
    A.ell([x - pr, y - pr, x + pr, y + pr], c4(pelek))
    A.ell([x - pr + 1, y - pr + 1, x + pr - 1, y + pr - 1], (36, 36, 46, 255))
    if gaya == "piringan":                                         # roda listrik: tutup motor penuh berlubang 5
        A.ell([x - pr + 1, y - pr + 1, x + pr - 1, y + pr - 1], MESIN)
        A.ell([x - 4, y - 4, x + 4, y + 4], (104, 106, 116, 255))
        for k in range(5):
            a = sudut + k * 2 * math.pi / 5
            hx, hy = x + math.cos(a) * (pr - 3), y + math.sin(a) * (pr - 3)
            A.ell([hx - 1, hy - 1, hx + 1, hy + 1], (30, 30, 38, 255))
    else:
        for k in range(5):
            a = sudut + k * 2 * math.pi / 5
            for da in ((-.17, .17) if gaya == "ganda" else (0,)):
                A.line([(x + math.cos(a + da) * 1.5, y + math.sin(a + da) * 1.5),
                        (x + math.cos(a + da) * (pr - 1), y + math.sin(a + da) * (pr - 1))],
                       c4(pelek), 1 if gaya == "ganda" else 2)
    A.ell([x - 2, y - 2, x + 2, y + 2], (200, 202, 210, 255))
    a = sudut * 2.0                                                # pentil penanda putaran
    A.rect([int(x + math.cos(a) * (pr - 1)), int(y + math.sin(a) * (pr - 1))] * 2, (210, 210, 200, 255))


def plat(A, b):
    A.rect(b, (16, 16, 20, 255))
    x0, y0, x1, y1 = b
    for x in range(x0 + 1, x1, 2):
        A.rect([x, y0 + 2, x, y1 - 2], (220, 220, 214, 255))


def plat_depan(A, b):
    x0, y0, x1, y1 = b
    A.rect(b, (16, 16, 20, 255))
    for x in range(x0 + 1, x1, 2):
        A.rect([x, y0 + 1, x, y1 - 1], (220, 220, 214, 255))


def spion(A, sx, sy, ex, ey, bulat):
    A.line([(sx, sy), (ex, ey + 3)], (54, 54, 62, 255))
    if bulat:
        A.ell([ex - 3, ey - 3, ex + 3, ey + 3], KROM)
        A.ell([ex - 2, ey - 2, ex + 2, ey + 2], (60, 70, 90, 255))
    else:
        A.ell([ex - 3, ey - 2, ex + 4, ey + 3], (34, 36, 44, 255))
        A.d.arc([ex - 3, ey - 2, ex + 4, ey + 3], 180, 300, fill=KROM)


# ---------------------------------------------------------------- pengendara tampak samping
def helm_samping(A, cx, cy, r, P, hadap=1):
    if P.helm_jenis == "terbuka":
        # wajah dan kepala, helm setengah menutupi bagian atas
        A.ell([cx - r + 1, cy - r + 2, cx + r - 1, cy + r], c4(P.kulit))
        fx = cx + hadap * (r - 2)
        A.poly([(fx, cy), (fx + hadap * 3, cy + 2), (fx, cy + 3)], c4(P.kulit))                 # hidung
        A.rect([fx - hadap * 2, cy - 1, fx - hadap * 2, cy - 1], (24, 16, 22, 255))             # mata
        A.rect([fx - hadap, cy + 5, fx, cy + 5], mul(P.kulit, .6))                               # mulut
        if P.hijab:
            A.poly([(cx - hadap * r, cy - 2), (cx + hadap * (r - 3), cy - 3), (cx + hadap * (r - 4), cy + 5),
                    (cx + hadap * (r - 1), cy + r + 1), (cx - hadap * (r + 2), cy + r + 4), (cx - hadap * (r + 1), cy + 2)],
                   c4(P.hijab))
        A.d.pieslice([cx - r, cy - r - 1, cx + r, cy + r - 3], 180, 360, fill=c4(P.helm))
        A.rect([min(cx - r, cx + r), cy - 3, max(cx - r, cx + r), cy - 2], c4(P.helm))
        A.d.arc([cx - r + 1, cy - r, cx + r - 1, cy + r - 4], 200, 290, fill=mul(P.helm, 1.25))
        A.line([(cx - hadap * (r - 2), cy - 1), (cx - hadap * 1, cy + 5)], (30, 28, 34, 255))     # tali dagu
        A.rect([sorted([cx + hadap * (r - 3), cx + hadap * (r + 1)])[0], cy - 4,
                sorted([cx + hadap * (r - 3), cx + hadap * (r + 1)])[1], cy - 3], (30, 30, 38, 255))   # pet helm
    else:
        A.ell([cx - r, cy - r, cx + r, cy + r], c4(P.helm))
        A.d.arc([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], 200, 290, fill=mul(P.helm, 1.25))
        fx = cx + hadap * (r - 3)
        A.poly([(fx - hadap * 2, cy - 3), (fx + hadap * 3, cy - 2), (fx + hadap * 3, cy + 3), (fx - hadap * 2, cy + 3)],
               (28, 32, 48, 255))
        A.line([(fx - hadap, cy - 2), (fx + hadap * 2, cy - 2)], (120, 140, 170, 255))
        xa, xb = sorted([fx - hadap * 1, fx + hadap * 3])
        A.rect([xa, cy + 4, xb, cy + r + 1], c4(P.kulit))
        A.line([(cx - hadap * r + hadap, cy - 1), (cx + hadap * 2, cy - r + 1)], mul(P.helm, .7))


def pengendara_samping(A, P, bob, dx=0, dy=0, kaki=True):
    """Pengendara duduk menghadap kanan (posisi sama dengan kendaraan.samping). dx/dy menggeser seluruh badan."""
    b = bob + dy
    X = lambda x: x + dx
    jas = c4(P.baju)
    if kaki:
        A.poly([(X(30), 40 + dy), (X(48), 41 + dy), (X(55), 47 + dy), (X(53), 51 + dy), (X(31), 50 + dy)], c4(P.celana))
        A.rect([X(50), 47 + dy, X(54), 61 + dy], c4(P.celana))                                    # tulang kering
        A.poly([(X(49), 60 + dy), (X(56), 60 + dy), (X(59), 63 + dy), (X(49), 63 + dy)], (24, 24, 30, 255))
    if P.ransel:
        A.d.rounded_rectangle([X(21), 18 + b, X(29), 36 + b], 2, fill=c4(P.ransel))
        A.line([(X(23), 22 + b), (X(27), 22 + b)], mul(P.ransel, .7))
    if P.jenis == "ponco":
        flap = 1 if bob else 0
        A.poly([(X(28), 16 + b), (X(42), 15 + b), (X(49), 28 + b), (X(56), 44 + b), (X(54), 49 + b), (X(40), 50 + dy),
                (X(24) - flap, 49 + dy), (X(20) - flap, 42 + dy), (X(25), 25 + b)], jas)
        A.poly([(X(24) - flap, 49 + dy), (X(20) - flap, 42 + dy), (X(17) - flap, 47 + dy)], mul(P.baju, .8))
        for (x0, y0), (x1, y1) in (((31, 19), (27, 40)), ((44, 22), (51, 40))):
            A.line([(X(x0), y0 + b), (X(x1), y1 + dy)], mul(P.baju, 1.55))
        lengan = mul(P.baju, .85)
    else:
        A.poly([(X(29), 17 + b), (X(42), 16 + b), (X(47), 26 + b), (X(48), 42 + dy), (X(44), 46 + dy), (X(31), 46 + dy),
                (X(27), 38 + dy), (X(27), 26 + b)], jas)
        A.line([(X(43), 18 + b), (X(46), 42 + dy)], mul(P.baju, .7))                              # ritsleting
        A.rect([X(29), 43 + dy, X(46), 45 + dy], mul(P.baju, .75))                                # karet bawah jaket
        A.line([(X(30), 20 + b), (X(29), 36 + dy)], mul(P.baju, 1.3))
        lengan = mul(P.baju, .9)
    A.line([(X(40), 22 + b), (X(51), 29 + b)], lengan, 5)                                       # lengan atas
    A.line([(X(51), 29 + b), (X(60), 30 + dy)], lengan, 4)
    A.rect([X(59), 28 + dy, X(62), 31 + dy], c4(P.kulit))
    if P.kotak:                                                                              # kotak pesanan di belakang
        k = c4(P.kotak)
        A.rect([X(6), 21 + dy, X(24), 41 + dy], k)
        A.rect([X(6), 21 + dy, X(24), 23 + dy], mul(P.kotak, 1.3))
        A.rect([X(6), 30 + dy, X(24), 31 + dy], mul(P.kotak, .7))
        A.rect([X(10), 25 + dy, X(19), 28 + dy], (236, 236, 226, 255))
    helm_samping(A, X(39), 9 + b, 7, P, 1)


# ---------------------------------------------------------------- bodi tampak samping per model
def _samping_bodi(A, M, sudut, bb, model):
    """Menggambar bodi pada Art A (bb = guncangan bodi). Mengembalikan fungsi untuk lapisan atas (setang, batok)."""
    c, c2 = c4(M.cat), c4(M.cat2)
    cg, ct = mul(M.cat, .68), mul(M.cat, 1.4)
    y = bb
    R = 12 if model == "maxi" else (10 if model == "beat" else 11)
    wy = 85 - R
    gaya = dict(activa="bintang", scoopy="ganda", listrik="piringan", beat="bintang", maxi="bintang")[model]
    if model != "listrik":                                                    # knalpot di sisi jauh
        A.poly([(2, 63), (16, 62), (17, 67), (3, 68)], KROM if model == "scoopy" else GELAP)
        A.poly([(5, 62), (13, 62), (13, 65), (5, 65)], (70, 70, 80, 255))
    roda(A, 18, wy, R, sudut, gaya)
    if model == "listrik":
        A.ell([18 - 7, wy - 7, 18 + 7, wy + 7], MESIN)                        # motor penggerak di roda
        A.ell([18 - 5, wy - 5, 18 + 5, wy + 5], (104, 106, 116, 255))
        A.ell([18 - 2, wy - 2, 18 + 2, wy + 2], (60, 60, 70, 255))
        for k in range(5):
            a = sudut + k * 2 * math.pi / 5
            A.rect([int(18 + math.cos(a) * 4), int(wy + math.sin(a) * 4)] * 2, (40, 40, 48, 255))
    else:
        A.poly([(22, 70), (46, 64 + y), (50, 71), (26, 76)], MESIN)                # bak CVT
        A.line([(24, 71), (46, 66 + y)], (120, 122, 132, 255))
    if model == "activa":
        A.d.rounded_rectangle([4, 45 + y, 54, 64 + y], 8, fill=c)
        A.poly([(4, 52 + y), (6, 47 + y), (16, 44 + y), (44, 45 + y), (40, 49 + y), (12, 49 + y)], ct)
        A.line([(10, 56 + y), (44, 55 + y)], KROM)                                    # list krom
        A.rect([3, 50 + y, 7, 54 + y], REM, 140)
        A.rect([4, 56 + y, 6, 57 + y], SEN, 110)
        plat(A, [1, 59 + y, 12, 65 + y])
        A.d.rounded_rectangle([12, 39 + y, 50, 46 + y], 3, fill=c4(M.jok))
        A.line([(15, 40 + y), (47, 40 + y)], mul(M.jok, 2.2))
        A.line([(4, 44 + y), (12, 43 + y)], KROM, 2)                                  # pegangan belakang
        A.rect([46, 62 + y, 62, 66 + y], GELAP)
        # dek depan bulat besar
        A.poly([(52, 66 + y), (50, 55 + y), (54, 42 + y), (62, 33 + y), (70, 33 + y), (72, 40 + y), (70, 54 + y),
                (66, 66 + y)], c)
        A.poly([(53, 64 + y), (54, 54 + y), (58, 44 + y), (62, 46 + y), (59, 64 + y)], cg)
        A.line([(63, 34 + y), (71, 38 + y)], ct)
        A.rect([70, 54 + y, 72, 56 + y], SEN, 110)
    elif model == "scoopy":
        A.ell([3, 43 + y, 40, 66 + y], c)                                            # buritan menggembung
        A.d.rounded_rectangle([14, 47 + y, 54, 64 + y], 6, fill=c)
        A.d.arc([4, 44 + y, 38, 64 + y], 200, 300, fill=ct)
        A.line([(8, 57 + y), (50, 57 + y)], c2)
        A.line([(8, 58 + y), (50, 58 + y)], mul(M.cat2, .7))
        A.ell([2, 49 + y, 7, 54 + y], REM, 140)
        A.ell([4, 55 + y, 7, 58 + y], SEN, 110)
        plat(A, [2, 59 + y, 12, 65 + y])
        A.d.rounded_rectangle([11, 38 + y, 49, 45 + y], 4, fill=c4(M.jok))
        A.line([(14, 39 + y), (46, 39 + y)], mul(M.jok, 1.35))
        A.line([(14, 44 + y), (46, 44 + y)], mul(M.jok, .7))
        A.rect([46, 62 + y, 62, 66 + y], GELAP)
        A.poly([(52, 66 + y), (50, 56 + y), (54, 42 + y), (60, 34 + y), (68, 33 + y), (73, 38 + y), (73, 52 + y),
                (68, 66 + y)], c)
        A.poly([(53, 64 + y), (54, 54 + y), (58, 44 + y), (61, 46 + y), (59, 64 + y)], cg)
        A.ell([67, 39 + y, 76, 48 + y], KROM)                                          # lampu bulat di dek
        A.ell([69, 41 + y, 75, 46 + y], LAMPU, 160)
        A.rect([72, 52 + y, 74, 54 + y], SEN, 110)
    elif model == "listrik":
        A.poly([(1, 42 + y), (8, 40 + y), (46, 44 + y), (53, 52 + y), (51, 62 + y), (28, 61 + y), (14, 54 + y),
                (6, 49 + y)], c)                                                        # buritan lancip naik
        A.poly([(14, 54 + y), (28, 61 + y), (51, 62 + y), (52, 57 + y), (30, 56 + y), (18, 51 + y)], c2)   # panel bawah
        A.line([(4, 43 + y), (44, 46 + y)], ct)
        A.rect([1, 43 + y, 5, 45 + y], REM, 160)
        A.poly([(4, 48 + y), (8, 50 + y), (2, 62), (0, 62)], (30, 30, 36, 255))         # spakbor belakang panjang
        plat(A, [0, 60, 9, 66])
        for xx in (22, 25):                                                             # sok belakang merah terlihat
            A.line([(18, wy - 3), (xx + 6, 50 + y)], (60, 60, 66, 255), 3)
            A.line([(19, wy - 5), (xx + 5, 51 + y)], (214, 50, 40, 255), 2)
        A.d.rounded_rectangle([11, 38 + y, 50, 45 + y], 2, fill=c4(M.jok))
        A.line([(14, 39 + y), (47, 40 + y)], mul(M.jok, 2.2))
        A.rect([46, 62 + y, 62, 66 + y], c2)
        A.poly([(52, 66 + y), (51, 56 + y), (55, 41 + y), (64, 31 + y), (71, 33 + y), (70, 44 + y), (66, 56 + y),
                (64, 66 + y)], c)
        A.poly([(53, 64 + y), (55, 54 + y), (59, 43 + y), (62, 45 + y), (58, 64 + y)], cg)
        A.poly([(64, 44 + y), (70, 40 + y), (69, 46 + y), (64, 48 + y)], LAMPU, 180)    # lampu LED tajam
        A.line([(64, 32 + y), (70, 34 + y)], ct)
    elif model == "beat":
        A.poly([(4, 48 + y), (10, 44 + y), (46, 45 + y), (52, 52 + y), (51, 62 + y), (14, 63 + y), (6, 58 + y)], c)
        A.poly([(8, 53 + y), (46, 52 + y), (50, 55 + y), (12, 57 + y)], c2)                 # garis dua warna
        A.line([(8, 47 + y), (44, 47 + y)], ct)
        A.poly([(3, 49 + y), (8, 48 + y), (7, 52 + y), (3, 52 + y)], REM, 150)
        plat(A, [1, 58 + y, 11, 64 + y])
        A.d.rounded_rectangle([13, 40 + y, 48, 46 + y], 3, fill=c4(M.jok))
        A.line([(16, 41 + y), (45, 41 + y)], mul(M.jok, 2.2))
        A.rect([46, 63 + y, 61, 66 + y], GELAP)
        A.poly([(52, 66 + y), (51, 56 + y), (55, 43 + y), (62, 34 + y), (69, 35 + y), (70, 42 + y), (66, 56 + y),
                (63, 66 + y)], c)
        A.poly([(53, 64 + y), (55, 54 + y), (59, 44 + y), (61, 46 + y), (58, 64 + y)], c2)
        A.poly([(65, 46 + y), (69, 45 + y), (68, 49 + y), (64, 50 + y)], LAMPU, 150)
    else:   # maxi
        A.d.rounded_rectangle([2, 43 + y, 56, 64 + y], 6, fill=c)
        A.poly([(2, 50 + y), (6, 44 + y), (20, 42 + y), (48, 43 + y), (44, 47 + y), (8, 48 + y)], ct)
        A.poly([(8, 55 + y), (50, 54 + y), (54, 57 + y), (10, 59 + y)], c2)
        A.poly([(1, 46 + y), (6, 45 + y), (6, 50 + y), (1, 50 + y)], REM, 160)
        plat(A, [0, 58 + y, 11, 64 + y])
        A.poly([(10, 37 + y), (24, 35 + y), (30, 38 + y), (52, 38 + y), (52, 44 + y), (10, 44 + y)], c4(M.jok))   # jok bertingkat
        A.line([(12, 38 + y), (24, 36 + y)], mul(M.jok, 2.2))
        A.line([(30, 39 + y), (50, 39 + y)], mul(M.jok, 2.2))
        A.poly([(48, 64 + y), (52, 56 + y), (58, 56 + y), (62, 64 + y)], c)            # terowongan tengah
        A.rect([46, 63 + y, 64, 66 + y], GELAP)
        A.poly([(56, 66 + y), (54, 54 + y), (57, 41 + y), (64, 30 + y), (72, 30 + y), (75, 38 + y), (73, 54 + y),
                (68, 66 + y)], c)
        A.poly([(57, 64 + y), (57, 53 + y), (60, 43 + y), (63, 45 + y), (61, 64 + y)], cg)
        A.poly([(66, 42 + y), (74, 40 + y), (74, 45 + y), (66, 46 + y)], LAMPU, 170)
        A.poly([(67, 31 + y), (69, 18 + y), (73, 16 + y), (74, 22 + y), (72, 31 + y)], KACA)   # kaca depan
        A.line([(69, 19 + y), (68, 29 + y)], (130, 150, 180, 255))
    # roda depan, garpu, spakbor
    fx = 74 if model == "maxi" else 72
    roda(A, fx, wy, R, sudut + .6, gaya if gaya != "piringan" else "bintang")
    A.line([(fx, wy), (fx - 6, 40 + y)], KROM if model in ("activa", "scoopy") else (40, 40, 48, 255), 3)
    A.poly([(fx - 11, wy - 11), (fx - 2, wy - 16), (fx + 8, wy - 14), (fx + 13, wy - 8), (fx + 8, wy - 10),
            (fx - 2, wy - 12)], c)

    def atas(B):
        """Setang, batok, spion: digambar di atas lengan pengendara."""
        if model == "activa":
            B.line([(65, 30 + y), (59, 28 + y)], HITAM, 2)
            B.poly([(59, 31 + y), (69, 25 + y), (79, 27 + y), (82, 34 + y), (73, 39 + y), (61, 37 + y)], c)
            B.line([(61, 31 + y), (78, 27 + y)], ct)
            B.poly([(76, 28 + y), (82, 30 + y), (82, 35 + y), (77, 34 + y)], LAMPU, 170)       # lampu besar di batok
            B.line([(74, 37 + y), (79, 36 + y)], KROM)
            spion(B, 64, 29 + y, 61, 15 + y, False)
        elif model == "scoopy":
            B.line([(65, 30 + y), (58, 28 + y)], KROM, 2)
            B.poly([(60, 31 + y), (68, 27 + y), (75, 28 + y), (76, 34 + y), (70, 37 + y), (62, 36 + y)], c)
            B.rect([73, 33 + y, 76, 34 + y], SEN, 110)
            spion(B, 64, 29 + y, 61, 15 + y, True)
        elif model == "listrik":
            B.line([(66, 29 + y), (59, 28 + y)], HITAM, 2)
            B.poly([(60, 30 + y), (70, 24 + y), (78, 26 + y), (75, 31 + y), (66, 35 + y)], c2)
            B.rect([60, 26 + y, 65, 28 + y], (120, 210, 255, 255), 200)                    # panel digital
            B.rect([74, 28 + y, 77, 29 + y], SEN, 110)
            spion(B, 64, 28 + y, 62, 15 + y, False)
        elif model == "beat":
            B.line([(64, 31 + y), (58, 29 + y)], HITAM, 2)
            B.poly([(60, 32 + y), (67, 28 + y), (74, 29 + y), (75, 34 + y), (68, 37 + y), (61, 37 + y)], c2)
            B.rect([72, 33 + y, 75, 34 + y], SEN, 110)
            spion(B, 63, 30 + y, 60, 17 + y, False)
        else:
            B.line([(66, 30 + y), (58, 28 + y)], HITAM, 2)
            B.rect([72, 37 + y, 75, 38 + y], SEN, 110)
            spion(B, 65, 29 + y, 63, 15 + y, False)
    return atas


def samping(M, n=8, pengendara=True):
    frames = []
    P = M.pengendara
    for f in range(n):
        sudut = f * (2 * math.pi / 5) / n
        bob = GETAR[f % 8] if pengendara else 0
        bb = GETAR_BODI[f % 8] if pengendara else 0
        A = Art(92, 86)
        if pengendara and P.bonceng:                         # penumpang di belakang, sedikit lebih rendah
            pengendara_samping(A, P.bonceng, GETAR[(f + 3) % 8], dx=-13, dy=bb + 3, kaki=True)
        atas = _samping_bodi(A, M, sudut, bb, M.model)
        if pengendara:
            pengendara_samping(A, P, bob, dy=bb)
        atas(A)
        A.outline()
        frames.append(A)
    return frames


def parkir(M):
    """Motor diparkir di standar samping tanpa pengendara (dipakai sebagai properti)."""
    A = samping(M, 1, pengendara=False)[0]
    A.line([(40, 70), (34, 84)], (40, 40, 48, 255), 2)        # standar samping
    return A


# ---------------------------------------------------------------- tampak depan / belakang
def _lebar(model):
    return dict(activa=13, scoopy=12, listrik=11, beat=10, maxi=15)[model]


def pengendara_depan(A, P, bob, cx=24, belakang=False):
    jas = c4(P.baju)
    A.rect([cx - 15, 55, cx - 11, 66], c4(P.celana))
    A.rect([cx + 11, 55, cx + 15, 66], c4(P.celana))
    A.poly([(cx - 16, 65), (cx - 10, 65), (cx - 10, 68), (cx - 16, 68)], (24, 24, 30, 255))
    A.poly([(cx + 10, 65), (cx + 16, 65), (cx + 16, 68), (cx + 10, 68)], (24, 24, 30, 255))
    if P.jenis == "ponco":
        A.poly([(cx - 11, 14 + bob), (cx + 11, 14 + bob), (cx + 15, 30), (cx + 16, 46), (cx + 13, 56), (cx - 13, 56),
                (cx - 16, 46), (cx - 15, 30)], jas)
        A.line([(cx - 9, 18 + bob), (cx - 12, 44)], mul(P.baju, 1.55))
        A.line([(cx + 9, 18 + bob), (cx + 12, 44)], mul(P.baju, 1.55))
    else:
        A.poly([(cx - 10, 15 + bob), (cx + 10, 15 + bob), (cx + 13, 30), (cx + 13, 50), (cx - 13, 50), (cx - 13, 30)], jas)
        if not belakang:
            A.line([(cx, 17 + bob), (cx, 49)], mul(P.baju, .7))
        A.rect([cx - 13, 48, cx + 13, 50], mul(P.baju, .75))
        A.poly([(cx - 12, 49), (cx + 12, 49), (cx + 14, 56), (cx - 14, 56)], c4(P.celana))
    A.line([(cx - 10, 19 + bob), (cx - 16, 31)], mul(P.baju, .85), 5)
    A.line([(cx + 10, 19 + bob), (cx + 16, 31)], mul(P.baju, .85), 5)
    if belakang and P.ransel:
        A.d.rounded_rectangle([cx - 8, 18 + bob, cx + 8, 38 + bob], 3, fill=c4(P.ransel))
        A.line([(cx - 5, 24 + bob), (cx + 5, 24 + bob)], mul(P.ransel, .7))
    if belakang and P.kotak:
        k = P.kotak
        A.rect([cx - 10, 24, cx + 10, 46], c4(k))
        A.rect([cx - 10, 24, cx + 10, 26], mul(k, 1.3))
        A.rect([cx - 6, 30, cx + 6, 35], (236, 236, 226, 255))
    # kepala
    hy = 7 + bob
    r = 8
    if P.helm_jenis == "terbuka" and not belakang:
        if P.hijab:
            A.poly([(cx - 9, hy), (cx + 9, hy), (cx + 11, hy + 12), (cx - 11, hy + 12)], c4(P.hijab))
        A.ell([cx - 6, hy - 4, cx + 6, hy + 9], c4(P.kulit))
        A.rect([cx - 3, hy + 2, cx - 3, hy + 2], (24, 16, 22, 255))
        A.rect([cx + 2, hy + 2, cx + 2, hy + 2], (24, 16, 22, 255))
        A.line([(cx - 1, hy + 6), (cx + 1, hy + 6)], mul(P.kulit, .6))
        A.d.pieslice([cx - r, hy - r, cx + r, hy + r - 2], 180, 360, fill=c4(P.helm))
        A.rect([cx - r, hy - 2, cx + r, hy - 1], c4(P.helm))
        A.d.arc([cx - r + 1, hy - r + 1, cx + r - 1, hy + r - 3], 200, 290, fill=mul(P.helm, 1.25))
        A.line([(cx - 6, hy), (cx - 3, hy + 8)], (30, 28, 34, 255))
        A.line([(cx + 6, hy), (cx + 3, hy + 8)], (30, 28, 34, 255))
    else:
        if P.hijab and belakang:
            A.poly([(cx - 8, hy + 4), (cx + 8, hy + 4), (cx + 11, hy + 13), (cx - 11, hy + 13)], c4(P.hijab))
        A.ell([cx - r, hy - r, cx + r, hy + r], c4(P.helm))
        A.d.arc([cx - r + 1, hy - r + 1, cx + r - 1, hy + r - 1], 200, 290, fill=mul(P.helm, 1.25))
        if belakang:
            A.line([(cx - 5, hy + 4), (cx + 5, hy + 4)], mul(P.helm, .7))
            A.rect([cx - 2, hy + 5, cx + 2, hy + 6], (226, 60, 50, 255), 60)                    # stiker pantul
        else:
            A.rect([cx - r + 2, hy - 2, cx + r - 2, hy + 3], (28, 32, 48, 255))
            A.line([(cx - r + 3, hy - 1), (cx - 1, hy - 1)], (120, 140, 170, 255))
            A.rect([cx - r + 3, hy + 4, cx + r - 3, hy + r + 1], c4(P.kulit))
        A.line([(cx, hy - r), (cx, hy - 3)], mul(P.helm, .7))


def depan(M, n=4):
    frames = []
    P = M.pengendara
    c, cg, ct = c4(M.cat), mul(M.cat, .78), mul(M.cat, 1.35)
    w = _lebar(M.model)
    for f in range(n):
        bob = GETAR[(f * 2 + 1) % 8]
        A = Art(48, 88)
        tw = 5 if M.model == "maxi" else 4
        A.d.rounded_rectangle([24 - tw, 68, 24 + tw, 87], 3, fill=BAN)
        A.line([(24, 70), (24, 86)], BAN2)
        A.line([(20, 58), (21, 72)], KROM, 2)
        A.line([(28, 58), (27, 72)], KROM, 2)
        A.poly([(18, 66), (30, 66), (29, 72), (19, 72)], c)
        if P.bonceng:
            pengendara_depan(A, P.bonceng, GETAR[(f * 2 + 4) % 8], cx=24)
            # sedikit naik di belakang pengendara utama (hanya kepala terlihat)
        pengendara_depan(A, P, bob)
        # dek depan
        A.poly([(24 - w + 1, 64), (24 - w + 2, 40), (24 - 5, 34), (24 + 5, 34), (24 + w - 2, 40), (24 + w - 1, 64),
                (30, 68), (18, 68)], c)
        A.poly([(25, 35), (29, 34), (24 + w - 2, 40), (24 + w - 1, 64), (30, 68), (25, 68)], cg)
        A.line([(24, 36), (24, 66)], ct)
        if M.model == "scoopy":
            A.ell([19, 40, 29, 50], KROM)
            A.ell([20, 41, 28, 49], LAMPU, 170)
        elif M.model == "listrik":
            A.poly([(17, 42), (24, 47), (31, 42), (31, 44), (24, 49), (17, 44)], LAMPU, 180)       # LED bentuk V
        elif M.model == "beat":
            A.rect([20, 44, 28, 47], LAMPU, 150)
        elif M.model == "maxi":
            A.rect([13, 42, 21, 46], LAMPU, 170)
            A.rect([27, 42, 35, 46], LAMPU, 170)
        else:
            A.rect([19, 44, 29, 47], (120, 124, 134, 255))
        plat_depan(A, [17, 59, 31, 64])
        # batok setang
        if M.model == "activa":
            A.poly([(9, 29), (39, 29), (37, 37), (11, 37)], c)
            A.line([(11, 29), (37, 29)], ct)
            A.rect([17, 30, 31, 35], LAMPU, 170)
        elif M.model == "scoopy":
            A.poly([(12, 30), (36, 30), (34, 36), (14, 36)], c)
            A.line([(14, 30), (34, 30)], ct)
        elif M.model == "listrik":
            A.poly([(12, 30), (36, 30), (32, 36), (16, 36)], c4(M.cat2))
            A.rect([20, 31, 28, 32], (120, 210, 255, 255), 200)
        elif M.model == "beat":
            A.poly([(13, 31), (35, 31), (33, 36), (15, 36)], c4(M.cat2))
        else:
            A.poly([(15, 12), (33, 12), (35, 30), (13, 30)], KACA)
            A.line([(17, 14), (16, 28)], (130, 150, 180, 255))
            A.poly([(9, 29), (39, 29), (37, 37), (11, 37)], c)
        A.rect([10, 32, 13, 34], SEN, 110)
        A.rect([35, 32, 38, 34], SEN, 110)
        A.rect([4, 31, 10, 34], HITAM)
        A.rect([38, 31, 44, 34], HITAM)
        A.rect([6, 30, 9, 33], c4(P.kulit))
        A.rect([39, 30, 42, 33], c4(P.kulit))
        for sx, ex in ((8, 5), (40, 43)):
            A.line([(sx, 31), (ex, 21)], (54, 54, 62, 255))
            if M.model == "scoopy":
                A.ell([ex - 3, 15, ex + 3, 21], KROM)
                A.ell([ex - 2, 16, ex + 2, 20], (60, 70, 90, 255))
            else:
                A.ell([ex - 3, 15, ex + 3, 21], (34, 36, 44, 255))
                A.d.arc([ex - 3, 15, ex + 3, 21], 180, 320, fill=KROM)
        A.outline()
        frames.append(A)
    return frames


def belakang(M, n=4):
    frames = []
    P = M.pengendara
    c, cg, ct = c4(M.cat), mul(M.cat, .78), mul(M.cat, 1.35)
    w = _lebar(M.model)
    for f in range(n):
        bob = GETAR[(f * 2 + 1) % 8]
        bb = GETAR_BODI[(f * 2) % 8]
        A = Art(48, 88)
        tw = 6 if M.model == "maxi" else 5
        A.d.rounded_rectangle([24 - tw, 68, 24 + tw, 87], 3, fill=BAN)
        A.line([(24, 70), (24, 86)], BAN2)
        # setang & tangan terlihat di kiri-kanan
        A.rect([4, 31, 10, 34], HITAM)
        A.rect([38, 31, 44, 34], HITAM)
        A.rect([6, 30, 9, 33], c4(P.kulit))
        A.rect([39, 30, 42, 33], c4(P.kulit))
        for sx, ex in ((8, 5), (40, 43)):
            A.line([(sx, 31), (ex, 21)], (54, 54, 62, 255))
            A.ell([ex - 3, 15, ex + 3, 21], (34, 36, 44, 255))
        pengendara_depan(A, P, bob, belakang=True)
        if P.bonceng:
            pengendara_depan(A, P.bonceng, GETAR[(f * 2 + 4) % 8] + 4, belakang=True)
        # buritan
        y = bb
        if M.model != "listrik":
            A.rect([24 + w - 3, 62, 24 + w + 1, 70], KROM if M.model == "scoopy" else GELAP)     # knalpot (kanan)
        A.d.rounded_rectangle([24 - w, 46 + y, 24 + w, 66 + y], 5 if M.model in ("activa", "scoopy") else 2, fill=c)
        A.poly([(24 - w + 1, 47 + y), (24 + w - 1, 47 + y), (24 + w - 3, 50 + y), (24 - w + 3, 50 + y)], ct)
        A.rect([24 + 2, 51 + y, 24 + w, 66 + y], cg)
        A.rect([24 - w + 2, 44 + y, 24 + w - 2, 47 + y], c4(M.jok))
        if M.model == "listrik":
            A.rect([24 - w + 1, 50 + y, 24 + w - 1, 52 + y], REM, 170)                          # lampu rem garis
            A.line([(24 - w - 1, 52), (24 - w + 2, 72)], (214, 50, 40, 255), 2)                  # sok merah
            A.line([(24 + w + 1, 52), (24 + w - 2, 72)], (214, 50, 40, 255), 2)
        elif M.model == "scoopy":
            A.ell([20, 50 + y, 28, 56 + y], REM, 160)
        elif M.model == "maxi":
            A.poly([(24 - w + 1, 50 + y), (20, 51 + y), (20, 54 + y), (24 - w + 1, 53 + y)], REM, 170)
            A.poly([(24 + w - 1, 50 + y), (28, 51 + y), (28, 54 + y), (24 + w - 1, 53 + y)], REM, 170)
        else:
            A.rect([19, 50 + y, 29, 54 + y], REM, 150)
        A.rect([24 - w - 1, 55 + y, 24 - w + 1, 57 + y], SEN, 110)
        A.rect([24 + w - 1, 55 + y, 24 + w + 1, 57 + y], SEN, 110)
        A.line([(24 - w + 1, 59 + y), (24 + w - 1, 59 + y)], c4(M.cat2))
        plat_depan(A, [17, 61 + y, 31, 66 + y])
        A.outline()
        frames.append(A)
    return frames


# ---------------------------------------------------------------- tampak 3/4
def pengendara_34(A, P, bob, cx=35, belakang=False):
    """Badan pengendara 3/4 (depan-kanan atau belakang-kanan)."""
    jas = c4(P.baju)
    A.rect([cx + 7, 52, cx + 11, 66], c4(P.celana))
    A.poly([(cx + 6, 65), (cx + 13, 65), (cx + 15, 68), (cx + 6, 68)], (24, 24, 30, 255))
    if P.jenis == "ponco":
        A.poly([(cx - 11, 16 + bob), (cx + 7, 15 + bob), (cx + 15, 30), (cx + 17, 48), (cx + 11, 54), (cx - 11, 54),
                (cx - 17, 46), (cx - 15, 28)], jas)
        A.line([(cx - 8, 19 + bob), (cx - 13, 44)], mul(P.baju, 1.55))
        A.line([(cx + 5, 19 + bob), (cx + 11, 44)], mul(P.baju, 1.55))
    else:
        A.poly([(cx - 10, 17 + bob), (cx + 6, 16 + bob), (cx + 12, 30), (cx + 13, 48), (cx - 12, 48), (cx - 13, 28)], jas)
        if not belakang:
            A.line([(cx + 2, 18 + bob), (cx + 4, 47)], mul(P.baju, .7))
        A.rect([cx - 12, 46, cx + 13, 48], mul(P.baju, .75))
        A.poly([(cx - 12, 48), (cx + 13, 48), (cx + 12, 54), (cx - 11, 54)], c4(P.celana))
    if belakang and P.ransel:
        A.d.rounded_rectangle([cx - 10, 19 + bob, cx + 3, 38 + bob], 3, fill=c4(P.ransel))
    if belakang and P.kotak:
        A.rect([cx - 15, 24, cx + 3, 46], c4(P.kotak))
        A.rect([cx - 15, 24, cx + 3, 26], mul(P.kotak, 1.3))
        A.rect([cx - 10, 30, cx - 1, 35], (236, 236, 226, 255))
    if not belakang:
        A.line([(cx + 5, 21 + bob), (cx + 23, 33)], mul(P.baju, .85), 5)
        A.line([(cx - 9, 21 + bob), (cx + 1, 33)], mul(P.baju, .7), 4)
    else:
        A.line([(cx + 5, 21 + bob), (cx + 17, 32)], mul(P.baju, .85), 5)
        A.line([(cx - 9, 21 + bob), (cx - 16, 32)], mul(P.baju, .7), 4)
    hy = 8 + bob
    if belakang:
        if P.hijab:
            A.poly([(cx - 8, hy + 4), (cx + 8, hy + 4), (cx + 10, hy + 13), (cx - 10, hy + 13)], c4(P.hijab))
        A.ell([cx - 8, hy - 8, cx + 8, hy + 8], c4(P.helm))
        A.d.arc([cx - 7, hy - 7, cx + 7, hy + 7], 200, 290, fill=mul(P.helm, 1.25))
        A.line([(cx - 6, hy + 3), (cx + 4, hy + 5)], mul(P.helm, .7))
        if P.helm_jenis == "terbuka":
            A.rect([cx + 5, hy + 1, cx + 7, hy + 7], c4(P.kulit))
    elif P.helm_jenis == "terbuka":
        if P.hijab:
            A.poly([(cx - 9, hy), (cx + 6, hy), (cx + 10, hy + 13), (cx - 10, hy + 13)], c4(P.hijab))
        A.ell([cx - 4, hy - 4, cx + 8, hy + 9], c4(P.kulit))
        A.rect([cx + 1, hy + 2, cx + 1, hy + 2], (24, 16, 22, 255))
        A.rect([cx + 6, hy + 2, cx + 6, hy + 2], (24, 16, 22, 255))
        A.line([(cx + 3, hy + 6), (cx + 5, hy + 6)], mul(P.kulit, .6))
        A.d.pieslice([cx - 8, hy - 8, cx + 8, hy + 6], 180, 360, fill=c4(P.helm))
        A.rect([cx - 8, hy - 2, cx + 8, hy - 1], c4(P.helm))
        A.d.arc([cx - 7, hy - 7, cx + 7, hy + 5], 200, 290, fill=mul(P.helm, 1.25))
        A.line([(cx - 4, hy), (cx - 1, hy + 8)], (30, 28, 34, 255))
    else:
        helm_samping(A, cx, hy, 8, P, 1)


def tiga_perempat(M, n=4):
    """Menghadap depan-kanan (sedang berbelok dari arah kamera)."""
    frames = []
    P = M.pengendara
    c, cg, ct = c4(M.cat), mul(M.cat, .78), mul(M.cat, 1.4)
    for f in range(n):
        bob = GETAR[(f * 2 + 1) % 8]
        A = Art(72, 88)
        A.ell([10, 66, 22, 87], BAN)                                                  # roda belakang (jauh)
        A.ell([13, 70, 19, 83], (100, 104, 116, 255))
        if M.model == "scoopy":
            A.ell([3, 49, 40, 70], c)
        elif M.model == "listrik":
            A.poly([(2, 48), (12, 46), (38, 52), (42, 62), (36, 68), (16, 66), (6, 56)], c)
            A.poly([(16, 66), (36, 68), (42, 62), (40, 60), (18, 62)], c4(M.cat2))
            A.line([(16, 76), (24, 56)], (214, 50, 40, 255), 2)
        else:
            A.poly([(4, 56), (12, 50), (36, 52), (42, 62), (36, 70), (12, 70), (6, 64)], c)
        A.poly([(4, 56), (12, 50), (36, 52), (33, 55), (12, 54)], ct)
        if M.model in ("beat", "maxi"):
            A.line([(8, 60), (38, 61)], c4(M.cat2), 2)
        A.rect([3, 56, 6, 60], REM, 140)
        A.d.rounded_rectangle([12, 44, 40, 51], 3, fill=c4(M.jok))
        A.rect([36, 64, 52, 68], GELAP)
        if P.bonceng:
            pengendara_34(A, P.bonceng, GETAR[(f * 2 + 4) % 8] + 3, cx=24)
        pengendara_34(A, P, bob)
        A.ell([50, 64, 60, 87], BAN)                                                  # roda depan (dekat)
        A.line([(55, 66), (55, 86)], BAN2)
        A.line([(54, 62), (55, 72)], KROM, 2)
        A.poly([(50, 64), (60, 62), (61, 69), (51, 70)], c)
        wide = 2 if M.model == "maxi" else (-1 if M.model == "beat" else 0)
        A.poly([(40, 66), (42 - wide, 42), (50, 35), (62 + wide, 36), (63 + wide, 44), (60, 66), (52, 70)], c)   # dek depan
        A.poly([(54, 36), (62 + wide, 36), (63 + wide, 44), (60, 66), (55, 68)], cg)
        if M.model == "scoopy":
            A.ell([46, 41, 56, 51], KROM)
            A.ell([47, 42, 55, 50], LAMPU, 170)
        elif M.model == "listrik":
            A.poly([(44, 44), (51, 49), (59, 45), (59, 47), (51, 51), (44, 46)], LAMPU, 180)
        elif M.model == "maxi":
            A.rect([43, 44, 49, 47], LAMPU, 170)
            A.rect([54, 44, 60, 47], LAMPU, 170)
            A.poly([(40, 34), (44, 14), (60, 15), (62, 35)], KACA)
            A.line([(45, 17), (43, 32)], (130, 150, 180, 255))
        else:
            A.rect([48, 46, 56, 49], LAMPU if M.model == "beat" else (120, 124, 134, 255), 110 if M.model == "beat" else 0)
        plat(A, [49, 60, 59, 65])
        A.poly([(34, 31), (62, 33), (61, 39), (36, 38)], c if M.model in ("activa", "scoopy", "maxi") else c4(M.cat2))
        if M.model == "activa":
            A.rect([47, 33, 58, 36], LAMPU, 170)
        A.rect([59, 34, 62, 36], SEN, 110)
        A.rect([30, 31, 35, 34], HITAM)
        A.rect([61, 32, 66, 35], HITAM)
        A.rect([62, 31, 65, 34], c4(P.kulit))
        A.rect([33, 31, 36, 33], c4(P.kulit))
        for sx, ex in ((33, 30), (63, 66)):
            A.line([(sx, 31), (ex, 21)], (54, 54, 62, 255))
            if M.model == "scoopy":
                A.ell([ex - 3, 15, ex + 3, 21], KROM)
            else:
                A.ell([ex - 3, 15, ex + 3, 21], (34, 36, 44, 255))
                A.d.arc([ex - 3, 15, ex + 3, 21], 180, 320, fill=KROM)
        A.outline()
        frames.append(A)
    return frames


def tiga_perempat_belakang(M, n=4):
    """Membelakangi kamera ke kanan (sedang berbelok dari samping menjauhi kamera)."""
    frames = []
    P = M.pengendara
    c, cg, ct = c4(M.cat), mul(M.cat, .72), mul(M.cat, 1.4)
    for f in range(n):
        bob = GETAR[(f * 2 + 1) % 8]
        A = Art(72, 88)
        A.ell([51, 68, 59, 87], BAN)                                                  # roda depan (jauh)
        A.line([(54, 60), (55, 72)], (60, 60, 70, 255), 2)
        A.poly([(46, 40), (58, 36), (64, 40), (62, 60), (52, 64)], cg)                 # punggung dek depan
        A.rect([50, 30, 66, 33], HITAM)                                                 # setang
        A.rect([63, 29, 66, 32], c4(P.kulit))
        A.line([(64, 30), (66, 19)], (54, 54, 62, 255))
        A.ell([63, 14, 69, 20], (34, 36, 44, 255))
        if M.model == "maxi":
            A.poly([(52, 34), (56, 16), (64, 18), (62, 36)], KACA)
        pengendara_34(A, P, bob, cx=36, belakang=True)
        if P.bonceng:
            pengendara_34(A, P.bonceng, GETAR[(f * 2 + 4) % 8] + 4, cx=28, belakang=True)
        A.ell([10, 64, 24, 87], BAN)                                                  # roda belakang (dekat)
        A.line([(17, 66), (17, 86)], BAN2)
        if M.model != "listrik":
            A.poly([(22, 62), (30, 60), (32, 68), (24, 70)], KROM if M.model == "scoopy" else GELAP)
        if M.model == "scoopy":
            A.ell([4, 48, 40, 70], c)
        elif M.model == "listrik":
            A.poly([(2, 46), (14, 44), (40, 50), (42, 62), (34, 68), (14, 66), (4, 58)], c)
            A.line([(10, 74), (14, 54)], (214, 50, 40, 255), 2)
            A.line([(24, 74), (26, 56)], (214, 50, 40, 255), 2)
        else:
            A.poly([(4, 54), (12, 48), (38, 50), (44, 60), (38, 70), (12, 70), (5, 64)], c)
        A.poly([(4, 54), (12, 48), (38, 50), (35, 53), (12, 52)], ct)
        A.poly([(4, 54), (16, 52), (16, 68), (5, 64)], cg)                             # sisi belakang (gelap)
        A.d.rounded_rectangle([12, 44, 40, 50], 3, fill=c4(M.jok))
        A.rect([5, 55, 14, 58], REM, 160)
        A.rect([4, 60, 6, 62], SEN, 110)
        plat(A, [5, 61, 15, 66])
        if M.model in ("beat", "maxi"):
            A.line([(16, 60), (40, 60)], c4(M.cat2), 2)
        A.outline()
        frames.append(A)
    return frames


# ---------------------------------------------------------------- daftar varian
JAS_MERAH = Pengendara(baju=(150, 40, 48), celana=(44, 46, 60), helm=(40, 40, 46))
JAS_BIRU = Pengendara(baju=(40, 62, 112), celana=(52, 50, 58), helm=(226, 224, 216))
JAS_KUNING = Pengendara(baju=(214, 184, 54), celana=(40, 40, 50), helm=(30, 30, 34),
                        bonceng=Pengendara(baju=(196, 60, 56), celana=(60, 50, 70), helm=(230, 226, 220),
                                           helm_jenis="terbuka", hijab=(40, 88, 104), kulit=(196, 142, 104)))
JAS_HITAM = Pengendara(baju=(48, 48, 58), celana=(44, 46, 60), helm=(150, 40, 40))
OJOL = Pengendara(baju=(46, 140, 70), jenis="jaket", celana=(40, 40, 48), helm=(46, 140, 70), kotak=(46, 140, 70))
IBU = Pengendara(baju=(148, 70, 122), jenis="jaket", celana=(60, 50, 70), helm=(230, 226, 220), helm_jenis="terbuka",
                 hijab=(40, 88, 104), kulit=(196, 142, 104))
BAPAK = Pengendara(baju=(90, 110, 150), jenis="jaket", celana=(70, 64, 56), helm=(220, 220, 214), helm_jenis="terbuka",
                   kulit=(160, 108, 76))
MAHASISWA = Pengendara(baju=(70, 74, 84), jenis="jaket", celana=(48, 58, 86), helm=(200, 50, 50), helm_jenis="terbuka",
                       ransel=(50, 60, 90))

VARIAN = {
    "activa_biru": Motor("activa", (40, 74, 150), (120, 130, 150), pengendara=JAS_MERAH),
    "activa_abu": Motor("activa", (120, 124, 132), (70, 74, 84), pengendara=BAPAK),
    "scoopy_krem": Motor("scoopy", (214, 196, 156), (150, 110, 70), jok=(130, 80, 50), pengendara=IBU),
    "scoopy_mint": Motor("scoopy", (124, 186, 170), (226, 226, 216), jok=(70, 50, 44), pengendara=MAHASISWA),
    "listrik_merah": Motor("listrik", (196, 40, 40), (34, 32, 40), pengendara=JAS_BIRU),
    "listrik_putih": Motor("listrik", (226, 226, 222), (40, 40, 46), pengendara=OJOL),
    "beat_putih": Motor("beat", (230, 230, 226), (40, 120, 200), pengendara=MAHASISWA),
    "beat_hitam": Motor("beat", (44, 44, 50), (200, 50, 50), pengendara=JAS_KUNING),
    "maxi_hitam": Motor("maxi", (44, 44, 50), (170, 140, 70), pengendara=JAS_HITAM),
    "maxi_abu": Motor("maxi", (100, 104, 112), (44, 44, 50), pengendara=OJOL),
}


def lembar(M):
    """Nama jenis -> (frames Art, fps) untuk satu varian."""
    return {
        "samping": (samping(M), 12),
        "depan": (depan(M), 8),
        "34": (tiga_perempat(M), 8),
        "34_belakang": (tiga_perempat_belakang(M), 8),
        "belakang": (belakang(M), 8),
        "parkir": ([parkir(M)], 0),
    }
