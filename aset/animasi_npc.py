"""Animasi kegiatan NPC (loop), dibangun di atas rig karakter.py.

Setiap fungsi mengembalikan daftar frame RGBA 48x92 (telapak di y=89, menghadap kanan).
Lengan digerakkan dengan IK dua ruas ke titik sasaran; benda di tangan digambar sebagai props.
Piksel layar HP memakai warna SCREEN agar bisa dijadikan peta emisi.
"""
import math

from PIL import ImageDraw

import karakter as K
from karakter import add, ell, mul, part, poly, taper

SCREEN = (196, 232, 255, 255)


# ---------------------------------------------------------------- bantu
def ik(R, L, target, bend=1):
    """Siku & tangan untuk menjangkau target dari bahu (lengan atas H*.155, bawah H*.14)."""
    H = L.height
    S = (R["sh"][0], R["sh"][1] + 1)
    ua, fa = H * .155, H * .14
    dx, dy = target[0] - S[0], target[1] - S[1]
    d = max(abs(ua - fa) + .5, min(ua + fa - .3, math.hypot(dx, dy)))
    base = math.atan2(dy, dx)
    a = math.acos(max(-1, min(1, (ua * ua + d * d - fa * fa) / (2 * ua * d))))
    ang = base + bend * a
    el = (S[0] + ua * math.cos(ang), S[1] + ua * math.sin(ang))
    hand = (S[0] + d * math.cos(base), S[1] + d * math.sin(base))
    return el, hand


def mouth(R, L):
    hh = R["hh"]
    x, y = R["hc"]
    return x + hh * .5 * .9 * .82, y + hh * .5 * .5


def lerp(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def ease(t):
    return .5 - .5 * math.cos(math.pi * max(0, min(1, t)))


def rel(R, key, dx, dy):
    return R[key][0] + dx, R[key][1] + dy


# ---------------------------------------------------------------- benda di tangan
def gelas(hand, tilt=0):
    def f(im, R):
        x, y = hand
        part(im, poly([(x - 1, y - 4), (x + 3, y - 4), (x + 3 + tilt, y + 1), (x - 1 + tilt, y + 1)]), (226, 220, 206))
        part(im, poly([(x, y - 2), (x + 2, y - 2), (x + 2 + tilt, y), (x + tilt, y)]), (96, 54, 30), True)
    return f


def kresek(hand, c=(30, 30, 34)):
    def f(im, R):
        x, y = hand
        part(im, poly([(x - 1, y), (x + 2, y), (x + 4, y + 7), (x + 1, y + 9), (x - 3, y + 8), (x - 3, y + 3)]), c)
        ImageDraw.Draw(im).line([(x - 1, y + 4), (x + 2, y + 5)], fill=mul(c, 1.6))
    return f


def hp(hand, scroll=0, up=False):
    def f(im, R):
        x, y = hand
        part(im, poly([(x - 1, y - 4), (x + 2, y - 4), (x + 2, y + 1), (x - 1, y + 1)]), (24, 24, 30), True)
        d = ImageDraw.Draw(im)
        d.rectangle([x - (0 if up else 1), y - 3, x + 1, y], fill=SCREEN)
        d.point((int(x), int(y - 3 + scroll % 3)), fill=(120, 170, 220, 255))
    return f


def garpu(hand, mie=True):
    def f(im, R):
        x, y = hand
        d = ImageDraw.Draw(im)
        d.line([(x, y), (x + 3, y - 4)], fill=(200, 200, 206, 255))
        if mie:
            for k in range(3):
                d.line([(x + 3 + k * .6, y - 4), (x + 2 + k, y + 2 + k)], fill=(236, 200, 90, 255))
    return f


def mangkuk(p):
    def f(im, R):
        x, y = p
        part(im, lambda d: d.pieslice([x - 5, y - 4, x + 5, y + 4], 0, 180, fill=255), (220, 214, 200))
        ImageDraw.Draw(im).line([(x - 4, y), (x + 4, y)], fill=(236, 200, 90, 255))
    return f


def kunci(hand, a):
    def f(im, R):
        x, y = hand
        ex, ey = x + math.cos(a) * 8, y + math.sin(a) * 8
        d = ImageDraw.Draw(im)
        d.line([(x, y), (ex, ey)], fill=(168, 170, 178, 255), width=2)
        d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], outline=(190, 192, 200, 255))
    return f


