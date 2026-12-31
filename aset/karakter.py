"""Karakter semi-realistis dengan variasi bentuk kepala, wajah, badan, dan postur.
Frame 48x92, telapak di y=89, menghadap kanan. Pose: walk, idle, sit, squat, dan idle 3/4 (khusus figur depan-samping).
Atasan: kaos, kemeja, jaket, kutang, daster, batik, ponco (jas hujan), kebaya, koko, rompi (rompi parkir di atas kaos).
Bawahan: jeans, pendek, sarung, rok, jarik. Alas kaki: sepatu, sandal, bot.
Rambut/penutup kepala: pendek, acak, belah, keriting, panjang, kuncir, jabrik, uban, botak, hijab, peci, topi,
tudung (kerudung jas hujan), kupluk, pet (topi hansip).
"""
import math
from dataclasses import dataclass, field, replace

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FW, FH, FOOT = 48, 92, 89


def mul(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


def part(dst, draw, col, flat=False):
    m = Image.new("L", dst.size, 0)
    draw(ImageDraw.Draw(m))
    a = np.array(m) > 0
    if not a.any():
        return
    rgb = np.zeros(a.shape + (4,), np.uint8)
    rgb[a] = tuple(col[:3]) + (255,)
    if not flat:
        back = a & ~np.roll(a, 1, 1)
        back2 = a & ~np.roll(a, 2, 1)
        front = a & ~np.roll(a, -1, 1)
        top = a & ~np.roll(a, 1, 0)
        under = a & ~np.roll(a, -1, 0)
        rgb[back2] = mul(col, .8)
        rgb[back] = mul(col, .64)
        rgb[top & ~back] = mul(col, 1.12)
        rgb[front] = mul(col, 1.22)
        rgb[under & ~front] = mul(col, .74)
    dst.alpha_composite(Image.fromarray(rgb, "RGBA"))


def taper(a, b, wa, wb):
    def f(d):
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2
        cx, cy = math.cos(ang), math.sin(ang)
        d.polygon([(a[0] + cx * wa / 2, a[1] + cy * wa / 2), (b[0] + cx * wb / 2, b[1] + cy * wb / 2),
                   (b[0] - cx * wb / 2, b[1] - cy * wb / 2), (a[0] - cx * wa / 2, a[1] - cy * wa / 2)], fill=255)
        for p, w in ((a, wa), (b, wb)):
            d.ellipse([p[0] - w / 2 + .5, p[1] - w / 2 + .5, p[0] + w / 2 - .5, p[1] + w / 2 - .5], fill=255)
    return f


def poly(pts):
    return lambda d: d.polygon([tuple(p) for p in pts], fill=255)


def ell(b):
    return lambda d: d.ellipse(b, fill=255)


def rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


@dataclass
class Look:
    height: float = 74
    head: float = 1.0            # skala kepala
    shape: str = "oval"          # oval, bulat, kotak, lonjong
    jaw: float = 0.0             # 0 lancip .. 1 lebar
    chin: float = 0.0            # dagu maju
    nose: float = 1.0
    hair: str = "pendek"
    hair_col: tuple = (28, 22, 30)
    skin: tuple = (186, 130, 94)
    top: str = "kaos"            # kaos, kemeja, jaket, kutang, daster, batik, ponco, kebaya, koko, rompi
    top_col: tuple = (96, 112, 88)
    inner_col: tuple = (210, 204, 190)
    bottom: str = "jeans"        # jeans, pendek, sarung, rok, jarik
    bottom_col: tuple = (54, 66, 94)
    shoe: str = "sepatu"         # sepatu, sandal, bot
    shoe_col: tuple = (196, 190, 178)
    belly: float = 0.0
    width: float = 1.0
    hunch: float = 0.0
    bag: tuple = None
    glasses: bool = False
    mustache: bool = False
    stubble: bool = False
    wrinkle: bool = False
    accent: tuple = (200, 60, 50)
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------- rig samping
def rig(L, pose, ph):
    H = L.height
    T, S = H * .245, H * .245
    cx = 23.0

    def angles(p):
        if pose == "walk":
            return math.sin(p) * .44, max(0.0, math.cos(p)) * 1.0 + .06
        if pose == "sit":
            return 1.5, 1.5
        if pose == "squat":
            return 2.25, 2.75
        return (.05, .03) if p == 0 else (-.06, .02)

    pa, pb = (ph, ph + math.pi) if pose == "walk" else (0, 1)
    legs = []
    for p in (pa, pb):
        a, b = angles(p)
        legs.append((a, b))
    drop = [math.cos(a) * T + math.cos(a - b) * S for a, b in legs]
    if pose == "sit":
        hy = FOOT - H * .27
    else:
        hy = FOOT - 2 - max(drop)
    hip = (cx - (3 if pose == "squat" else 0), hy)
    lean = L.hunch * .5 + (.06 if pose == "walk" else 0) + (.35 if pose == "squat" else 0)
    torso = H * .29
    sh = add(hip, rot((0, -torso), lean))
    neck = add(sh, rot((0, -H * .04), lean + L.hunch * .6))
    hh = H / 5.4 * L.head
    hc = add(neck, rot((1.0, -hh * .55), lean * .5 + L.hunch * .4))
    return dict(H=H, T=T, S=S, hip=hip, sh=sh, neck=neck, hc=hc, hh=hh, lean=lean, legs=legs, pa=pa, pb=pb)


def draw_foot(im, L, x, y, k):
    if L.shoe == "sandal":
        part(im, poly([(x - 2, y - 1), (x + 3, y), (x + 5, y + 1), (x - 2, y + 1)]), mul(L.skin, k))
        part(im, poly([(x - 3, y + 1), (x + 6, y + 1), (x + 6, y + 2), (x - 3, y + 2)]), mul((60, 70, 120), k), True)
    elif L.shoe == "bot":                                 # sepatu bot karet
        part(im, poly([(x - 3, y - 8), (x + 2, y - 8), (x + 2, y - 2), (x + 6, y), (x + 6, y + 2), (x - 3, y + 2)]),
             mul(L.shoe_col, k))
    else:
        part(im, poly([(x - 3, y - 2), (x + 2, y - 2), (x + 6, y), (x + 6, y + 2), (x - 3, y + 2)]), mul(L.shoe_col, k))


def draw_leg(im, L, R, ang, k, pose):
    a, b = ang
    hip = R["hip"]
    knee = (hip[0] + math.sin(a) * R["T"], hip[1] + math.cos(a) * R["T"])
    ank = (knee[0] + math.sin(a - b) * R["S"], knee[1] + math.cos(a - b) * R["S"])
    H = L.height
    tw, kw, aw = H * .11 * L.width + L.belly * 2, H * .075, H * .055
    if L.bottom == "pendek":
        part(im, taper(hip, knee, tw, kw + .5), mul(L.bottom_col, k))
        part(im, taper(knee, ank, kw - 1, aw), mul(L.skin, k))
    else:
        part(im, taper(hip, knee, tw, kw), mul(L.bottom_col, k))
        part(im, taper(knee, ank, kw, aw), mul(L.bottom_col, k))
    draw_foot(im, L, ank[0], ank[1], k)
    return knee, ank


def draw_arm(im, L, R, s, k, pose, hold=None):
    sh = R["sh"]
    H = L.height
    ua, fa = H * .155, H * .14
    if pose == "sit":
        s = .7
    if pose == "squat":
        s = 1.0
    el = add((sh[0], sh[1] + 1), rot((0, ua), -s))
    if pose == "walk":
        f = s + .2 + .6 * max(0.0, s)      # siku makin menekuk saat lengan berayun ke depan
    else:
        f = s + .12 + (.9 if pose in ("sit", "squat") else 0)
    hand = add(el, rot((0, fa), -f))
    if hold:
        el, hand = hold
    long_sleeve = L.top in ("kemeja", "jaket", "batik", "daster", "ponco", "kebaya", "koko") and not L.extra.get("pendek")
    sw = H * .075 + L.belly * .6 + (1.0 if L.top == "ponco" else 0)
    sc = L.inner_col if L.top == "rompi" else L.top_col          # warna lengan baju
    if L.top == "kutang":
        part(im, taper((sh[0], sh[1] + 1), el, sw - 1, sw - 2), mul(L.skin, k))
    elif long_sleeve:
        part(im, taper((sh[0], sh[1] + 1), el, sw, sw - 1), mul(sc, k))
    else:
        mid = add(sh, ((el[0] - sh[0]) * .55, (el[1] - sh[1]) * .55))
        part(im, taper((sh[0], sh[1] + 1), el, sw - 1, sw - 2), mul(L.skin, k))
        part(im, taper((sh[0], sh[1] + 1), mid, sw + .5, sw), mul(sc, k))
    part(im, taper(el, hand, sw - 1.5 if not long_sleeve else sw - 1, H * .045),
         mul(sc if long_sleeve else L.skin, k))
    if L.top == "ponco" and long_sleeve:                                          # kilap plastik di lengan
        ImageDraw.Draw(im).line([add(sh, (1, 3)), add(el, (1, 0))], fill=mul(sc, 1.45 * k))
    if long_sleeve:
        part(im, ell([hand[0] - 1.5, hand[1] - 1.5, hand[0] + 1.5, hand[1] + 1.5]), mul(L.skin, k))
    return el, hand


def draw_torso(im, L, R, pose):
    H = L.height
    hip, sh = R["hip"], R["sh"]
    ln = R["lean"]
    d = H * .085 * L.width
    bl = L.belly * H * .07
    f = lambda v: add(sh, rot(v, ln))
    g = lambda v: add(hip, rot(v, ln * .4))
    back = [f((-d * .95, 0)), f((-d * 1.05, H * .08)), g((-d * 1.0, -H * .05)), g((-d * .95, 1))]
    front = [g((d * .9 + bl * .4, 1)), g((d + bl, -H * .07)), f((d * .95 + bl * .3, H * .14)),
             f((d * 1.05, H * .05)), f((d * .5, -1))]
    pts = back + front
    if L.top == "daster":
        mid = (hip[0], hip[1] + H * .27)
        pts = back[:3] + [(mid[0] - d * 1.3, mid[1]), (mid[0] + d * 1.6, mid[1])] + front[1:]
    if L.top == "ponco":                                  # jas hujan ponco: jubah sampai lutut, mengembang
        mid = (hip[0], hip[1] + H * .2)
        ay = L.extra.get("ayun", 0)
        pts = [f((-d * 1.05, -1)), f((-d * 1.25, H * .1)), (mid[0] - d * 1.7 + ay, mid[1]),
               (mid[0] + d * 1.9 + ay, mid[1] - 1), f((d * 1.3 + bl * .3, H * .16)), f((d * 1.1, H * .04)),
               f((d * .5, -1))]
    if L.top == "kebaya":                                 # kebaya: sedikit lebih panjang dari pinggul
        pts = back[:3] + [g((-d * 1.05, 4)), g((d * 1.0 + bl * .4, 4))] + front[1:]
    body_col = L.inner_col if L.top == "rompi" else L.top_col
    part(im, poly(pts), body_col)
    dd = ImageDraw.Draw(im)
    if L.top == "ponco":
        mid = (hip[0], hip[1] + H * .2)
        dd.line([f((d * .9, H * .04)), (mid[0] + d * 1.4, mid[1] - 2)], fill=mul(L.top_col, .7))     # belahan depan
        dd.line([f((-d * .4, H * .05)), (mid[0] - d * .9, mid[1] - 2)], fill=mul(L.top_col, 1.5))   # kilap
        dd.line([f((d * .3, H * .08)), (mid[0] + d * .4, mid[1] - 3)], fill=mul(L.top_col, 1.35))
        dd.line([(mid[0] - d * 1.6, mid[1]), (mid[0] + d * 1.8, mid[1] - 1)], fill=mul(L.top_col, .62))
    if L.top == "kebaya":
        dd.line([f((d * .6, 0)), g((d * .9, 3))], fill=L.inner_col)                                 # renda depan
        dd.line([g((-d * 1.0, 4)), g((d * .95, 4))], fill=L.inner_col)
        p = f((d * .7, H * .05))
        dd.rectangle([p[0] - 1, p[1], p[0], p[1] + 1], fill=L.accent)                               # bros
    if L.top == "koko":
        part(im, poly([f((d * .3, -1)), f((d * .95, 0)), f((d * .9, H * .02)), f((d * .3, H * .01))]), mul(L.top_col, .85), True)
        part(im, poly([f((d * .55, H * .02)), f((d * .85, H * .02)), g((d * .85, -H * .03)), g((d * .6, -H * .03))]),
             L.inner_col, True)                                                                    # bordir
        for i in range(3):
            q = f((d * .7, H * (.05 + i * .05)))
            dd.point((int(q[0]), int(q[1])), fill=mul(L.inner_col, .6))
    if L.top == "rompi":                                  # rompi oranye dengan dua garis pantul
        vest = [f((-d * 1.0, 1)), f((-d * 1.05, H * .08)), g((-d * 1.0, -H * .02)), g((d * .95 + bl * .4, -H * .02)),
                f((d * 1.0 + bl * .3, H * .1)), f((d * .9, H * .03)), f((d * .55, 0)), f((d * .25, H * .05)),
                f((-d * .2, 1))]
        part(im, poly(vest), L.top_col)
        for v in (.09, .17):
            dd.line([f((-d * 1.0, H * v)), f((d * 1.0 + bl * .3 * v / .17, H * v))], fill=(250, 244, 210, 255))
    if L.top == "jaket":
        part(im, poly([f((d * .55, 0)), f((d * 1.0, H * .04)), f((d * .9, H * .2)), f((d * .55, H * .21))]), L.inner_col, True)
        dd.line([f((d * .5, H * .02)), g((d * .65, -2))], fill=mul(L.top_col, .7))
        dd.line([f((-d * .3, H * .2)), f((d * .5, H * .2))], fill=mul(L.top_col, .75))
    elif L.top == "kemeja" or L.top == "batik":
        part(im, poly([f((d * .2, -1)), f((d * .95, 0)), f((d * .6, H * .03))]), mul(L.top_col, 1.25), True)
        for i in range(4):
            p = f((d * .75, H * (.05 + i * .05)))
            dd.point((int(p[0]), int(p[1])), fill=mul(L.top_col, .6))
        if L.top == "batik":
            m = Image.new("L", im.size, 0)
            poly(pts)(ImageDraw.Draw(m))
            a = np.array(m) > 0
            yy, xx = np.mgrid[0:im.height, 0:im.width]
            pat = a & (((xx + yy) % 4 == 0) | ((xx - yy) % 5 == 0))
            arr = np.array(im)
            arr[pat] = mul(L.accent, 1.0)
            im.paste(Image.fromarray(arr))
    elif L.top == "kutang":
        part(im, poly([f((-d * .4, -1)), f((d * .3, -1)), f((d * .5, H * .07)), f((-d * .1, H * .06))]), L.skin, True)
    elif L.top == "kaos" and L.extra.get("logo"):
        p = f((d * .4, H * .07))
        dd.rectangle([p[0] - 1, p[1], p[0] + 2, p[1] + 2], fill=L.accent)
    if L.bottom in ("jeans", "pendek") and L.top not in ("ponco",):
        part(im, poly([g((-d * 1.0, -2)), g((d * .95 + bl * .4, -2)), g((d * .95 + bl * .4, 0)), g((-d * 1.0, 0))]),
             (40, 32, 30), True)
    if L.extra.get("sarung_bahu"):                         # sarung diselempangkan dari bahu ke pinggang
        sc = L.extra["sarung_bahu"]
        part(im, poly([f((-d * .9, -1)), f((-d * .2, -1)), g((d * 1.0, -H * .04)), g((d * .9, H * .0)),
                       g((d * .1, H * .0))]), sc)
        dd.line([f((-d * .6, 0)), g((d * .9, -H * .02))], fill=mul(sc, .65))
    return pts


def draw_sarung(im, L, R, knees, ankles):
    H = L.height
    hip = R["hip"]
    xs = [k[0] for k in knees] + [a[0] for a in ankles] + [hip[0]]
    lo = max(a[1] for a in ankles) - 3
    d = H * .1 + L.belly * 2
    pts = [(hip[0] - d, hip[1] - 2), (hip[0] + d + L.belly * 2, hip[1] - 2),
           (max(xs) + 3, min(lo, max(k[1] for k in knees) + 6)), (max(xs) + 2, lo), (min(xs) - 2, lo),
           (min(xs) - 3, max(k[1] for k in knees))]
    part(im, poly(pts), L.bottom_col)
    dd = ImageDraw.Draw(im)
    if L.bottom == "rok":
        return
    if L.bottom == "jarik":                               # jarik batik: titik motif + lipatan wiru di depan
        m = Image.new("L", im.size, 0)
        poly(pts)(ImageDraw.Draw(m))
        a = np.array(m) > 0
        yy, xx = np.mgrid[0:im.height, 0:im.width]
        arr = np.array(im)
        arr[a & ((xx * 2 + yy) % 5 == 0) & (yy % 2 == 0)] = mul(L.accent, 1.0)
        im.paste(Image.fromarray(arr))
        dd = ImageDraw.Draw(im)
        fx = max(xs) + 1
        for k in range(3):
            dd.line([(fx - 2 - k * 2, hip[1] + 6), (fx - 1 - k * 2, lo - 1)], fill=mul(L.bottom_col, .7 + k * .15))
        return
    if L.extra.get("sarung_rapi"):                       # motif dibatasi ke bentuk sarung (pose jalan)
        lap = Image.new("RGBA", im.size)
        dl = ImageDraw.Draw(lap)
        for i in range(3):
            y = hip[1] + 4 + i * (lo - hip[1]) / 3
            dl.line([(min(xs) - 3, y), (max(xs) + 3, y)], fill=mul(L.accent, .9))
        for x in range(int(min(xs)) - 2, int(max(xs)) + 3, 4):
            dl.line([(x, hip[1] + 2), (x + 1, lo - 1)], fill=mul(L.bottom_col, .7))
        m = Image.new("L", im.size, 0)
        poly(pts)(ImageDraw.Draw(m))
        im.paste(lap, (0, 0), Image.composite(lap.getchannel("A"), Image.new("L", im.size, 0), m))
        return
    for i in range(3):                                   # motif kotak sarung
        y = hip[1] + 4 + i * (lo - hip[1]) / 3
        dd.line([(min(xs) - 1, y), (max(xs) + 1, y)], fill=mul(L.accent, .9))
    for x in range(int(min(xs)), int(max(xs)), 4):
        dd.line([(x, hip[1] + 2), (x + 1, lo - 1)], fill=mul(L.bottom_col, .7))


def head_side(im, L, R, blink=False):
    hc, hh = R["hc"], R["hh"]
    r = hh / 2
    x, y = hc
    sk = L.skin
    sx = {"bulat": 1.0, "kotak": .95, "lonjong": .88, "oval": .92}[L.shape]
    sy = {"bulat": .95, "kotak": 1.0, "lonjong": 1.1, "oval": 1.0}[L.shape]
    rx, ry = r * sx, r * sy
    jawx = x + (.2 if L.shape == "kotak" else -.05) * rx + L.jaw * rx * .25
    jawy = y + ry * (.7 if L.shape == "kotak" else .55)
    chin = (x + rx * (.72 + L.chin * .15), y + ry * (.92 if L.shape != "lonjong" else 1.0))
    face = [(x + rx * .55, y - ry * .7), (x + rx * .86, y - ry * .32), (x + rx * .92, y - ry * .05),
            (x + rx * (1.05 + .22 * L.nose), y + ry * .2), (x + rx * .9, y + ry * .36),
            (x + rx * .93, y + ry * .52), chin, (jawx, jawy), (x - rx * .25, y + ry * .55)]
    if L.belly > .5 or L.extra.get("dagu"):
        face.insert(7, (chin[0] - 2, chin[1] + 1.5))
    part(im, ell([x - rx, y - ry, x + rx * .85, y + ry * .62]), sk)
    part(im, poly(face), sk)
    d = ImageDraw.Draw(im)
    ex, ey = x + rx * .52, y - ry * .02
    if not blink:
        d.point((int(ex), int(ey)), fill=(24, 16, 22, 255))
        if r > 6:
            d.point((int(ex) + 1, int(ey)), fill=(220, 210, 200, 255))
    else:
        d.point((int(ex), int(ey)), fill=mul(sk, .6))
    d.line([(ex - 1, ey - 2), (ex + 1.5, ey - 2)], fill=mul(L.hair_col if L.hair != "botak" else sk, .9))
    d.point((int(x + rx * .82), int(y + ry * .5)), fill=mul(sk, .6))           # mulut
    d.point((int(x + rx * .85), int(y + ry * .28)), fill=mul(sk, .72))         # cuping hidung
    part(im, ell([x - rx * .25, y - ry * .05, x + rx * .05, y + ry * .35]), mul(sk, .85), True)  # telinga
    d.point((int(x - rx * .12), int(y + ry * .15)), fill=mul(sk, .6))
    if L.mustache:
        d.line([(x + rx * .72, y + ry * .4), (x + rx * .95, y + ry * .4)], fill=mul(L.hair_col, 1.0))
    if L.stubble:
        m = Image.new("L", im.size, 0)
        poly([(jawx, jawy - 1), (x + rx * .5, y + ry * .45), chin, (jawx + 1, jawy + 1)])(ImageDraw.Draw(m))
        a = np.array(m) > 0
        arr = np.array(im)
        yy, xx = np.mgrid[0:im.height, 0:im.width]
        arr[a & ((xx + yy) % 2 == 0)] = mul(sk, .78)
        im.paste(Image.fromarray(arr))
        d = ImageDraw.Draw(im)
    if L.wrinkle:
        d.point((int(ex - 1), int(ey + 2)), fill=mul(sk, .72))
        d.line([(x + rx * .62, y + ry * .32), (x + rx * .7, y + ry * .55)], fill=mul(sk, .75))
    if L.glasses:
        d.rectangle([ex - 1, ey - 1, ex + 2, ey + 1], outline=(30, 26, 30, 255))
        d.line([(ex - 1, ey - 1), (x - rx * .1, y - ry * .05)], fill=(30, 26, 30, 255))
    hair_side(im, L, x, y, rx, ry)


def hair_side(im, L, x, y, rx, ry):
    hc = L.hair_col
    st = L.hair
    if st == "botak":
        part(im, poly([(x - rx * .95, y - ry * .1), (x - rx * .6, y + ry * .5), (x - rx * .25, y + ry * .45),
                       (x - rx * .55, y - ry * .15)]), hc)
        return
    if st == "tudung":                                     # kerudung jas hujan, wajah terbuka
        tc = L.extra.get("tudung", L.top_col)
        part(im, poly([(x + rx * .35, y - ry * 1.15), (x + rx * .9, y - ry * .65), (x + rx * .75, y - ry * .4),
                       (x + rx * .35, y - ry * .5), (x + rx * .2, y + ry * .25), (x + rx * .45, y + ry * .8),
                       (x + rx * .7, y + ry * 1.25), (x - rx * 1.3, y + ry * 1.3), (x - rx * 1.25, y + ry * .1),
                       (x - rx * 1.05, y - ry * .8)]), tc)
        d = ImageDraw.Draw(im)
        d.line([(x - rx * .7, y - ry * .9), (x - rx * 1.05, y + ry * .2)], fill=mul(tc, 1.45))
        d.line([(x + rx * .35, y - ry * .5), (x + rx * .2, y + ry * .25)], fill=mul(tc, .7))
        return
    if st == "hijab":
        part(im, poly([(x + rx * .3, y - ry * 1.12), (x + rx * .85, y - ry * .62), (x + rx * .8, y - ry * .35),
                       (x + rx * .4, y - ry * .45), (x + rx * .25, y + ry * .2), (x + rx * .55, y + ry * .78),
                       (x + rx * 1.0, y + ry * 1.0), (x + rx * 1.25, y + ry * 2.6), (x - rx * 1.4, y + ry * 2.6),
                       (x - rx * 1.25, y + ry * .2), (x - rx * 1.0, y - ry * .75)]), hc)
        d = ImageDraw.Draw(im)
        d.line([(x - rx * .4, y + ry * 1.2), (x - rx * .2, y + ry * 2.4)], fill=mul(hc, .75))
        return
    cap = [(x + rx * .62, y - ry * .62), (x + rx * .2, y - ry * 1.08), (x - rx * .55, y - ry * 1.02),
           (x - rx * 1.05, y - ry * .35), (x - rx * .95, y + ry * .25), (x - rx * .6, y + ry * .5),
           (x - rx * .35, y + ry * .15), (x - rx * .2, y - ry * .2), (x + rx * .15, y - ry * .3),
           (x + rx * .25, y + ry * .05), (x + rx * .35, y - ry * .4)]
    if st in ("pendek", "acak", "belah", "keriting", "panjang", "kuncir", "jabrik", "uban"):
        part(im, poly(cap), hc)
    d = ImageDraw.Draw(im)
    if st == "acak":
        part(im, poly([(x + rx * .2, y - ry * 1.1), (x + rx * .95, y - ry * .7), (x + rx * .7, y - ry * .3),
                       (x + rx * .55, y - ry * .55), (x + rx * .4, y - ry * .35), (x + rx * .25, y - ry * .7)]), hc)
        part(im, poly([(x - rx * .5, y - ry * 1.0), (x - rx * .2, y - ry * 1.35), (x, y - ry * 1.05)]), hc)
        part(im, poly([(x - rx * 1.0, y - ry * .5), (x - rx * 1.3, y - ry * .6), (x - rx * 1.05, y - ry * .1)]), hc)
    if st == "jabrik":
        for i in range(5):
            bx = x - rx * .8 + i * rx * .38
            part(im, poly([(bx - 1.5, y - ry * .85), (bx + rx * .2, y - ry * 1.45), (bx + 2, y - ry * .9)]), hc)
    if st == "belah":
        part(im, poly([(x - rx * .1, y - ry * 1.1), (x + rx * .9, y - ry * .78), (x + rx * .8, y - ry * .5),
                       (x + rx * .3, y - ry * .62)]), mul(hc, 1.1))
    if st == "keriting":
        for i in range(8):
            a = math.pi * (1.05 + i * .13)
            cx, cy = x - rx * .1 + math.cos(a) * rx * 1.0, y - ry * .15 + math.sin(a) * ry * 1.0
            part(im, ell([cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5]), hc)
    if st == "panjang":
        part(im, poly([(x - rx * .6, y - ry * .7), (x - rx * 1.15, y), (x - rx * 1.2, y + ry * 2.2),
                       (x - rx * .2, y + ry * 2.0), (x - rx * .3, y + ry * .4)]), hc)
    if st == "kuncir":
        part(im, ell([x - rx * 1.6, y - ry * .5, x - rx * .8, y + ry * .3]), hc)
        part(im, poly([(x - rx * 1.5, y), (x - rx * 1.7, y + ry * 1.4), (x - rx * 1.1, y + ry * .2)]), hc)
    if st == "uban":
        arr = np.array(im)
        im.paste(Image.fromarray(arr))
    if st == "peci":
        part(im, poly([(x - rx * .95, y - ry * .55), (x + rx * .75, y - ry * .62), (x + rx * .7, y - ry * 1.25),
                       (x - rx * .9, y - ry * 1.2)]), (26, 22, 32))
        part(im, poly([(x - rx * .9, y - ry * .3), (x - rx * .5, y - ry * .5), (x - rx * .4, y), (x - rx * .7, y + ry * .2)]),
             L.extra.get("rambut", (40, 36, 40)))
    if st == "kupluk":                                     # topi rajut menutup kepala sampai atas telinga
        part(im, poly(cap), hc)
        kc = L.extra.get("kupluk", L.accent)
        part(im, poly([(x - rx * 1.05, y - ry * .2), (x - rx * .9, y - ry * .95), (x - rx * .2, y - ry * 1.3),
                       (x + rx * .5, y - ry * 1.1), (x + rx * .72, y - ry * .55), (x + rx * .65, y - ry * .35),
                       (x - rx * 1.0, y - ry * .05)]), kc)
        ImageDraw.Draw(im).line([(x - rx * 1.0, y - ry * .3), (x + rx * .7, y - ry * .55)], fill=mul(kc, .65))
    if st == "pet":                                        # topi pet hansip/satpam: mahkota tegak + lidah
        part(im, poly(cap), hc)
        pc = L.extra.get("pet", L.accent)
        part(im, poly([(x - rx * .95, y - ry * .45), (x + rx * .7, y - ry * .55), (x + rx * .8, y - ry * 1.3),
                       (x - rx * .9, y - ry * 1.25)]), pc)
        part(im, poly([(x + rx * .4, y - ry * .55), (x + rx * 1.35, y - ry * .42), (x + rx * 1.2, y - ry * .3),
                       (x + rx * .4, y - ry * .38)]), (24, 22, 28), True)
        ImageDraw.Draw(im).point((int(x + rx * .45), int(y - ry * .95)), fill=(236, 210, 120, 255))
    if st == "topi":
        part(im, poly(cap), L.extra.get("rambut", (30, 24, 28)))
        part(im, ell([x - rx * 1.0, y - ry * 1.2, x + rx * .8, y - ry * .2]), L.accent)
        part(im, poly([(x + rx * .4, y - ry * .55), (x + rx * 1.55, y - ry * .5), (x + rx * 1.4, y - ry * .35),
                       (x + rx * .4, y - ry * .35)]), mul(L.accent, .8), True)


def person(L, pose="walk", ph=0.0, blink=False, hold=None, props=(), hold_back=None, head_off=(0, 0), under=()):
    """hold / hold_back = (siku, tangan) dalam koordinat frame untuk lengan depan / belakang.
    props = fungsi f(im, R) yang digambar paling akhir (benda di tangan), under = digambar sebelum lengan depan."""
    im = Image.new("RGBA", (FW, FH))
    R = rig(L, pose, ph)
    if head_off != (0, 0):
        R["hc"] = add(R["hc"], head_off)
    umb = L.extra.get("payung")
    if umb:
        sh = R["sh"]
        hold = ((sh[0] + 3, sh[1] + L.height * .13), (sh[0] + 8, sh[1] + L.height * .05))
    sw = math.sin(R["pa"] + math.pi) * .68 if pose == "walk" else .04
    R["siku_bk"], R["tangan_bk"] = draw_arm(im, L, R, -sw, .62, pose, hold_back)
    if L.bottom not in ("sarung", "rok", "jarik"):
        draw_leg(im, L, R, R["legs"][1], .64, pose)
    if L.bag:
        sh = R["sh"]
        ln = R["lean"]
        H = L.height
        b = [add(sh, rot(v, ln)) for v in ((-H * .085, H * .01), (-H * .14, H * .03), (-H * .16, H * .2),
                                           (-H * .1, H * .24), (-H * .07, H * .18))]
        part(im, poly(b), L.bag)
    if L.extra.get("bakul"):                              # bakul jamu digendong di punggung, botol menyembul
        sh = R["sh"]
        H = L.height
        bx, by = sh[0] - H * .2, sh[1] + H * .1
        for i, c in enumerate(((236, 230, 210), (200, 120, 40), (236, 230, 210), (120, 70, 40))):
            part(im, poly([(bx - 6 + i * 3, by - 9), (bx - 4 + i * 3, by - 9), (bx - 4 + i * 3, by - 1),
                           (bx - 6 + i * 3, by - 1)]), c)
        part(im, poly([(bx - 8, by - 2), (bx + 6, by - 2), (bx + 5, by + 11), (bx - 7, by + 11)]), L.extra["bakul"])
        d = ImageDraw.Draw(im)
        for yy in range(int(by), int(by + 11), 3):
            d.line([(bx - 7, yy), (bx + 5, yy)], fill=mul(L.extra["bakul"], .7))
    if L.bottom in ("sarung", "rok", "jarik"):
        kn, an = [], []
        for leg, k in ((R["legs"][1], .64), (R["legs"][0], 1.0)):
            a, b = leg
            hip = R["hip"]
            knee = (hip[0] + math.sin(a) * R["T"], hip[1] + math.cos(a) * R["T"])
            ank = (knee[0] + math.sin(a - b) * R["S"], knee[1] + math.cos(a - b) * R["S"])
            kn.append(knee)
            an.append(ank)
        for ank, k in zip(an, (.64, 1.0)):
            x, y = ank
            if L.shoe == "sandal":                        # (kaki sandal di balik sarung sedikit lebih tinggi)
                part(im, poly([(x - 2, y - 2), (x + 3, y), (x + 5, y + 1), (x - 2, y + 1)]), mul(L.skin, k))
                part(im, poly([(x - 3, y + 1), (x + 6, y + 1), (x + 6, y + 2), (x - 3, y + 2)]), mul((60, 70, 120), k), True)
            else:
                draw_foot(im, L, x, y, k)
        draw_sarung(im, L, R, kn, an)
    else:
        draw_leg(im, L, R, R["legs"][0], 1.0, pose)
    draw_torso(im, L, R, pose)
    if L.bag:
        d = ImageDraw.Draw(im)
        sh = R["sh"]
        d.line([sh, add(sh, rot((L.height * .02, L.height * .17), R["lean"]))], fill=mul(L.bag, .6))
    nk = R["neck"]
    part(im, poly([(nk[0] - 2, nk[1] - 3), (nk[0] + 2.5, nk[1] - 3), (nk[0] + 2.5, nk[1] + 2), (nk[0] - 2, nk[1] + 2)]),
         mul(L.skin, .8))
    head_side(im, L, R, blink)
    for f in under:
        f(im, R)
    R["siku"], R["tangan"] = draw_arm(im, L, R, sw, 1.0, pose, hold)
    if umb:
        d = ImageDraw.Draw(im)
        hx, hy = hold[1]
        d.line([(hx, hy), (hx - 1, hy - L.height * .3)], fill=(150, 150, 160, 255))
        top = hy - L.height * .3
        part(im, lambda d_: d_.pieslice([hx - 19, top - 8, hx + 17, top + 10], 180, 360, fill=255), umb)
        dd = ImageDraw.Draw(im)
        for k in range(-2, 3):
            dd.line([(hx - 1, top - 7), (hx - 1 + k * 8, top + 1)], fill=mul(umb, .72))
    for f in props:
        f(im, R)
    return outline(im)


def outline(im, c=(16, 12, 22, 255)):
    a = im.getchannel("A").point(lambda v: 255 if v else 0)
    base = Image.new("RGBA", im.size, (0, 0, 0, 0))
    base.paste(c, mask=a.filter(ImageFilter.MaxFilter(3)))
    base.alpha_composite(im)
    return base


# ---------------------------------------------------------------- 3/4 depan-samping
def person34(L, breathe=0, blink=False, look=0):
    """Idle menghadap kanan-depan (sekitar 35 derajat dari samping)."""
    im = Image.new("RGBA", (FW, FH))
    H = L.height
    cx = 23.0
    hip_y = FOOT - H * .5
    sh_y = hip_y - H * .29 + breathe
    sw = H * .13 * L.width                      # setengah lebar bahu (tampak 3/4)
    lx, rx = cx - sw * .85, cx + sw * 1.0       # bahu kiri (dekat) & kanan (jauh)
    # kaki: kiri depan-bawah, kanan sedikit ke samping
    for (hx, fx, k, foot_dir) in ((cx - 3.5, cx - 4.5, .72, 0), (cx + 3.5, cx + 6, 1.0, 1)):
        knee = (hx + (fx - hx) * .5, hip_y + H * .245)
        ank = (fx, FOOT - 2)
        part(im, taper((hx, hip_y), knee, H * .1, H * .075), mul(L.bottom_col, k))
        part(im, taper(knee, ank, H * .075, H * .058), mul(L.bottom_col, k))
        x, y = ank
        if foot_dir:
            part(im, poly([(x - 3, y - 2), (x + 3, y - 2), (x + 7, y), (x + 7, y + 2), (x - 3, y + 2)]), mul(L.shoe_col, k))
        else:
            part(im, poly([(x - 3, y - 2), (x + 3, y - 2), (x + 4, y + 2), (x - 3, y + 2)]), mul(L.shoe_col, k))
    # tas di balik bahu kiri
    if L.bag:
        part(im, poly([(lx - 3, sh_y + 2), (lx + 2, sh_y), (lx + 3, sh_y + H * .2), (lx - 4, sh_y + H * .22)]), L.bag)
    # lengan jauh (kanan)
    part(im, taper((rx - 1, sh_y + 2), (rx + 1.5, sh_y + H * .16), H * .07, H * .06), mul(L.top_col, .78))
    part(im, taper((rx + 1.5, sh_y + H * .16), (rx + 2.5, sh_y + H * .29), H * .055, H * .045), mul(L.top_col, .78))
    part(im, ell([rx + .5, sh_y + H * .28, rx + 4, sh_y + H * .32]), mul(L.skin, .8))
    # badan
    body = [(lx, sh_y), (rx, sh_y + 1), (rx + 1, sh_y + H * .12), (cx + sw * .8, hip_y + 1),
            (cx - sw * .75, hip_y + 1), (lx - .5, sh_y + H * .12)]
    part(im, poly(body), L.top_col)
    if L.top == "jaket":
        part(im, poly([(cx + 1, sh_y + 1), (cx + 5, sh_y + 1), (cx + 5.5, hip_y - 1), (cx + .5, hip_y - 1)]), L.inner_col, True)
        d = ImageDraw.Draw(im)
        d.line([(cx + .5, sh_y + 2), (cx + .5, hip_y - 1)], fill=mul(L.top_col, .7))
        d.line([(cx + 5.5, sh_y + 2), (cx + 6, hip_y - 1)], fill=mul(L.top_col, .7))
        d.line([(cx - 3, sh_y + 1), (cx - 1, sh_y + 3), (cx + 1, sh_y + 1)], fill=mul(L.top_col, .62))
    part(im, poly([(cx - sw * .75, hip_y - 2), (cx + sw * .8, hip_y - 2), (cx + sw * .8, hip_y + 1),
                   (cx - sw * .75, hip_y + 1)]), (40, 32, 30), True)
    if L.bag:
        d = ImageDraw.Draw(im)
        d.line([(lx + 2, sh_y), (lx + 3, sh_y + H * .17)], fill=mul(L.bag, .6), width=2)
        d.line([(rx - 2, sh_y + 1), (rx - 2.5, sh_y + H * .14)], fill=mul(L.bag, .55))
    # leher & kepala 3/4
    hh = H / 5.4 * L.head
    r = hh / 2
    hx, hy = cx + 1.5 + look, sh_y - H * .04 - r * 1.05
    part(im, poly([(hx - 2.5, sh_y - 4), (hx + 2.5, sh_y - 4), (hx + 3, sh_y + 1), (hx - 3, sh_y + 1)]), mul(L.skin, .78))
    part(im, ell([hx - r * .95, hy - r, hx + r * .9, hy + r * .65]), L.skin)
    part(im, poly([(hx - r * .8, hy + r * .2), (hx + r * .95, hy + r * .1), (hx + r * 1.05, hy + r * .3),
                   (hx + r * .7, hy + r * .85), (hx + r * .15, hy + r * 1.0), (hx - r * .5, hy + r * .6)]), L.skin)
    d = ImageDraw.Draw(im)
    part(im, ell([hx - r * 1.05, hy - r * .05, hx - r * .65, hy + r * .4]), mul(L.skin, .85), True)   # telinga
    for ex in (hx + r * .05, hx + r * .72):                                                   # dua mata
        if blink:
            d.point((int(ex), int(hy + r * .05)), fill=mul(L.skin, .6))
        else:
            d.point((int(ex), int(hy + r * .05)), fill=(24, 16, 22, 255))
        d.line([(ex - 1, hy - r * .3), (ex + 1, hy - r * .32)], fill=L.hair_col)
    d.line([(hx + r * .55, hy + r * .2), (hx + r * .75, hy + r * .45)], fill=mul(L.skin, .7))   # hidung
    d.point((int(hx + r * .78), int(hy + r * .45)), fill=mul(L.skin, .65))
    d.line([(hx + r * .2, hy + r * .68), (hx + r * .55, hy + r * .66)], fill=mul(L.skin, .62))  # mulut
    # rambut acak
    hc = L.hair_col
    part(im, poly([(hx - r * 1.05, hy + r * .15), (hx - r * 1.1, hy - r * .5), (hx - r * .5, hy - r * 1.15),
                   (hx + r * .3, hy - r * 1.2), (hx + r * .95, hy - r * .8), (hx + r * 1.0, hy - r * .35),
                   (hx + r * .6, hy - r * .45), (hx + r * .35, hy - r * .25), (hx + r * .1, hy - r * .5),
                   (hx - r * .25, hy - r * .3), (hx - r * .55, hy - r * .1), (hx - r * .7, hy + r * .3)]), hc)
    part(im, poly([(hx - r * .2, hy - r * 1.1), (hx + r * .1, hy - r * 1.5), (hx + r * .35, hy - r * 1.1)]), hc)
    part(im, poly([(hx + r * .55, hy - r * 1.0), (hx + r * 1.2, hy - r * .95), (hx + r * .85, hy - r * .6)]), hc)
    # lengan dekat (kiri), menggantung
    part(im, taper((lx + 1, sh_y + 2), (lx - 1, sh_y + H * .16), H * .075, H * .065), L.top_col)
    part(im, taper((lx - 1, sh_y + H * .16), (lx - .5, sh_y + H * .29), H * .06, H * .05), L.top_col)
    part(im, ell([lx - 2.5, sh_y + H * .28, lx + 1.5, sh_y + H * .33]), L.skin)
    return outline(im)


# ---------------------------------------------------------------- pemeran
MC = Look(height=74, shape="oval", jaw=.3, nose=1.0, hair="acak", top="jaket", top_col=(84, 98, 76),
          inner_col=(214, 208, 194), bottom="jeans", bottom_col=(48, 58, 86), bag=(124, 84, 54))

def cast():
    c = {}
    c["pak_rt"] = Look(height=70, shape="bulat", jaw=.8, nose=1.3, hair="peci", top="batik", top_col=(118, 68, 42),
                       accent=(214, 170, 88), bottom="sarung", bottom_col=(66, 54, 86), shoe="sandal", belly=1.0,
                       width=1.25, mustache=True, skin=(168, 114, 80), extra=dict(rambut=(80, 76, 80), dagu=True))
    c["mbah"] = Look(height=64, head=1.05, shape="lonjong", jaw=.1, chin=.5, nose=1.5, hair="botak",
                     hair_col=(200, 196, 190), top="kutang", top_col=(218, 214, 204), bottom="sarung",
                     bottom_col=(52, 80, 70), accent=(150, 50, 50), shoe="sandal", width=.85, hunch=.55,
                     wrinkle=True, stubble=True, skin=(150, 102, 72))
    c["bu_sari"] = Look(height=66, shape="bulat", nose=.8, hair="hijab", hair_col=(40, 88, 104), top="daster",
                        top_col=(148, 70, 122), bottom="rok", bottom_col=(148, 70, 122), shoe="sandal", belly=.5,
                        width=1.1, skin=(184, 130, 96))
    c["ibu_payung"] = Look(height=67, shape="oval", nose=.9, hair="hijab", hair_col=(120, 52, 64), top="kemeja",
                           top_col=(208, 190, 150), bottom="rok", bottom_col=(52, 48, 66), shoe="sandal",
                           skin=(196, 142, 104))
    c["joko"] = Look(height=72, shape="kotak", jaw=.9, nose=1.1, hair="topi", accent=(40, 90, 150), top="kaos",
                     top_col=(206, 200, 188), bottom="jeans", bottom_col=(66, 62, 70), shoe="sandal", stubble=True,
                     skin=(160, 106, 74))
    c["mas_kacamata"] = Look(height=76, shape="lonjong", jaw=.2, nose=1.2, hair="belah", top="kemeja",
                             top_col=(80, 110, 150), bottom="jeans", bottom_col=(40, 42, 54), glasses=True,
                             width=.9, skin=(192, 140, 104))
    c["pemuda_jabrik"] = Look(height=71, shape="oval", jaw=.4, nose=.9, hair="jabrik", hair_col=(60, 40, 30),
                              top="kaos", top_col=(170, 52, 46), bottom="pendek", bottom_col=(50, 50, 60),
                              shoe="sandal", skin=(176, 120, 86), extra=dict(logo=True), accent=(236, 220, 120))
    c["anak"] = Look(height=50, head=1.25, shape="bulat", nose=.6, hair="pendek", top="kaos", top_col=(230, 190, 60),
                     bottom="pendek", bottom_col=(160, 40, 40), shoe="sandal", width=.95, skin=(190, 136, 98))
    c["montir"] = Look(height=72, shape="kotak", jaw=1.0, nose=1.2, hair="keriting", top="kaos",
                       top_col=(90, 84, 70), bottom="jeans", bottom_col=(52, 50, 48), shoe="sandal", stubble=True,
                       width=1.1, skin=(150, 100, 70))
    c["gadis"] = Look(height=66, shape="oval", nose=.8, chin=.2, hair="kuncir", hair_col=(34, 24, 28),
                      top="kemeja", top_col=(230, 228, 222), bottom="rok", bottom_col=(70, 80, 110),
                      shoe="sepatu", shoe_col=(30, 30, 34), skin=(200, 148, 112), extra=dict(pendek=True))
    return c
