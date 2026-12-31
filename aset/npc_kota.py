"""NPC baru dengan karakter.py + animasi_npc.py (gaya sama dengan pemeran lama).

dekor()  : NPC pengisi keramaian kota. Tiap NPC: jalan 8f + diam 2f (seperti bu_sari_diam / joko_diam).
           Diajak bicara: menoleh (sprite dicerminkan) dan satu kalimat.
utama()  : NPC mencolok untuk interaksi lebih dalam, dengan animasi kegiatan sendiri.
"""
import math
import random


import animasi_npc as AN
import karakter as K
from karakter import Look

KULIT = [(196, 142, 104), (186, 130, 94), (176, 122, 88), (160, 106, 74), (150, 100, 70), (200, 148, 112)]
RAMBUT = [(28, 22, 30), (34, 24, 28), (60, 40, 30), (24, 20, 24)]
UBAN = (200, 196, 190)
KAOS = [(206, 200, 188), (60, 92, 150), (170, 52, 46), (90, 120, 80), (230, 190, 60), (52, 52, 62), (120, 80, 140),
        (210, 130, 70), (90, 150, 170)]
KEMEJA = [(80, 110, 150), (208, 190, 150), (120, 140, 110), (170, 110, 100), (230, 228, 222)]
JAKET = [(84, 98, 76), (50, 56, 80), (100, 70, 56), (140, 44, 44), (70, 70, 84)]
CELANA = [(48, 58, 86), (54, 66, 94), (66, 62, 70), (40, 42, 54), (100, 90, 74)]
DASTER = [(148, 70, 122), (60, 120, 150), (190, 110, 80), (120, 140, 70), (90, 70, 140)]
HIJAB = [(40, 88, 104), (120, 52, 64), (200, 190, 170), (40, 40, 50), (110, 90, 150), (180, 120, 60)]
PONCO = [(214, 184, 54), (60, 110, 190), (196, 60, 56), (60, 150, 90), (60, 60, 72), (230, 120, 50)]
PAYUNG = [(58, 84, 140), (176, 50, 60), (40, 40, 48), (60, 130, 96), (200, 160, 60), (120, 70, 140)]
SARUNG = [(66, 54, 86), (52, 80, 70), (90, 60, 50), (60, 70, 100)]


