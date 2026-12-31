"""Penyaji 2.5D sederhana: quad bertekstur pixel art dalam ruang 3D + kamera perspektif.

Sumbu dunia: x ke kanan (sepanjang jalan), y ke atas, z menjauh dari kamera.
Kamera hanya bergeser di x, sehingga objek pada kedalaman z selalu tampil dengan skala k(z) = D / (D + z).
Tekstur dibuat dengan kepadatan texel = 1 / k(z) unit dunia, jadi bidang yang menghadap kamera tampil 1:1 (tajam).
Ini setara dengan Camera3D perspektif + Sprite3D/MeshInstance3D di Godot yang dirender ke SubViewport 640x360.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

VW, VH = 640, 360
SUP = 2                      # resolusi akhir = 2x (1280x720)


# Kamera agak tinggi dan sedikit menunduk (horizon di atas tengah layar), seperti frame acuan:
# trotoar dan aspal basah tampil lebih lebar, jalan samping tampak menjauh ke arah horizon.
CAM_TINGGI = 108.0
CAM_HORIZON = 120.0


class Cam:
    def __init__(self, x=0.0, D=360.0, h=None, hz=None):
        h = CAM_TINGGI if h is None else h
        hz = CAM_HORIZON if hz is None else hz
        self.x, self.D, self.h, self.hz = x, D, h, hz

    def k(self, z):
        return self.D / (self.D + z)

    @property
    def pos(self):
        return np.array([self.x, self.h, -self.D])

    def proj(self, p):
        p = np.asarray(p, float)
        k = self.D / (self.D + p[..., 2])
        return VW / 2 + (p[..., 0] - self.x) * k, self.hz + (self.h - p[..., 1]) * k


def scale_at(z, D=360.0):
    """Unit dunia per texel agar bidang di kedalaman z tampil 1:1."""
    return (D + z) / D


class Quad:
    __slots__ = ("col", "emi", "p0", "eu", "ev", "n", "kind", "wet", "two", "tag", "nr")

    def __init__(self, col, emi, p0, eu, ev, kind=1, wet=0.0, two=False, tag=""):
        self.col = col
        self.emi = emi
        self.p0, self.eu, self.ev = (np.asarray(v, float) for v in (p0, eu, ev))
        n = np.cross(self.eu, self.ev)
        self.n = n / (np.linalg.norm(n) + 1e-9)
        self.kind, self.wet, self.two, self.tag = kind, wet, two, tag
        self.nr = None


KIND_SURF, KIND_BILL, KIND_FLOOR = 1, 2, 3


class Scene:
    def __init__(self, D=450.0):
        self.D = D
        self.quads = []
        self.lights = []          # (pos, rgb 0..1, radius, intensity, flicker)
        self.cables = []          # (titik dunia Nx3, warna, tebal)
        self.shadows = []         # (x, z, rx, rz, kuat) bayangan kontak di lantai

    # --- penambah quad --------------------------------------------------
    def _arr(self, art):
        im = art.im if hasattr(art, "im") else art
        e = art.e if hasattr(art, "e") else None
        col = np.array(im.convert("RGBA"))
        emi = np.array(e) if e is not None else np.zeros(col.shape[:2], np.uint8)
        return col, emi

    def add(self, art, p0, eu, ev, **kw):
        col, emi = self._arr(art)
        q = Quad(col, emi, p0, eu, ev, **kw)
        self.quads.append(q)
        if hasattr(art, "lights"):
            # lampu di tekstur: koordinat texel -> dunia
            th, tw = col.shape[:2]
            for lx, ly, rx, ry, c, k in art.lights:
                p = q.p0 + q.eu * (lx / tw) + q.ev * (ly / th) - q.n * 0
                self.light(p - q.n * -8, c, max(rx, ry) * np.linalg.norm(q.eu) / tw * 1.6, k)
        return q

    def front(self, art, x0, y0, z, s=None, **kw):
        s = s or scale_at(z, self.D)
        w, h = art.w * s, art.h * s
        return self.add(art, (x0, y0 + h, z), (w, 0, 0), (0, -h, 0), **kw)

    def side(self, art, x, z0, y0, facing, s=None, **kw):
        """Dinding sejajar sumbu z. facing=+1 menghadap +x (terlihat dari kanan)."""
        s = s or scale_at(z0, self.D)
        L, h = art.w * s, art.h * s
        if facing > 0:
            return self.add(art, (x, y0 + h, z0), (0, 0, L), (0, -h, 0), **kw)
        return self.add(art, (x, y0 + h, z0 + L), (0, 0, -L), (0, -h, 0), **kw)

    def floor(self, art, x0, z_near, y, sx=1.0, sz=1.0, wet=0.3, **kw):
        w, L = art.w * sx, art.h * sz
        return self.add(art, (x0, y, z_near + L), (w, 0, 0), (0, 0, -L), kind=KIND_FLOOR, wet=wet, **kw)

    def ceiling(self, art, x0, z_near, y, sx=1.0, sz=1.0, **kw):
        w, L = art.w * sx, art.h * sz
        return self.add(art, (x0, y, z_near), (w, 0, 0), (0, 0, L), **kw)

    def bill(self, art, cx, y0, z, s=None, kind=KIND_BILL, two=True, **kw):
        s = s or scale_at(z, self.D)
        w, h = art.w * s, art.h * s
        return self.add(art, (cx - w / 2, y0 + h, z), (w, 0, 0), (0, -h, 0), kind=kind, two=two, **kw)

    def light(self, pos, col, radius, k=1.0, flick=0.0):
        c = np.array(col[:3], float) / 255
        self.lights.append((np.asarray(pos, float), c, float(radius), float(k), flick))

    def cable(self, a, b, sag, col=(10, 10, 18), w=1, n=28):
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = np.linspace(0, 1, n)[:, None]
        p = a + (b - a) * t
        p[:, 1] -= np.sin(np.pi * t[:, 0]) * sag
        self.cables.append((p, col, w))


# ---------------------------------------------------------------- rasterisasi
class Buf:
    def __init__(self, h, w):
        self.z = np.full((h, w), np.inf, np.float32)
        self.col = np.zeros((h, w, 3), np.float32)
        self.emi = np.zeros((h, w), np.float32)
        self.pos = np.zeros((h, w, 3), np.float32)
        self.nrm = np.zeros((h, w, 3), np.float32)
        self.kind = np.zeros((h, w), np.int8)
        self.wet = np.zeros((h, w), np.float32)


def raster(quads, cam, mirror=False, plane=5.0, extra=()):
    B = Buf(VH, VW)
    C = cam.pos
    D = cam.D
    M = np.array([1.0, -1.0, 1.0])
    for q in list(quads) + list(extra):
        if mirror and q.kind == KIND_FLOOR:
            continue
        p0, eu, ev, n = q.p0, q.eu, q.ev, q.n
        if mirror:
            p0 = p0 * M + np.array([0, 2 * plane, 0])
            eu, ev, n = eu * M, ev * M, n * M
        corners = np.array([p0, p0 + eu, p0 + eu + ev, p0 + ev])
        if (corners[:, 2] + D).min() < 25:
            continue
        if not q.two and np.dot(n, C - (p0 + eu / 2 + ev / 2)) <= 0:
            continue
        sx, sy = cam.proj(corners)
        x0, x1 = max(0, int(math.floor(sx.min()))), min(VW, int(math.ceil(sx.max())) + 1)
        y0, y1 = max(0, int(math.floor(sy.min()))), min(VH, int(math.ceil(sy.max())) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        gx = (np.arange(x0, x1, dtype=np.float32) + .5 - VW / 2) / D
        gy = (cam.hz - (np.arange(y0, y1, dtype=np.float32) + .5)) / D
        dx, dy = np.meshgrid(gx, gy)
        den = n[0] * dx + n[1] * dy + n[2]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.dot(n, p0 - C) / den
            t = np.where(np.isfinite(t), t, -1)
        Px, Py, Pz = C[0] + t * dx, C[1] + t * dy, C[2] + t
        rx, ry, rz = Px - p0[0], Py - p0[1], Pz - p0[2]
        u = (rx * eu[0] + ry * eu[1] + rz * eu[2]) / np.dot(eu, eu)
        v = (rx * ev[0] + ry * ev[1] + rz * ev[2]) / np.dot(ev, ev)
        th, tw = q.col.shape[:2]
        m = (t > 1) & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        if not m.any():
            continue
        tu = np.clip((u * tw).astype(np.int32), 0, tw - 1)
        tv = np.clip((v * th).astype(np.int32), 0, th - 1)
        tex = q.col[tv, tu]
        m &= tex[..., 3] > 110
        depth = t - (0.6 if q.kind == KIND_BILL else 0)
        zs = B.z[y0:y1, x0:x1]
        m &= depth < zs
        if not m.any():
            continue
        zs[m] = depth[m]
        B.col[y0:y1, x0:x1][m] = tex[..., :3][m] / 255.0
        B.emi[y0:y1, x0:x1][m] = q.emi[tv, tu][m] / 255.0
        py = Py if not mirror else 2 * plane - Py
        P = np.stack([Px, py, Pz], -1)
        B.pos[y0:y1, x0:x1][m] = P[m]
        nn = q.n if q.kind != KIND_BILL else np.array([0, 0, -1.0])
        B.nrm[y0:y1, x0:x1][m] = nn
        B.kind[y0:y1, x0:x1][m] = q.kind
        B.wet[y0:y1, x0:x1][m] = q.wet
    return B


def up(a):
    return np.repeat(np.repeat(a, SUP, 0), SUP, 1)


# ---------------------------------------------------------------- pencahayaan
AMB = np.array((.30, .35, .56), np.float32)


def shade(B, lights, cam, t, shadows=()):
    col, pos, nrm, kind = up(B.col), up(B.pos), up(B.nrm), up(B.kind)
    emi = up(B.emi)[..., None]
    H, W = kind.shape
    has = kind > 0
    ny = nrm[..., 1:2]
    L = np.empty_like(col)
    L[:] = AMB
    L *= (.72 + .28 * np.clip(ny, 0, 1) + .08 * np.clip(-nrm[..., 0:1], 0, 1))
    # bayangan langit: makin dalam gang/interior makin gelap (oklusi kasar dari kedalaman)
    spec = np.zeros((H, W), np.float32)
    C = cam.pos
    for lp, lc, r, k, flick in lights:
        if flick:
            k *= 1 + flick * (math.sin(t * 2.3 + lp[0]) * .6 + math.sin(t * 7.1 + lp[2]) * .4)
        cs = np.array([[lp[0] + a, lp[1] + b, lp[2] + c] for a in (-r, r) for b in (-r, r) for c in (-r, r)])
        cs = cs[cs[:, 2] + cam.D > 20]
        if not len(cs):
            continue
        sx, sy = cam.proj(cs)
        x0, x1 = max(0, int(sx.min() * SUP)), min(W, int(sx.max() * SUP) + 1)
        y0, y1 = max(0, int(sy.min() * SUP)), min(H, int(sy.max() * SUP) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        P = pos[y0:y1, x0:x1]
        N = nrm[y0:y1, x0:x1]
        Kd = kind[y0:y1, x0:x1]
        d = lp - P
        dist = np.sqrt((d * d).sum(-1)) + 1e-3
        att = np.clip(1 - dist / r, 0, 1) ** 2 * k
        ld = d / dist[..., None]
        ndl = (N * ld).sum(-1)
        ndl = np.where(Kd == KIND_BILL, .55 + .45 * np.abs(ndl), np.clip(ndl * .85 + .15, 0, 1))
        L[y0:y1, x0:x1] += (att * ndl)[..., None] * lc
        fl = Kd == KIND_FLOOR
        if fl.any():
            v = C - P
            v /= np.sqrt((v * v).sum(-1))[..., None] + 1e-6
            hv = ld + v
            hv /= np.sqrt((hv * hv).sum(-1))[..., None] + 1e-6
            s = np.clip((N * hv).sum(-1), 0, 1) ** 70 * np.clip(1 - dist / (r * 1.6), 0, 1) * k
            spec[y0:y1, x0:x1] += np.where(fl, s, 0) * 2.2
    if shadows:
        fl = (kind == KIND_FLOOR)
        px, pz = pos[..., 0], pos[..., 2]
        occ = np.ones((H, W), np.float32)
        for x, z, rx, rz, k in shadows:
            sx_, sy_ = cam.proj(np.array([[x - rx, 0, z - rz], [x + rx, 0, z + rz]]))
            a0, a1 = max(0, int(sx_.min() * SUP) - 2), min(W, int(sx_.max() * SUP) + 2)
            b0, b1 = max(0, int(sy_.min() * SUP) - 2), min(H, int(sy_.max() * SUP) + 2)
            if a1 <= a0 or b1 <= b0:
                continue
            dd = ((px[b0:b1, a0:a1] - x) / rx) ** 2 + ((pz[b0:b1, a0:a1] - z) / rz) ** 2
            occ[b0:b1, a0:a1] *= 1 - np.clip(1 - dd, 0, 1) ** 1.5 * k * fl[b0:b1, a0:a1]
        L *= occ[..., None]
    out = col * (L * (1 - emi) + emi * 1.25)
    return out, spec, L, has


def sky_img(seed=3):
    r = random.Random(seed)
    im = Image.new("RGB", (VW * SUP, VH * SUP))
    d = ImageDraw.Draw(im)
    top, bot = np.array((14, 18, 44)), np.array((70, 64, 102))
    for y in range(VH * SUP):
        tt = min(1, y / (VH * SUP * .55))
        d.line([(0, y), (VW * SUP, y)], fill=tuple(int(v) for v in top + (bot - top) * tt))
    for _ in range(60):
        cx, cy = r.randrange(VW * SUP), r.randrange(0, 300)
        for _ in range(10):
            x, y = cx + r.randint(-80, 80), cy + r.randint(-10, 14)
            c = im.getpixel((min(VW * SUP - 1, max(0, x)), min(VH * SUP - 1, max(0, y))))
            d.ellipse([x - 40, y - 12, x + 40, y + 12], fill=tuple(int(v * 1.1) for v in c))
    im = im.filter(ImageFilter.GaussianBlur(6))
    return np.array(im, np.float32) / 255


# ---------------------------------------------------------------- partikel dunia
class Weather:
    def __init__(self, seed=9, n=900):
        r = np.random.default_rng(seed)
        self.p = np.stack([r.uniform(-700, 700, n), r.uniform(0, 420, n), r.uniform(-230, 900, n)], 1)
        self.seed = seed

    def rain(self, img, zbuf, L, cam, t, intensity=1.0):
        H, W = zbuf.shape
        lay = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(lay)
        sp, wind = 34.0, -5.0
        y = (self.p[:, 1] - t * sp) % 420
        x = self.p[:, 0] + cam.x + y * wind / sp * .3
        z = self.p[:, 2]
        k = cam.D / (cam.D + z)
        x = cam.x + ((x - cam.x) % 1400) - 700
        sx, sy = cam.proj(np.stack([x, y, z], 1))
        ex, ey = cam.proj(np.stack([x + 2.4, y + 16, z], 1))
        n = int(len(x) * intensity)
        for i in range(n):
            px, py = int(sx[i] * SUP), int(sy[i] * SUP)
            if not (0 <= px < W and 0 <= py < H):
                continue
            if zbuf[py, px] < z[i] + cam.D:
                continue
            a = int(min(255, 70 + 150 * k[i]))
            d.line([(px, py), (ex[i] * SUP, ey[i] * SUP)], fill=a, width=2 if k[i] > 1.6 else 1)
        a = np.array(lay, np.float32)[..., None] / 255
        lum = .10 + np.clip(L, 0, 2.5) * .32
        return img + a * lum * np.array((.85, .92, 1.1), np.float32)

    def splashes(self, img, B, cam, t, L):
        H, W = img.shape[:2]
        r = random.Random(1000 + int(t))
        lay = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(lay)
        fl = np.argwhere(B.kind[::4, ::4] == KIND_FLOOR)
        if not len(fl):
            return img
        for _ in range(150):
            yy, xx = fl[r.randrange(len(fl))] * 4
            p = B.pos[yy, xx]
            k = cam.k(p[2])
            sx, sy = xx * SUP + r.randint(0, 7), yy * SUP + r.randint(0, 7)
            s = max(1, int(3 * k))
            d.point([(sx - s, sy - s), (sx + s, sy - s), (sx - s // 2, sy - 2 * s), (sx + s // 2, sy - 2 * s)], fill=200)
        for i in range(60):                            # riak elips dalam bidang lantai
            ph = (t + i * 7) % 14
            q = random.Random(i * 131 + int((t + i * 7) // 14))
            yy, xx = fl[q.randrange(len(fl))] * 4
            p = B.pos[yy, xx]
            rad = 2 + ph * 1.5
            pts = [(p[0] + math.cos(a) * rad, p[1], p[2] + math.sin(a) * rad) for a in np.linspace(0, 6.283, 14)]
            sx, sy = cam.proj(np.array(pts))
            d.line(list(zip(sx * SUP, sy * SUP)), fill=int(120 * (1 - ph / 14)), width=1)
        a = np.array(lay, np.float32)[..., None] / 255
        return img + a * (.12 + np.clip(L, 0, 2) * .35) * np.array((.8, .9, 1.05), np.float32)


def bloom(img, emi):
    glow = np.clip(img * emi + np.clip(img - .72, 0, None), 0, 1)
    gi = Image.fromarray((glow * 255).astype(np.uint8))
    out = img.copy()
    for rad, k in ((4, .5), (14, .55), (40, .45)):
        out += np.array(gi.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255 * k
    return out


def finish(img):
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = (xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)
    vig = np.clip(1.06 - .30 * nx ** 4 - .22 * ny ** 4 - .14 * (nx ** 2 + ny ** 2), 0, 1)
    img = np.clip(img * vig[..., None], 0, 1)
    img = np.clip((img - .5) * 1.06 + .5, 0, 1) ** .95
    return Image.fromarray((img * 255).astype(np.uint8))


def sprite(im, cx, y0, z, s=None, D=360.0):
    """Sprite karakter/kendaraan berukuran dunia tetap: 1 piksel = s unit, jadi makin jauh makin kecil."""
    s = s or 1.0
    col = np.array(im.convert("RGBA"))
    h, w = col.shape[:2]
    W_, H_ = w * s, h * s
    emi = np.where((col[..., :3] == (196, 232, 255)).all(-1) | (col[..., :3] == (255, 244, 214)).all(-1),
                   255, 0).astype(np.uint8)                                      # layar HP dan lampu kendaraan menyala
    return Quad(col, emi, (cx - W_ / 2, y0 + H_, z), (W_, 0, 0), (0, -H_, 0), kind=KIND_BILL, two=True)


def draw_cables(img, zbuf, cam, cables, L):
    H, W = zbuf.shape
    lay = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(lay)
    for pts, col, w in cables:
        if (pts[:, 2] + cam.D).min() < 30:
            continue
        sx, sy = cam.proj(pts)
        k = cam.D / (cam.D + pts[:, 2].mean())
        ww = max(1, int(round(w * k * SUP * .9)))
        for i in range(len(pts) - 1):
            mx, my = int((sx[i] + sx[i + 1]) / 2 * SUP), int((sy[i] + sy[i + 1]) / 2 * SUP)
            if 0 <= mx < W and 0 <= my < H and zbuf[my, mx] < (pts[i, 2] + cam.D) - 2:
                continue
            d.line([(sx[i] * SUP, sy[i] * SUP), (sx[i + 1] * SUP, sy[i + 1] * SUP)], fill=255, width=ww)
    a = np.array(lay, np.float32)[..., None] / 255
    lit = np.clip(L, 0, 2) * .05
    return img * (1 - a * .92) + a * (np.array((.03, .03, .05), np.float32) + lit)


def render(scene, cam, t, dyn=(), sky=None, puddle=None, weather=None, rain=1.0, dyn_lights=(), dyn_shadows=()):
    lights = list(scene.lights) + list(dyn_lights)
    shadows = list(scene.shadows) + list(dyn_shadows)
    B = raster(scene.quads, cam, extra=dyn)
    R = raster(scene.quads, cam, mirror=True, plane=0.0, extra=dyn)
    img, spec, L, has = shade(B, lights, cam, t, shadows)
    rimg, _, _, rhas = shade(R, lights, cam, t)
    H, W = img.shape[:2]
    if sky is None:
        sky = sky_img()
    img = np.where(has[..., None], img, sky)
    # pantulan sky: flip vertikal sederhana
    rsky = sky[::-1] * .8
    rimg = np.where(rhas[..., None], rimg, rsky)

    # kabut kedalaman
    pz = up(B.pos[..., 2])
    f = np.clip((pz - 160) / 1500, 0, .72)[..., None] * has[..., None]
    fogc = np.array((.12, .13, .22), np.float32)
    img = img * (1 - f) + fogc * f
    pzr = up(R.pos[..., 2])
    fr_ = np.clip((pzr - 160) / 1500, 0, .72)[..., None] * rhas[..., None]
    rimg = rimg * (1 - fr_) + fogc * fr_

    # lantai basah: pantulan + spekular
    kind = up(B.kind)
    fl = kind == KIND_FLOOR
    if fl.any():
        pos = up(B.pos)
        wet = up(B.wet)
        if puddle is not None:
            pm = puddle(pos[..., 0], pos[..., 2])
            wet = np.clip(wet + pm, 0, 1)
        yy, xx = np.mgrid[0:H, 0:W]
        amp = 1.2 + np.clip((pos[..., 2] + 250) / 300, 0, 3)
        ox = (np.sin(pos[..., 2] * .55 + t * 2.6) * amp + np.sin(pos[..., 0] * .21 - t * 1.7) * .8).astype(np.int32)
        sx = np.clip(xx + ox, 0, W - 1)
        refl = rimg[yy, sx]
        v = cam.pos - pos
        cosv = np.abs(v[..., 1]) / (np.sqrt((v * v).sum(-1)) + 1e-6)
        fres = np.clip(.42 + .58 * (1 - cosv) ** 2, 0, 1)
        k = (wet * fres)[..., None] * fl[..., None]
        img = img * (1 - k * .8) + refl * k * np.array((1.0, 1.04, 1.16), np.float32)
        img += (spec * wet * fl)[..., None] * np.array((1.0, .86, .64), np.float32)
        # garis cahaya memanjang di aspal basah: bagian terang pantulan dioles ke bawah (ke arah kamera)
        bright = np.clip(refl - .42, 0, None) * (k * fl[..., None])
        streak = np.zeros_like(bright)
        acc = np.zeros_like(bright[0])
        for y in range(H):
            acc = acc * .955 + bright[y]
            streak[y] = acc
        streak *= fl[..., None] * (.05 + .05 * np.clip((yy[..., None] - H * .78) / (H * .22), 0, 1))
        img += streak * np.array((1.0, .95, .9), np.float32)

    img = draw_cables(img, up(B.z), cam, scene.cables, L)
    emi = up(B.emi)[..., None]
    img = bloom(img, emi)
    if weather is not None:
        zb = up(B.z)
        img = weather.rain(img, zb, L, cam, t, rain)
        img = weather.splashes(img, B, cam, t, L)
    return img, B