def sendok_sayur(hand, depth):
    def f(im, R):
        x, y = hand
        d = ImageDraw.Draw(im)
        bx, by = x + 4, y + 9 + depth
        d.line([(x, y), (bx, by)], fill=(176, 178, 184, 255))
        d.ellipse([bx - 2, by - 1, bx + 2, by + 2], fill=(150, 152, 160, 255))
    return f


def kipas(hand, a):
    def f(im, R):
        x, y = hand
        c, s_ = math.cos(a), math.sin(a)
        pts = [(x + c * 2 - s_ * 3, y + s_ * 2 + c * 3), (x + c * 9 - s_ * 4, y + s_ * 9 + c * 4),
               (x + c * 9 + s_ * 4, y + s_ * 9 - c * 4), (x + c * 2 + s_ * 3, y + s_ * 2 - c * 3)]
        part(im, poly(pts), (196, 164, 104))
        d = ImageDraw.Draw(im)
        d.line([(x, y), (x + c * 3, y + s_ * 3)], fill=(120, 86, 50, 255))
        for k in (4, 7):
            d.line([(x + c * k - s_ * 3, y + s_ * k + c * 3), (x + c * k + s_ * 3, y + s_ * k - c * 3)],
                   fill=(150, 120, 70, 255))
    return f


def bola(p, squash=0):
    def f(im, R):
        x, y = p
        part(im, ell([x - 3, y - 3 + squash, x + 3, y + 3]), (220, 70, 50))
        ImageDraw.Draw(im).line([(x - 2, y), (x + 2, y)], fill=(250, 240, 220, 255))
    return f