def dekor_satu(i):
    """NPC dekorasi ke-i (acak tapi tetap). Mengembalikan (nama, Look, bawaan) dengan bawaan: None/'kresek'/'hp'."""
    r = random.Random(500 + i)
    jenis = ["bapak", "ibu", "pemuda", "pemudi", "anak", "jas_hujan", "kakek", "nenek", "pekerja", "ibu", "pemuda",
             "bapak"][i % 12]
    sk = r.choice(KULIT)
    shape = r.choice(["oval", "bulat", "kotak", "lonjong"])
    bawa = None
    if jenis == "bapak":
        top = r.choice(["kaos", "kemeja", "batik"])
        L = Look(height=r.choice([70, 72, 74]), shape=shape, jaw=r.random(), nose=r.uniform(.9, 1.3),
                 hair=r.choice(["pendek", "belah", "topi", "peci"]), hair_col=r.choice(RAMBUT), top=top,
                 top_col=r.choice(KAOS if top == "kaos" else KEMEJA), accent=r.choice([(214, 170, 88), (40, 90, 150)]),
                 bottom=r.choice(["jeans", "jeans", "sarung"]), bottom_col=r.choice(CELANA),
                 shoe="sandal", belly=r.choice([0, .4, .9]), width=r.choice([1.0, 1.1]), mustache=r.random() < .4,
                 skin=sk, extra=dict(rambut=r.choice(RAMBUT)))
        if L.bottom == "sarung":
            L.bottom_col = r.choice(SARUNG)
            L.extra["sarung_rapi"] = True
    elif jenis == "ibu":
        d = r.choice(DASTER)
        L = Look(height=r.choice([64, 66, 68]), shape=r.choice(["bulat", "oval"]), nose=r.uniform(.7, 1.0),
                 hair="hijab", hair_col=r.choice(HIJAB), top=r.choice(["daster", "kemeja", "kebaya"]), top_col=d,
                 inner_col=(236, 228, 214), bottom="rok", bottom_col=r.choice([d, (52, 48, 66), (70, 60, 50)]),
                 shoe="sandal", belly=r.choice([.2, .5, .8]), width=r.choice([1.0, 1.1]), skin=sk,
                 accent=(220, 190, 90))
    elif jenis == "pemuda":
        top = r.choice(["kaos", "jaket", "jaket"])
        L = Look(height=r.choice([71, 73, 75, 77]), shape=shape, jaw=r.random() * .6, nose=r.uniform(.8, 1.1),
                 hair=r.choice(["acak", "jabrik", "belah", "kupluk", "keriting"]), hair_col=r.choice(RAMBUT),
                 top=top, top_col=r.choice(JAKET if top == "jaket" else KAOS), inner_col=r.choice(KAOS[:3]),
                 bottom=r.choice(["jeans", "jeans", "pendek"]), bottom_col=r.choice(CELANA),
                 shoe=r.choice(["sepatu", "sandal"]), shoe_col=r.choice([(196, 190, 178), (40, 40, 46)]),
                 bag=r.choice([None, (124, 84, 54), (50, 60, 80)]), stubble=r.random() < .3,
                 skin=sk, accent=r.choice(KAOS), extra=dict(logo=r.random() < .5, kupluk=r.choice(JAKET)))
    elif jenis == "pemudi":
        hij = r.random() < .5
        L = Look(height=r.choice([64, 66, 68]), shape="oval", nose=.8, chin=.2,
                 hair="hijab" if hij else r.choice(["kuncir", "panjang"]),
                 hair_col=r.choice(HIJAB) if hij else r.choice(RAMBUT), top=r.choice(["kemeja", "kaos", "jaket"]),
                 top_col=r.choice(KEMEJA + KAOS[:4]), inner_col=(230, 228, 222),
                 bottom=r.choice(["rok", "jeans"]), bottom_col=r.choice([(70, 80, 110), (40, 40, 50), (150, 140, 120)]),
                 shoe="sepatu", shoe_col=r.choice([(30, 30, 34), (220, 216, 206)]), skin=sk,
                 bag=r.choice([None, (150, 90, 60)]), extra=dict(pendek=r.random() < .5))
    elif jenis == "anak":
        L = Look(height=r.choice([48, 50, 54]), head=1.25, shape="bulat", nose=.6,
                 hair=r.choice(["pendek", "acak", "kuncir"]), hair_col=r.choice(RAMBUT), top="kaos",
                 top_col=r.choice(KAOS), bottom="pendek", bottom_col=r.choice([(160, 40, 40), (40, 60, 120), (60, 60, 60)]),
                 shoe="sandal", width=.95, skin=sk)
    elif jenis == "jas_hujan":
        pc = r.choice(PONCO)
        L = Look(height=r.choice([68, 72, 74]), shape=shape, jaw=r.random(), nose=r.uniform(.8, 1.2), hair="tudung",
                 top="ponco", top_col=pc, bottom="jeans", bottom_col=r.choice(CELANA),
                 shoe=r.choice(["bot", "sandal"]), shoe_col=(40, 40, 46), skin=sk, extra=dict(ayun=r.choice([-1, 0, 1])))
    elif jenis == "kakek":
        L = Look(height=r.choice([64, 66, 68]), head=1.05, shape="lonjong", chin=.4, nose=r.uniform(1.1, 1.5),
                 hair=r.choice(["peci", "botak"]), hair_col=UBAN, top=r.choice(["koko", "kemeja", "kutang"]),
                 top_col=r.choice([(230, 228, 222), (208, 190, 150), (150, 170, 150)]), inner_col=(200, 196, 186),
                 bottom="sarung", bottom_col=r.choice(SARUNG), accent=(150, 50, 50), shoe="sandal", width=.9,
                 hunch=.35, wrinkle=True, skin=r.choice(KULIT[2:]), extra=dict(rambut=UBAN, sarung_rapi=True))
    elif jenis == "nenek":
        L = Look(height=r.choice([60, 62]), head=1.05, shape="lonjong", chin=.3, nose=1.2, hair="hijab",
                 hair_col=r.choice([(220, 214, 200), (110, 90, 150), (40, 40, 50)]), top="kebaya",
                 top_col=r.choice(DASTER), inner_col=(236, 228, 214), bottom="jarik", bottom_col=(110, 76, 44),
                 accent=(60, 40, 26), shoe="sandal", hunch=.45, wrinkle=True, skin=r.choice(KULIT[2:]))
    else:   # pekerja
        L = Look(height=r.choice([72, 74]), shape="kotak", jaw=.8, nose=1.1, hair=r.choice(["pendek", "topi"]),
                 hair_col=r.choice(RAMBUT), top="kemeja", top_col=r.choice([(90, 100, 120), (110, 90, 70), (70, 90, 70)]),
                 bottom="jeans", bottom_col=(52, 50, 48), shoe="sepatu", shoe_col=(40, 36, 34), stubble=True,
                 bag=(70, 60, 50), skin=sk, accent=(60, 60, 70), extra=dict(rambut=r.choice(RAMBUT)))
    k = r.random()
    if jenis not in ("anak", "jas_hujan") and k < .27:
        L.extra["payung"] = r.choice(PAYUNG)
    elif jenis in ("pemuda", "pemudi") and k < .6:
        bawa = "hp"
    elif jenis in ("ibu", "bapak", "kakek", "nenek") and k < .75:
        bawa = "kresek"
        L.extra["kresek_col"] = r.choice([(30, 30, 34), (220, 216, 206), (190, 50, 50)])
    return f"{jenis}_{i:02d}", L, bawa


def dekor(n=24):
    """Nama -> {anim: frames} untuk NPC dekorasi."""
    out = {}
    for i in range(n):
        nama, L, bawa = dekor_satu(i)
        jalan = AN.jalan_bawa(L, bawa) if bawa else [K.person(L, "walk", 2 * math.pi * f / 8) for f in range(8)]
        out[nama] = {"jalan": jalan, "diam": [K.person(L, "idle", b, blink=(b == 1)) for b in (0, 1)]}
    return out


# ---------------------------------------------------------------- NPC utama
def pemeran_utama():
    c = {}
    c["hansip"] = Look(height=73, shape="kotak", jaw=.9, nose=1.2, hair="pet", top="kemeja", top_col=(78, 96, 62),
                       bottom="jeans", bottom_col=(66, 80, 54), shoe="bot", shoe_col=(30, 28, 32), belly=.5,
                       width=1.1, mustache=True, skin=(160, 106, 74),
                       extra=dict(pet=(70, 88, 56), sarung_bahu=(140, 60, 56)))
    c["tukang_parkir"] = Look(height=70, shape="oval", jaw=.5, nose=1.1, hair="topi", top="rompi",
                              top_col=(236, 112, 34), inner_col=(60, 60, 70), bottom="jeans", bottom_col=(50, 50, 60),
                              shoe="sandal", stubble=True, skin=(150, 100, 70), accent=(30, 30, 36),
                              extra=dict(rambut=(30, 24, 28)))
    c["pengamen"] = Look(height=72, shape="lonjong", jaw=.2, nose=1.0, hair="panjang", hair_col=(30, 24, 26),
                         top="kaos", top_col=(40, 40, 46), accent=(200, 60, 60), bottom="jeans",
                         bottom_col=(60, 72, 110), shoe="sandal", stubble=True, skin=(170, 116, 82),
                         extra=dict(logo=True))
    c["mbok_jamu"] = Look(height=64, shape="bulat", nose=.8, hair="kuncir", hair_col=(26, 20, 22), top="kebaya",
                          top_col=(220, 150, 60), inner_col=(250, 236, 200), bottom="jarik", bottom_col=(120, 76, 40),
                          accent=(60, 36, 24), shoe="sandal", belly=.3, skin=(186, 130, 92),
                          extra=dict(bakul=(176, 150, 100)))
    c["anak_jas_hujan"] = Look(height=50, head=1.25, shape="bulat", nose=.6, hair="tudung", top="ponco",
                               top_col=(240, 200, 40), bottom="pendek", bottom_col=(40, 60, 120), shoe="bot",
                               shoe_col=(200, 50, 50), width=.95, skin=(186, 130, 94))
    c["pak_haji"] = Look(height=70, shape="bulat", jaw=.7, nose=1.2, hair="peci", hair_col=UBAN, top="koko",
                         top_col=(236, 234, 228), inner_col=(200, 196, 186), bottom="sarung", bottom_col=(50, 70, 60),
                         accent=(30, 44, 36), shoe="sandal", belly=.4, width=1.05, mustache=True, wrinkle=True,
                         skin=(150, 100, 70), extra=dict(rambut=UBAN, payung=(32, 32, 38), sarung_rapi=True))
    c["nenek_tongkat"] = Look(height=58, head=1.05, shape="lonjong", chin=.5, nose=1.3, hair="hijab",
                              hair_col=(220, 214, 200), top="kebaya", top_col=(110, 70, 100), inner_col=(236, 228, 214),
                              bottom="jarik", bottom_col=(90, 60, 40), accent=(160, 120, 60), shoe="sandal",
                              hunch=.7, wrinkle=True, skin=(160, 110, 80))
    c["ojol"] = Look(height=74, shape="oval", jaw=.4, nose=1.0, hair="acak", top="jaket", top_col=(46, 140, 70),
                     inner_col=(40, 40, 46), bottom="jeans", bottom_col=(40, 40, 48), shoe="sepatu",
                     shoe_col=(40, 40, 44), skin=(176, 120, 86), bag=(40, 40, 46))
    return c