# ---------------------------------------------------------------- animasi
def bu_sari_melayani(L):
    """Mengambil barang di etalase lalu menyodorkan kantong ke pembeli. 10 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    rest = rel(R, "sh", H * .06, H * .27)
    reach = rel(R, "sh", H * .27, H * .2)
    give = rel(R, "sh", H * .3, H * .04)
    keys = [rest, lerp(rest, reach, .5), reach, reach, lerp(reach, give, .5), give, give, lerp(give, rest, .5), rest, rest]
    bag = [False, False, False, True, True, True, True, False, False, False]
    out = []
    for i, tg in enumerate(keys):
        hold = ik(R, L, tg, 1)
        pr = [kresek(hold[1])] if bag[i] else []
        nod = (0, 1) if i in (2, 3) else (0, 0)
        out.append(K.person(L, "idle", i % 2 * 0, blink=(i == 8), hold=hold, props=pr, head_off=nod))
    return out


def ngopi_duduk(L, n_rest=4):
    """Duduk, mengangkat gelas kopi ke mulut, menyeruput, menurunkan. 8 + n_rest frame."""
    R = K.rig(L, "sit", 0)
    H = L.height
    lap = rel(R, "hip", H * .2, -H * .05)
    mo = mouth(R, L)
    sip = (mo[0] + 2, mo[1] + 2)
    seq = [0, 0, .35, .75, 1, 1, .7, .3] + [0] * n_rest
    out = []
    back = ik(R, L, rel(R, "hip", H * .14, -H * .01), 1)
    for i, t in enumerate(seq):
        tg = lerp(lap, sip, ease(t))
        hold = ik(R, L, tg, 1)
        out.append(K.person(L, "sit", 0, blink=(i == len(seq) - 2), hold=hold, hold_back=back,
                            props=[gelas(hold[1], tilt=-1 if t >= 1 else 0)], head_off=(0, -1) if t >= 1 else (0, 0)))
    return out


def main_hp_duduk(L):
    """Duduk menunduk ke HP, ibu jari menggulir. 6 frame."""
    R = K.rig(L, "sit", 0)
    H = L.height
    tg = rel(R, "sh", H * .2, H * .14)
    out = []
    for i in range(6):
        hold = ik(R, L, (tg[0], tg[1] + (i % 3 == 1)), 1)
        back = ik(R, L, (tg[0] - 2, tg[1] + 1), 1)
        out.append(K.person(L, "sit", 0, blink=(i == 4), hold=hold, hold_back=back,
                            props=[hp(hold[1], scroll=i)], head_off=(1, 1)))
    return out


def makan_mie_duduk(L):
    """Duduk makan mi dari mangkuk di meja: garpu naik ke mulut lalu turun. 8 frame."""
    R = K.rig(L, "sit", 0)
    H = L.height
    bowl = rel(R, "sh", H * .3, H * .26)
    low = (bowl[0] - 1, bowl[1] - 3)
    mo = mouth(R, L)
    seq = [0, 0, .5, 1, 1, .5, 0, 0]
    out = []
    back = ik(R, L, (bowl[0] - 4, bowl[1] - 1), 1)
    for i, t in enumerate(seq):
        tg = lerp(low, (mo[0] + 1, mo[1] + 3), ease(t))
        hold = ik(R, L, tg, 1)
        out.append(K.person(L, "sit", 0, blink=(i == 6), hold=hold, hold_back=back,
                            under=[mangkuk(bowl)], props=[garpu(hold[1], mie=t > .2)],
                            head_off=(1, 2) if t == 0 else (0, 0)))
    return out


def montir_kunci(L):
    """Jongkok memutar kunci pas di mesin motor. 6 frame."""
    R = K.rig(L, "squat", 0)
    H = L.height
    base = rel(R, "sh", H * .3, H * .12)
    out = []
    for i in range(6):
        a = -.9 + .5 * math.sin(i / 6 * 2 * math.pi)
        tg = (base[0] + math.cos(i / 6 * 2 * math.pi) * 1.5, base[1] + math.sin(i / 6 * 2 * math.pi) * 1.5)
        hold = ik(R, L, tg, 1)
        back = ik(R, L, (base[0] - 3, base[1] + 5), 1)
        out.append(K.person(L, "squat", 0, blink=(i == 3), hold=hold, hold_back=back, props=[kunci(hold[1], a)]))
    return out


def pedagang_aduk(L):
    """Pedagang bakso mengaduk kuah dengan sendok sayur, sesekali menoleh. 8 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    c = rel(R, "sh", H * .26, H * .2)
    out = []
    for i in range(8):
        a = i / 8 * 2 * math.pi
        tg = (c[0] + math.cos(a) * 3, c[1] + math.sin(a) * 1.5)
        hold = ik(R, L, tg, 1)
        back = ik(R, L, rel(R, "sh", H * .2, H * .28), 1)
        out.append(K.person(L, "idle", 0, blink=(i == 5), hold=hold, hold_back=back,
                            props=[sendok_sayur(hold[1], int(round(math.sin(a) * 2)))],
                            head_off=(0, 1) if i < 6 else (-1, 0)))
    return out


def mbah_kipas(L):
    """Jongkok sambil mengipas diri dengan kipas anyaman bambu. 6 frame."""
    R = K.rig(L, "squat", 0)
    H = L.height
    mo = mouth(R, L)
    out = []
    for i in range(6):
        ph = math.sin(i / 6 * 2 * math.pi)
        tg = (mo[0] + 5, mo[1] + 9 + ph * 2)
        hold = ik(R, L, tg, 1)
        back = ik(R, L, rel(R, "hip", H * .2, -H * .08), 1)
        out.append(K.person(L, "squat", 0, blink=(i == 2), hold=hold, hold_back=back,
                            props=[kipas(hold[1], -1.9 + ph * .6)]))
    return out


def anak_bola(L):
    """Anak memantulkan bola karet di gang. 6 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    hand_hi = rel(R, "sh", H * .24, H * .3)
    out = []
    for i in range(6):
        t = i / 6
        by = hand_hi[1] + 3 + (K.FOOT - 3 - hand_hi[1] - 3) * (1 - abs(1 - 2 * t))
        bx = hand_hi[0] + 2
        tg = (hand_hi[0], hand_hi[1] + (2 if i in (0, 5) else 0) - (2 if i in (2, 3) else 0))
        hold = ik(R, L, tg, 1)
        out.append(K.person(L, "idle", 0, blink=(i == 4), hold=hold,
                            props=[bola((bx, by), squash=1 if i == 3 else 0)], head_off=(1, 1 if i in (2, 3) else 0)))
    return out


def gadis_hp(L):
    """Berdiri menunggu sambil membaca HP, layar menyala. 6 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    tg = rel(R, "sh", H * .17, H * .16)
    out = []
    for i in range(6):
        hold = ik(R, L, (tg[0], tg[1] + (1 if i in (2, 3) else 0)), 1)
        back = ik(R, L, (tg[0] - 3, tg[1] + 2), 1)
        out.append(K.person(L, "idle", i // 3, blink=(i == 4), hold=hold, hold_back=back,
                            props=[hp(hold[1], scroll=i, up=True)], head_off=(1, 1)))
    return out


def semua(C):
    """Nama lembar -> frame."""
    return {
        "bu_sari_melayani": bu_sari_melayani(C["bu_sari"]),
        "pak_rt_ngopi": ngopi_duduk(C["pak_rt"]),
        "mas_kacamata_hp": main_hp_duduk(C["mas_kacamata"]),
        "pemuda_makan_mie": makan_mie_duduk(C["pemuda_jabrik"]),
        "montir_kunci": montir_kunci(C["montir"]),
        "joko_aduk_bakso": pedagang_aduk(C["joko"]),
        "mbah_kipas": mbah_kipas(C["mbah"]),
        "anak_bola": anak_bola(C["anak"]),
        "gadis_hp": gadis_hp(C["gadis"]),
    }


# ================================================================ NPC baru (lokasi kedua)
LAMPU = (255, 244, 214, 255)          # warna lampu kendaraan/senter: ikut menyala di peta emisi


def senter(hand):
    def f(im, R):
        x, y = hand
        part(im, poly([(x - 1, y - 2), (x + 5, y - 1), (x + 5, y + 1), (x - 1, y + 1)]), (40, 40, 48), True)
        ImageDraw.Draw(im).rectangle([x + 5, y - 1, x + 6, y + 1], fill=LAMPU)
    return f


def kentongan_pegang(hand):
    def f(im, R):
        x, y = hand
        part(im, poly([(x - 1, y - 9), (x + 3, y - 9), (x + 3, y + 5), (x - 1, y + 5)]), (168, 118, 68))
        ImageDraw.Draw(im).line([(x + 1, y - 6), (x + 1, y + 2)], fill=(52, 34, 22, 255), width=1)
    return f


def pemukul(hand, a):
    def f(im, R):
        x, y = hand
        d = ImageDraw.Draw(im)
        d.line([(x, y), (x + math.cos(a) * 9, y + math.sin(a) * 9)], fill=(196, 150, 96, 255), width=2)
        d.point((int(x + math.cos(a) * 9), int(y + math.sin(a) * 9)), fill=(110, 76, 46, 255))
    return f


def peluit(R):
    nk = R["neck"]
    d = ImageDraw.Draw
    return lambda im, R_: (d(im).line([(nk[0] - 1, nk[1] + 1), (nk[0] + 3, nk[1] + 7)], fill=(30, 30, 36, 255)),
                           d(im).rectangle([nk[0] + 3, nk[1] + 7, nk[0] + 4, nk[1] + 8], fill=(220, 220, 214, 255)))


def gitar(R, L):
    """Gitar kecil (ukulele) dipeluk di depan perut, leher gitar ke kiri-atas."""
    def f(im, R_):
        hx, hy = R["hip"]
        H = L.height
        cx, cy = hx + 4, hy - H * .07
        part(im, ell([cx - 7, cy - 5, cx + 5, cy + 5]), (176, 118, 62))
        part(im, ell([cx - 2, cy - 7, cx + 6, cy + 1]), (176, 118, 62))
        d = ImageDraw.Draw(im)
        d.ellipse([cx - 2, cy - 3, cx + 1, cy], fill=(40, 26, 20, 255))
        d.line([(cx + 3, cy - 4), (cx + 14, cy - 14)], fill=(80, 52, 34, 255), width=2)
        d.line([(cx - 5, cy + 1), (cx + 13, cy - 13)], fill=(220, 210, 180, 255))
    return f


def tongkat(hand, dx=4):
    def f(im, R):
        x, y = hand
        ImageDraw.Draw(im).line([(x, y - 1), (x + dx, K.FOOT + 1)], fill=(140, 96, 56, 255), width=2)
        ImageDraw.Draw(im).line([(x - 2, y - 1), (x + 1, y - 2)], fill=(140, 96, 56, 255), width=2)
    return f