def utama():
    C = pemeran_utama()
    jalan = lambda L: [K.person(L, "walk", 2 * math.pi * f / 8) for f in range(8)]
    diam = lambda L: [K.person(L, "idle", b, blink=(b == 1)) for b in (0, 1)]
    return {
        "hansip": {"jalan": AN.hansip_ronda(C["hansip"]), "diam": diam(C["hansip"]),
                   "kentongan": AN.hansip_kentongan(C["hansip"])},
        "tukang_parkir": {"jalan": jalan(C["tukang_parkir"]), "diam": diam(C["tukang_parkir"]),
                          "atur": AN.parkir_atur(C["tukang_parkir"])},
        "pengamen": {"diam": diam(C["pengamen"]), "genjreng": AN.pengamen_genjreng(C["pengamen"])},
        "mbok_jamu": {"jalan": jalan(C["mbok_jamu"]), "diam": diam(C["mbok_jamu"]), "tuang": AN.jamu_tuang(C["mbok_jamu"])},
        "anak_jas_hujan": {"jalan": jalan(C["anak_jas_hujan"]), "diam": diam(C["anak_jas_hujan"]),
                           "lompat": AN.anak_lompat(C["anak_jas_hujan"])},
        "pak_haji": {"jalan": jalan(C["pak_haji"]), "diam": diam(C["pak_haji"])},
        "nenek_tongkat": {"jalan": AN.nenek_jalan(C["nenek_tongkat"]),
                          "diam": [K.person(C["nenek_tongkat"], "idle", b, blink=(b == 1),
                                            hold=AN.ik(K.rig(C["nenek_tongkat"], "idle", b), C["nenek_tongkat"],
                                                       AN.rel(K.rig(C["nenek_tongkat"], "idle", b), "sh", 11, 18), 1),
                                            props=[lambda im, R: AN.tongkat(R["tangan"], 3)(im, R)]) for b in (0, 1)]},
        "ojol": {"jalan": jalan(C["ojol"]), "diam": diam(C["ojol"]), "telepon": AN.telepon(C["ojol"])},
    }