def botol(hand, tilt):
    def f(im, R):
        x, y = hand
        c, s_ = math.cos(tilt), math.sin(tilt)
        pts = [(x - s_ * 1.5, y + c * 1.5), (x + c * 7 - s_ * 1.5, y + s_ * 7 + c * 1.5),
               (x + c * 7 + s_ * 1.5, y + s_ * 7 - c * 1.5), (x + s_ * 1.5, y - c * 1.5)]
        part(im, poly(pts), (210, 150, 60))
        if tilt > .3:                                    # aliran jamu
            ImageDraw.Draw(im).line([(x + c * 8, y + s_ * 8), (x + c * 8, y + s_ * 8 + 4)], fill=(190, 120, 40, 255))
    return f


def percik(x, y, k):
    def f(im, R):
        d = ImageDraw.Draw(im)
        for i in (-1, 1):
            for j in range(2):
                px, py = int(x + i * (4 + k * 3 + j * 2)), int(y - 1 - (2 - k) * 2 - j * 2)
                d.rectangle([px, py, px + 1, py + 1], fill=(170, 200, 236, 255))
        d.line([(x - 7 - k * 2, y + 1), (x + 8 + k * 2, y + 1)], fill=(120, 150, 190, 255))
    return f


def hansip_kentongan(L):
    """Hansip memukul kentongan di depan dada. 6 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    out = []
    back = ik(R, L, rel(R, "sh", H * .27, H * .12), 1)
    for i in range(6):
        hit = i in (1, 4)
        tg = rel(R, "sh", H * (.16 if hit else .12), H * (.2 if hit else .1))
        hold = ik(R, L, tg, 1)
        out.append(K.person(L, "idle", 0, blink=(i == 3), hold=hold, hold_back=back,
                            props=[kentongan_pegang(back[1]), pemukul(hold[1], .15 if hit else -1.1)]))
    return out


def hansip_ronda(L):
    """Berjalan pelan menyorotkan senter ke depan. 8 frame."""
    out = []
    for i in range(8):
        ph = 2 * math.pi * i / 8
        R = K.rig(L, "walk", ph)
        hold = ik(R, L, rel(R, "sh", L.height * .26, L.height * .1), 1)
        out.append(K.person(L, "walk", ph, hold=hold, props=[senter(hold[1])]))
    return out


def parkir_atur(L):
    """Tukang parkir melambai mengatur motor keluar, peluit di leher. 8 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    out = []
    for i in range(8):
        a = math.sin(i / 8 * 2 * math.pi)
        tg = rel(R, "sh", H * (.27 + .03 * a), -H * (.06 + .09 * a))
        hold = ik(R, L, tg, 1)
        out.append(K.person(L, "idle", 0, blink=(i == 6), hold=hold, props=[peluit(R)], head_off=(0, 0)))
    return out


def pengamen_genjreng(L):
    """Pengamen memetik gitar kecil sambil mengangguk. 6 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    out = []
    back = ik(R, L, rel(R, "hip", H * .3, -H * .17), 1)
    for i in range(6):
        a = math.sin(i / 6 * 2 * math.pi)
        tg = rel(R, "hip", H * .06, -H * (.07 + .04 * a))
        hold = ik(R, L, tg, 1)
        out.append(K.person(L, "idle", i // 3, blink=(i == 4), hold=hold, hold_back=back, under=[gitar(R, L)],
                            head_off=(0, 1 if i in (1, 4) else 0)))
    return out


def jamu_tuang(L):
    """Mbok jamu menuang jamu dari botol ke gelas lalu menyodorkannya. 8 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    glass = rel(R, "sh", H * .24, H * .2)
    seq = [0, .5, 1, 1, 1, .5, 0, 0]
    out = []
    for i, t in enumerate(seq):
        hold = ik(R, L, glass if i < 6 else lerp(glass, rel(R, "sh", H * .32, H * .1), (i - 5) / 2), 1)
        bt = lerp(rel(R, "sh", H * .1, H * .2), (glass[0] - 4, glass[1] - 8), ease(t))
        back = ik(R, L, bt, 1)
        out.append(K.person(L, "idle", 0, blink=(i == 7), hold=hold, hold_back=back,
                            props=[gelas(hold[1]), botol(back[1], .2 + .9 * ease(t))], head_off=(0, 1)))
    return out


def anak_lompat(L):
    """Anak berjas hujan melompat-lompat di genangan: ancang-ancang, melayang (tangan naik), mendarat + cipratan. 8 frame."""
    from PIL import Image
    H = L.height
    seq = [(0, False, None), (1, False, None), (-4, True, None), (-8, True, None), (-9, True, None), (-6, True, None),
           (0, False, 1), (1, False, 0)]
    out = []
    for dy, naik, sp in seq:
        R = K.rig(L, "idle", 0)
        hold = ik(R, L, rel(R, "sh", H * .18, -H * .14), -1) if naik else None
        back = ik(R, L, rel(R, "sh", H * .08, -H * .16), -1) if naik else None
        props = [percik(24, K.FOOT, sp)] if sp is not None else []
        im = K.person(L, "idle", 0, hold=hold, hold_back=back)
        sh = Image.new("RGBA", im.size)
        sh.alpha_composite(im.crop((0, -dy, im.width, im.height - dy)) if dy > 0 else im.crop((0, -dy, im.width, im.height)), (0, 0))
        if dy > 0:                                       # ancang-ancang: badan turun 1 px, kaki tetap di tanah
            sh = Image.new("RGBA", im.size)
            sh.alpha_composite(im.crop((0, 0, im.width, K.FOOT - 6)), (0, dy))
            sh.alpha_composite(im.crop((0, K.FOOT - 6 + dy, im.width, im.height)), (0, K.FOOT - 6 + dy))
        for f in props:
            f(sh, R)
        out.append(sh)
    return out


def nenek_jalan(L):
    """Nenek bungkuk berjalan pelan bertongkat. 8 frame."""
    out = []
    for i in range(8):
        ph = 2 * math.pi * i / 8
        R = K.rig(L, "walk", ph)
        dx = 2 + 3 * math.sin(ph + math.pi / 2)
        hold = ik(R, L, rel(R, "sh", L.height * (.17 + .03 * math.sin(ph)), L.height * .3), 1)
        out.append(K.person(L, "walk", ph, hold=hold, props=[tongkat(hold[1], dx)]))
    return out


def telepon(L):
    """Menelepon: lengan jauh menempelkan HP ke telinga (di balik kepala), tangan dekat di pinggang. 6 frame."""
    R = K.rig(L, "idle", 0)
    H = L.height
    ear = (R["hc"][0] - 1, R["hc"][1] + 3)
    out = []

    def hp_telinga(im, R_):
        x, y = R_["hc"][0] - R_["hh"] * .05, R_["hc"][1] + 1
        part(im, poly([(x - 1, y - 3), (x + 1, y - 3), (x + 2, y + 4), (x, y + 4)]), (24, 24, 30), True)
        ImageDraw.Draw(im).point((int(x), int(y - 2)), fill=SCREEN)
    for i in range(6):
        back = ik(R, L, ear, -1)
        hold = ik(R, L, rel(R, "hip", H * .06, -H * .03), 1)
        out.append(K.person(L, "idle", i // 3, blink=(i == 2), hold=hold, hold_back=back, props=[hp_telinga],
                            head_off=(0, 1 if i in (3, 4) else 0)))
    return out


def jalan_bawa(L, jenis):
    """Jalan 8 frame membawa benda di tangan depan: 'kresek' (lengan berayun) atau 'hp' (lengan diam membaca HP)."""
    out = []
    for i in range(8):
        ph = 2 * math.pi * i / 8
        if jenis == "hp":
            R = K.rig(L, "walk", ph)
            hold = ik(R, L, rel(R, "sh", L.height * .17, L.height * .16), 1)
            out.append(K.person(L, "walk", ph, hold=hold, props=[hp(hold[1], scroll=i, up=True)], head_off=(1, 1)))
        else:
            c = L.extra.get("kresek_col", (30, 30, 34))
            out.append(K.person(L, "walk", ph, props=[lambda im, R, c=c: kresek(R["tangan"], c)(im, R)]))
    return out
