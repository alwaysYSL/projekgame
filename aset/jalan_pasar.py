"""Pratinjau lokasi kedua (jalan pertokoan) dengan penyaji dan aturan yang sama seperti kota.build / buat_v3.

Fasad baru (bangunan_baru.py), props baru (prop_baru.py), NPC baru (npc_baru.py) dan motor baru (motor_baru.py)
disusun dengan Builder kota.py lalu dirender dengan mesin.render (hujan, pantulan, lampu), hasilnya setara
pratinjau_warung.png. Belum menyentuh repo.
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image


import kendaraan as KD
import kota
import mesin as M
import tekstur as T
from kota import TX, CURB, ROAD, Art, Massa, solid, top_of, tx
from tekstur import mul

import bangunan_pasar as BB
import motor as MB
import npc_kota as NB
import properti as PB

P = lambda *a: np.array(a, float)
SKALA_MOTOR = .92
URUT = ["ruko_konter", "laundry", "rumah_makan", "pangkas_rambut", "gang", "rumah_teras", "fotokopi", "mushola",
        "kelontong"]
WARNA = dict(ruko_konter=(150, 152, 160), laundry=(96, 150, 164), rumah_makan=(190, 170, 130), pangkas_rambut=(50, 76, 120),
             rumah_teras=(190, 160, 120), fotokopi=(200, 186, 100), mushola=(200, 200, 192), kelontong=(176, 96, 80))
# kedalaman muka bangunan (z): berselang-seling seperti kota.build supaya sisi samping dan celah terlihat
ZF = dict(ruko_konter=100, laundry=132, rumah_makan=92, pangkas_rambut=118, rumah_teras=200, fotokopi=96, mushola=164,
          kelontong=112)
CELAH = dict(laundry=72, fotokopi=48)        # lorong sempit sesudah bangunan (unit dunia)


def portal(teks, sub):
    A = Art(62, 26)
    A.rect([0, 0, 61, 25], (206, 188, 130, 255))
    A.rect([2, 2, 59, 23], (120, 40, 40, 255))
    A.text(31, 3, teks, (244, 238, 212, 255), T.F)
    A.text(31, 13, sub, (230, 224, 204, 255), T.F)
    A.grain((0, 0, 62, 26), .08, 5, 2)
    return A


def tenda(B, x0, x1, y_depan, y_belakang, z, maju, a, b):
    """Tenda/kanopi bergaris miring dari dinding ke depan + rumbai (seperti tenda warung Bu Sari)."""
    aw = kota.awning_tex(tx(x1 - x0), tx(maju + 8), a, b)
    B.tilt(aw, x0, x1, y_depan, z - maju, y_belakang, z)
    B.front(kota.awning_valance(aw.w, a, b), x0, y_depan - 8 * TX, z - maju)


def sisi_tangga(B, x, z0, z1, h, col, seed, facing):
    """Dinding samping pendek yang menutup selisih kedalaman antar bangunan (terlihat saat kamera bergeser)."""
    if z1 - z0 < 2:
        return
    A = kota.wall(tx(z1 - z0), tx(h), col, seed)
    A.side((0, 0, A.w, A.h), .7 if facing < 0 else 1.0, 1.0 if facing < 0 else .7)
    B.side_fit(A, x, z0, z1, 0, h, facing)


def bangun():
    B = kota.Builder()
    S = B.S
    MS = Massa(B)
    fronts = []
    papan = []                                    # fasad & papan nama: diperiksa MS.periksa_tumpang di akhir
    S.add(kota.skyline_tex(5, (44, 48, 80, 255), 1600, 300), (-1800, 900, 2600), (6400, 0, 0), (0, -1000, 0))
    S.add(kota.skyline_tex(9, (34, 36, 62, 255), 1400, 240, .35), (-1200, 520, 1700), (4800, 0, 0), (0, -540, 0))
    S.front(kota.masjid_tex(), 1500, -10, 1650, s=3.2)
    x0 = -160.0
    posisi, info = {}, {}
    prev = None                                   # (x1, z, tinggi) bangunan sebelumnya
    for k, nama in enumerate(URUT):
        if nama == "gang":                        # ---- gang sempit menjorok ke dalam, ditutup rumah di ujung
            g0, g1, gz = x0, x0 + 80, 620.0
            gf = Art(80, int(gz - 60))
            gf.rect([0, 0, 80, gf.h], (96, 94, 96, 255))
            for yy in range(0, gf.h, 40):
                gf.line([(0, yy), (80, yy)], (70, 68, 72, 255))
            gf.grain((0, 0, 80, gf.h), .16, 3)
            gf.rect([70, 0, 80, gf.h], (40, 44, 48, 255))                     # got terbuka
            for yy in range(0, gf.h, 60):
                gf.rect([70, yy, 80, yy + 28], (110, 106, 104, 255))
            gf.ao((0, 0, 12, gf.h), .6, 1)
            gf.ao((68, 0, 80, gf.h), 1, .6)
            B.floor(gf, g0, 60, 0, wet=.35)
            # rumah di kiri-kanan gang dimulai di belakang blok tetangga depan (yang sudah punya dinding samping
            # sendiri), supaya tidak menimpa fasad dan papan namanya
            zl = prev[1] + 170 if prev else 0.0
            zr = ZF[URUT[k + 1]] + 170 if k + 1 < len(URUT) and URUT[k + 1] in ZF else 0.0
            for j, (a, b, hgt, c) in enumerate(((104, 300, 220, (150, 130, 120, 255)), (300, 460, 180, (120, 140, 150, 255)),
                                               (460, gz, 240, (160, 120, 104, 255)))):
                a = max(a, zl)
                if b - a < 20:
                    continue
                B.side(kota.gang_side(tx(b - a), tx(hgt), c, 300 + j), g0 - (5 if j % 2 else 0), a, 0, +1)
                MS.blok(g0 - 150, g0 - (5 if j % 2 else 0), a, b, 0, hgt, c, 310 + j, sides=(False, False), back=False,
                        roof="pelana_z", rh=44, eave=12, roof_col=[(150, 74, 54, 255), (110, 70, 60, 255)][j % 2])
            for j, (a, b, hgt, c) in enumerate(((200, 380, 200, (176, 160, 130, 255)), (380, gz, 230, (130, 120, 110, 255)))):
                a = max(a, zr)
                if b - a < 20:
                    continue
                B.side(kota.gang_side(tx(b - a), tx(hgt), c, 320 + j), g1 + (5 if j else 0), a, 0, -1)
                MS.blok(g1 + (5 if j else 0), g1 + 150, a, b, 0, hgt, c, 330 + j, sides=(False, False), back=False,
                        roof="pelana_z" if j else "dak", rh=44, eave=12, extras=("toren",) if not j else ())
            B.front(kota.gang_end(), g0, 0, gz)
            MS.blok(g0 - 90, g1 + 90, gz + 2, gz + 160, 0, 200, (118, 110, 136), 340, front="auto", sides=(False, False),
                    roof="pelana_x", rh=56, eave=14, extras=("antena",))
            for px in (g0 + 2, g1 - 12):                                      # tiang portal 3D
                B.front(kota.pillar(tx(150), int(px)), px, 0, 106)
                B.side(kota.pillar(tx(150), int(px) + 1), px + 7 * TX, 106, 0, +1)
                B.side(kota.pillar(tx(150), int(px) + 2), px, 106, 0, -1)
            pt = portal("GG. MAWAR", "RT 07/03")
            px_ = g0 + (g1 - g0 - pt.w * TX) / 2                                  # di tengah mulut gang
            B.front(pt, px_, 150, 106)
            papan.append((px_, px_ + pt.w * TX, 106, 150, 150 + pt.h * TX, "gang"))
            for j, zz in enumerate((240, 420, 560)):
                sx, f = (g0, +1) if j % 2 else (g1, -1)
                B.front(kota.wall_lamp(), sx + f * 8 - 4, 118, zz)
                B.light(P(sx + f * 14, 112, zz), (255, 196, 120), 150, 1.3, .02)
            B.front(kota.jemuran_gang(tx(80)), g0, 120, 330, tag="goyang")
            B.front(kota.bendera_tali(tx(80)), g0, 170, 220)
            B.bill(kota.motor_rear((130, 40, 40, 255)), g1 - 22, 0, 380)
            for zz in (180, 300, 500):
                B.bill(T.pot(zz, zz % 2 == 0), g0 + 16 if zz % 3 else g1 - 26, 0, zz, s=1.3)
            info["gang"] = (g0, g1)
            posisi["gang"] = (g0, g1)
            x0 = g1
            prev = None
            continue

        d = BB.BANGUNAN[nama]()
        A = d["depan"]
        z = ZF[nama]
        y_dasar = 8.0 if nama == "mushola" else 0.0
        B.front(A, x0, y_dasar, z)
        x1 = x0 + A.w * TX
        fronts.append((x0, x1, z))
        papan.append((x0, x1, z, y_dasar, y_dasar + A.h * TX, nama))
        posisi[nama] = (x0, x1)
        warna = WARNA[nama]
        H = top_of(A)
        # ruang dalam menjorok di balik bukaan
        if d["lubang"] is not None:
            lx0, ly0, lx1, ly1 = d["lubang"]
            ox0, ox1 = x0 + lx0 * TX, x0 + (lx1 + 1) * TX
            ya, yb = y_dasar + (A.h - 1 - ly1) * TX, y_dasar + (A.h - ly0) * TX
            dalam = 90 if nama in ("ruko_konter", "kelontong", "rumah_makan") else 60
            B.recess(ox0, ox1, ya, yb, z, z + dalam, d["dalam"], (160, 146, 116, 255), 30 + k,
                     light=(P((ox0 + ox1) / 2, ya + (yb - ya) * .8, z + dalam * .4), (255, 214, 160), 150,
                            .7 if nama == "rumah_makan" else .9))
            if nama in ("ruko_konter", "kelontong"):                          # etalase kaca di mulut toko
                et = kota.etalase(tx(min(ox1 - ox0, 140) * .8))
                B.front(et, ox0 + 4, 0, z + 14)
                S.floor(solid((186, 132, 84, 255)), ox0 + 4, z + 14, et.h * TX, sx=et.w * TX, sz=22, wet=0)
                B.front(kota.saset(), ox0 + 10, yb - 30, z + 6)
        # rincian 3D per bangunan
        if nama == "ruko_konter":
            yb_ = (A.h - 92) * TX
            B.front(BB.balkon_tex(A.w), x0, yb_, z - 34)
            S.floor(solid((120, 122, 130, 255)), x0, z - 34, yb_, sx=A.w * TX, sz=34, wet=0)
            S.ceiling(solid((70, 66, 70)), x0, z - 34, yb_ - 1, sx=A.w * TX, sz=34)
            B.side(kota.wall(tx(34), tx(8), (120, 122, 130, 255), 3), x1, z - 34, yb_ - 6, +1)
            B.side(kota.wall(tx(34), tx(8), (120, 122, 130, 255), 4), x0, z - 34, yb_ - 6, -1)
            for j, (jx, jc) in enumerate(((30, (206, 200, 188)), (54, (60, 90, 140)), (150, (150, 68, 88)))):
                B.front(KD.kain(jc, seed=j), x0 + jx * TX, yb_ + 10 * TX, z - 34.6, tag="goyang")
            B.light(P(x0 + 70, yb_ + 30, z - 14), (255, 214, 150), 110, .8)
        if nama == "laundry":
            for j, (jx, jc) in enumerate(d["jemuran"]):
                B.front(KD.kain(jc, w=12, h=16, seed=j), x0 + jx * TX, (A.h - d["jemuran_y"]) * TX, z - 3, tag="goyang")
            kan = kota.seng_tex(tx(60), tx(30), (90, 130, 150, 255), 5)
            B.tilt(kan, x0 + 112 * TX, x1 + 2, 96, z - 26, 104, z)
            bs = kota.blade_sign([("LAUNDRY", (30, 110, 170, 255))], (250, 250, 246, 255), None)
            B.front(bs, x1 - 30, 150, z - 34)
            papan.append((x1 - 30, x1 - 30 + bs.w * TX, z - 34, 150, 150 + bs.h * TX, nama))
            B.light(P(x1 - 10, 150, z - 40), (220, 236, 255), 70, .6)
        if nama == "rumah_makan":
            lx0, ly0, lx1, ly1 = d["lubang"]
            a, b = d["tenda"]
            tenda(B, x0 + (lx0 - 4) * TX, x0 + (lx1 + 5) * TX, (A.h - ly0) * TX - 10, (A.h - ly0) * TX + 4, z, 34, a, b)
            tenda(B, x0 + 6 * TX, x0 + 108 * TX, (A.h - ly0) * TX - 10, (A.h - ly0) * TX + 4, z, 26, a, b)
            for lx in (x0 + 140 * TX, x0 + 180 * TX):
                B.front(kota.lampion(), lx, (A.h - ly0) * TX - 34, z - 16)
                B.light(P(lx + 10, (A.h - ly0) * TX - 38, z - 18), (255, 150, 80), 130, .8, .05)
        if nama == "pangkas_rambut":
            tb = BB.tiang_barber()
            px = x0 + 118 * TX
            B.front(tb, px, 70, z - 8)
            B.side(tb, px + tb.w * TX, z - 8, 70, +1)
            B.side(tb, px, z - 8, 70, -1)
            B.light(P(px + 5, 100, z - 14), (255, 140, 140), 90, .8)
        if nama == "rumah_teras":                                             # halaman berpagar + teras beratap
            zp = 104.0
            yard = Art(int(x1 - x0), int(z - zp))
            yard.rect([0, 0, yard.w, yard.h], (88, 92, 70, 255))
            yard.grain((0, 0, yard.w, yard.h), .2, 5)
            for xx in range(int(70 * TX), int(130 * TX), 12):                 # batu pijakan ke pintu
                yard.rect([xx, 6, xx + 9, yard.h - 6], (120, 116, 110, 255))
            B.floor(yard, x0, zp, 0, wet=.2)
            pg = kota.pagar(tx(x1 - x0), tx(64))
            kota.hole(pg, [tx(70 * TX), 0, tx(130 * TX), tx(64) - 15])
            B.front(pg, x0, 0, zp)
            for xs, f in ((x0, -1), (x1, +1)):
                B.side(kota.wall(tx(z - zp), tx(60), (150, 140, 128, 255), 5 + f), xs, zp, 0, f)
            ztr = z - 40                                                      # teras: atap genteng + tiang
            S.floor(solid((150, 140, 130, 255)), x0 + 4, ztr, 6, sx=A.w * TX - 8, sz=40, wet=.05)
            st = Art(tx(A.w * TX - 8), 5)
            st.rect([0, 0, st.w, 4], (150, 140, 130, 255))
            st.line([(0, 0), (st.w, 0)], (190, 182, 170, 255))
            B.front(st, x0 + 4, 0, ztr)
            roof = kota.roof_tex(tx(A.w * TX + 20), tx(50), (150, 74, 54, 255), 8)
            B.tilt(roof, x0 - 10, x1 + 10, 118, ztr - 6, 150, z)
            for px in (x0 + 10, x0 + A.w * TX / 2 - 4, x1 - 18):
                col = kota.pillar(tx(112), int(px), red=False)
                B.front(col, px, 6, ztr + 2)
                B.side(col, px + 7 * TX, ztr + 2, 6, +1)
                B.side(col, px, ztr + 2, 6, -1)
            for xx, zz in ((x0 + 30, 120), (x0 + 220, 126)):
                B.bill(T.pot(int(xx), True), xx, 0, zz, s=1.4)
            B.bill(PB.bangku_kayu(), x0 + 200, 6, ztr + 14, s=1.3)
            B.light(P(x0 + 100, 100, ztr + 10), (255, 220, 160), 120, 1.1)
            # pohon di depan pagar (lapisan di depan jalur pejalan kaki)
            tr = x1 - 30
            B.front(kota.planter(), tr - 35, 0, -36)
            B.front(kota.batang(), tr - 26, 0, -31)
            for j, (dz, dy, dx, dk) in enumerate(((-24, 150, -70, .8), (-10, 165, 40, .9), (-34, 178, -10, 1.0),
                                                  (-16, 196, 60, .85))):
                B.front(kota.pohon_layer(500 + j, dark=dk), tr + dx - 105, dy, dz)
        if nama == "fotokopi":
            a, b = d["tenda"]
            tenda(B, x0 + 4, x1 - 4, 98, 110, z, 30, a, b)
            bs = kota.blade_sign([("PRINT", (255, 250, 230, 255))], (200, 40, 40, 255), None)
            B.front(bs, x1 - 34, 160, z - 30)
            papan.append((x1 - 34, x1 - 34 + bs.w * TX, z - 30, 160, 160 + bs.h * TX, nama))
        if nama == "mushola":                                                 # halaman + tangga + dua tiang lampu
            zh = 104.0
            hal = Art(int(x1 - x0), int(z - zh))
            rr = random.Random(9)
            for yq in range(0, hal.h, 20):
                for xq in range(0, hal.w, 20):
                    hal.rect([xq + 1, yq + 1, xq + 19, yq + 19], mul((170, 170, 166), rr.uniform(.85, 1.1)))
            hal.ao((0, hal.h - 20, hal.w, hal.h), 1, .6)
            B.floor(hal, x0, zh, 0, wet=.3)
            for j, (zz, yy) in enumerate(((z - 16, 0), (z - 8, 4))):
                st = Art(tx(A.w * TX), 4)
                st.rect([0, 0, st.w, 3], (190, 190, 184, 255))
                st.line([(0, 0), (st.w, 0)], (220, 220, 214, 255))
                B.front(st, x0, yy, zz)
                S.floor(solid((190, 190, 184, 255)), x0, zz, yy + 4, sx=A.w * TX, sz=8, wet=.1)
            for xs, f in ((x0, -1), (x1, +1)):
                B.side(kota.wall(tx(z - zh), tx(46), (220, 220, 212, 255), 7 + f), xs, zh, 0, f)
            for px in (x0 + 20, x1 - 28):
                B.front(kota.tiang_tex(), px, 0, zh + 4)
                S.add(kota.lamp_head(), (px - 12, 150, zh - 6), (24, 0, 0), (0, 0, 20), two=True)
                B.light(P(px, 146, zh), (255, 220, 160), 120, .7)
        if nama == "kelontong":
            a, b = d["tenda"]
            lx0, ly0, lx1, ly1 = d["lubang"]
            tenda(B, x0 + 2, x1 - 2, (A.h - ly0) * TX - 4, (A.h - ly0) * TX + 22, z, 40, a, b)
            bs = kota.blade_sign([("PULSA", (240, 240, 230, 255)), ("GAS 3KG", (240, 240, 230, 255))], (40, 110, 70, 255), None)
            B.front(bs, x1 - 40, 160, z - 44)
            papan.append((x1 - 40, x1 - 40 + bs.w * TX, z - 44, 160, 160 + bs.h * TX, nama))
            B.light(P(x1 - 20, 170, z - 46), (120, 255, 170), 60, .5)
        roof = "pelana_x" if d["atap"] == "pelana_x" else "dak"
        # blok bervolume dengan DUA dinding samping berjendela: terlihat saat kamera bergeser, di mana pun
        # tetangganya lebih mundur atau ada lorong (dinding yang tertutup tetangga tidak tampak)
        MS.blok(x0, x1, z, z + 170, y_dasar, H, warna, 100 + k, front=None, sides=(True, True),
                roof=roof, rh=50, eave=12, extras=(("toren",) if k % 3 == 0 else ("antena",) if k % 3 == 1 else ()))
        if nama in ("laundry", "pangkas_rambut"):
            B.light(P((x0 + x1) / 2, 60, z - 20), (220, 236, 255), 150, .7)
        elif nama == "mushola":
            B.light(P((x0 + x1) / 2, 80, z - 20), (255, 214, 150), 160, .8)
        else:
            B.light(P((x0 + x1) / 2, 130, z - 30), (255, 200, 140), 130, .55)
        B.attach.append(P(x0 + 30, min(250, H), z))
        prev = (x1, z, H)
        x0 = x1
        c = CELAH.get(nama, 0)
        if c:                                                                 # lorong: lantai gelap + pagar seng di ujung
            lr = Art(int(c), 220)
            lr.rect([0, 0, lr.w, lr.h], (70, 66, 70, 255))
            lr.grain((0, 0, lr.w, lr.h), .2, 7)
            lr.ao((0, 0, lr.w, lr.h), .5, 1)
            B.floor(lr, x1, 60, 0, wet=.35)
            ujung = kota.seng_tex(tx(c), tx(120), (110, 100, 90, 255), 3)
            B.front(ujung, x1, 0, 260)
            B.bill(T.tong(), x1 + c * .3, 0, 200, s=1.25)
            B.bill(kota.motor_rear((40, 70, 130, 255)), x1 + c * .7, 0, 150)
            for zz, sx, f in ((150, x1, +1), (230, x1 + c, -1)):                 # lampu dinding di kedua sisi lorong
                B.front(kota.wall_lamp(), sx + f * 8 - 4, 118, zz)
                B.light(P(sx + f * 14, 112, zz), (255, 196, 120), 130, 1.0, .02)
            B.front(kota.jemuran_gang(tx(c)), x1, 124, 190, tag="goyang")
            x0 = x1 + c
    xend = x0
    # baris belakang: rumah & ruko di balik deretan depan agar langit tidak bolong (seperti kota.build)
    rb = random.Random(505)
    skip = [(info["gang"][0] - 160, info["gang"][1] + 160)]
    xb = -420.0
    palette = [(112, 104, 120), (96, 108, 124), (130, 112, 96), (104, 116, 104), (124, 100, 104), (90, 96, 112)]
    while xb < xend + 300:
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
    # trotoar, kanstin, aspal
    B.floor(kota.sidewalk_tex(-400, xend + 400, CURB, 104, fronts, 3), -400, CURB, 0, wet=.22)
    B.front(kota.curb_tex(tx(xend + 800)), -400, ROAD, CURB)

    def marka(A):
        for x in range(0, A.w, 70):
            A.rect([x, 128, x + 36, 131], (200, 198, 186, 255))
        A.rect([0, 0, A.w, 9], (30, 30, 38, 255))
        A.rect([0, 17, A.w, 19], (176, 174, 166, 255))
        for x in range(30, A.w, 190):                                      # kisi saluran air
            A.rect([x, 1, x + 34, 8], (26, 26, 30, 255))
            for kk in range(x + 2, x + 34, 4):
                A.line([(kk, 2), (kk, 7)], (92, 92, 96, 255))
        for y0 in (38, 96):
            A.rect([0, y0, A.w, y0 + 14], (36, 36, 46, 255))
            A.grain((0, y0, A.w, y0 + 14), .08, y0)
    B.floor(kota.asphalt_tex(int(xend + 800), 250, 11, marka), -400, -300, ROAD, wet=.32)
    # tiang listrik + lampu jalan + kabel
    tops = []
    for px in range(-120, int(xend) + 200, 520):
        pz = -42
        B.front(kota.tiang_tex(), px, 0, pz)
        B.side(kota.tiang_tex(), px + 7 * TX, pz, 0, +1)
        B.side(kota.tiang_tex(), px, pz, 0, -1)
        for y in (262, 248):
            B.front(kota.palang(), px - 26, y, pz - 2)
        lh = kota.lamp_head()
        S.add(lh, (px - 10, 236, pz - 40), (lh.w * 1.4, 0, 0), (0, 0, 36), two=True)
        B.light(P(px + 2, 228, pz - 30), (255, 220, 160), 330, 1.6, .01)
        B.S.cable(P(px + 5, 240, pz), P(px + 2, 236, pz - 36), 1, (40, 42, 50), 2)
        tops.append((px + 5, pz))
    for k in range(len(tops) - 1):
        (ax, az), (bx, bz) = tops[k], tops[k + 1]
        for j, (dy, dx) in enumerate(((264, -22), (264, 20), (250, -20), (250, 18), (226, 0), (210, 4))):
            B.S.cable(P(ax + dx, dy, az), P(bx + dx, dy + (j % 2) * 2, bz), 8 + j * 3 + (bx - ax) * .012)
    for a in B.attach:
        best = min(tops, key=lambda t: abs(t[0] - a[0]))
        B.S.cable(P(best[0], 246, best[1]), a, 6)
        B.S.cable(P(best[0] + 4, 226, best[1]), a + P(8, -10, 0), 9)
    g0, g1 = info["gang"]
    B.S.cable(P(g0, 210, 160), P(g1, 200, 190), 8)
    B.S.cable(P(g0, 220, 400), P(g1, 210, 430), 8)
    for k, lx in enumerate(range(-200, int(xend) + 400, 460)):
        B.light(P(lx, 200, -330), (255, 214, 150) if k % 2 else (226, 236, 255), 260, .9)
    # props baru: sebagian di belakang jalur pejalan kaki (z > 0), sebagian di depan (z < 0) untuk lapisan
    X = lambda n, f: posisi[n][0] + (posisi[n][1] - posisi[n][0]) * f
    pr = [("gerobak_sayur", X("ruko_konter", .8), 0, 40, 1.25), ("payung_tenda", X("rumah_teras", .5), 0, 30, 1.3),
          ("meja_kursi_plastik", X("rumah_teras", .5), 0, 32, 1.3), ("tong_drum", X("ruko_konter", .05), 0, -30, 1.25),
          ("krat_botol", X("laundry", .12), 0, 70, 1.3), ("pot_lidah_mertua", X("rumah_makan", .02), 0, 60, 1.35),
          ("tempat_sampah_pilah", X("rumah_makan", .97), 0, -34, 1.25), ("etalase_rokok", X("pangkas_rambut", .3), 0, 70, 1.3),
          ("angkringan", X("rumah_teras", .72), 0, 40, 1.3), ("kerucut_rambu", X("gang", .5), 0, -30, 1.25),
          ("gerobak_nasgor", X("rumah_teras", .22), 0, 34, 1.3), ("sepeda_onthel", X("fotokopi", .92), 0, 60, 1.25),
          ("pot_bunga_kertas", X("mushola", .04), 0, 110, 1.35), ("pot_bunga_kertas", X("mushola", .96), 0, 110, 1.35),
          ("rak_galon", X("kelontong", .88), 0, 50, 1.3), ("ember_jerigen", X("kelontong", .06), 0, -28, 1.3)]
    for n, x, y, zz, s in pr:
        B.bill(PB.PROPS[n](), x, y, zz, s=s)
    for v, n, zz in (("scoopy_krem", "laundry", 80), ("beat_putih", "mushola", 84)):
        B.bill(MB.parkir(MB.VARIAN[v]), X(n, .45), 0, zz, s=1.0)
    posisi["_akhir"] = (xend, xend)
    salah = MS.periksa_tumpang(papan)
    if salah:
        raise SystemExit("Jalan Pasar: tata letak melanggar aturan tumpang-tindih:\n  " + "\n  ".join(salah))
    return B, posisi


# ---------------------------------------------------------------- data untuk Godot (data/pasar/adegan.json)
LAJUR_MOTOR = [  # varian, z, arah (+1 = ke kanan), kecepatan, tunda, jeda
    ("activa_biru", -78.0, 1, 150.0, 2.0, 5.0),
    ("listrik_putih", -104.0, -1, 170.0, 7.0, 4.0),
    ("maxi_hitam", -80.0, 1, 135.0, 14.0, 6.0),
]


def data_godot(posisi):
    """warga (diam di tempat, beranimasi), pejalan (berjalan bolak-balik), kendaraan, dan info lokasi."""
    X = lambda n, fr: posisi[n][0] + (posisi[n][1] - posisi[n][0]) * fr
    x0, x1 = posisi[URUT[0]][0], posisi["_akhir"][0]
    warga = [  # animasi, x, y, z, balik, fps, id interaksi
        ("tukang_parkir_atur", X("laundry", .62), 0, 30, False, 8, "tukang_parkir"),
        ("pengamen_genjreng", X("rumah_makan", .78), 0, 30, True, 8, "pengamen"),
        ("mbok_jamu_tuang", X("pangkas_rambut", .2), 0, 36, False, 6, "mbok_jamu"),
        ("hansip_kentongan", X("rumah_teras", .62), 0, 44, False, 6, "hansip"),
        ("ojol_telepon", X("fotokopi", .15), 0, 26, True, 4, "ojol"),
        ("anak_jas_hujan_lompat", X("mushola", .4), 0, 8, False, 6, "anak_jas_hujan"),
        ("warga_ibu_09_diam", X("rumah_teras", .45), 6, 176, False, 2, "warga_ibu_09"),
        ("warga_kakek_06_diam", X("rumah_teras", .62), 6, 178, True, 2, "warga_kakek_06"),
    ]
    out_w = [dict(animasi=a, x=round(x, 1), y=y, z=z, balik=b, fps=f, mulai=0, skala=1.0, bayangan=.55 if y == 0 else 0,
                  id=i) for a, x, y, z, b, f, i in warga]
    dek = [n for n in sorted(NB.dekor()) if n not in ("ibu_09", "kakek_06")][:16]
    pejalan = []
    lebar = x1 - x0
    for i, n in enumerate(dek):
        arah = 1 if i % 2 else -1
        lambat = "nenek" in n or "kakek" in n
        pejalan.append(dict(id=f"warga_{n}", animasi=f"warga_{n}_jalan", animasi_diam=f"warga_{n}_diam",
                            x_awal=round(x0 + lebar * (i + .5) / len(dek), 1), z=[0, 12, -8, 24, 4][i % 5],
                            kecepatan=20.0 if lambat else 32.0 + (i % 3) * 4, x_mulai=x0 - 200 if arah > 0 else x1 + 200,
                            x_akhir=x1 + 200 if arah > 0 else x0 - 200))
    for nama, x, z, kec, arah in (("pak_haji", X("kelontong", .5), 10, 28.0, -1), ("nenek_tongkat", X("mushola", .2), 18, 12.0, 1)):
        pejalan.append(dict(id=nama, animasi=f"{nama}_jalan", animasi_diam=f"{nama}_diam", x_awal=round(x, 1), z=z,
                            kecepatan=kec, x_mulai=x0 - 200 if arah > 0 else x1 + 200, x_akhir=x1 + 200 if arah > 0 else x0 - 200))
    kend = {}
    for i, (v, z, arah, kec, tunda, jeda) in enumerate(LAJUR_MOTOR):
        a, b = (x0 - 500, x1 + 500) if arah > 0 else (x1 + 500, x0 - 500)
        kend[f"lajur_{i}"] = dict(z=z, x_mulai=a, x_akhir=b, kecepatan=kec, tunda=tunda, jeda=jeda,
                                  animasi=f"motor_{v}_samping")
    kend["skala"] = SKALA_MOTOR
    kend["keliling_roda"] = round(2 * math.pi * 11 * SKALA_MOTOR, 2)
    info = dict(mulai=x0, end=x1, gang=list(posisi["gang"]),
                area_percikan=[[x0 - 400, x1 + 400, -300.0, -50.0, 3.0], [x0 - 400, x1 + 400, -58.0, 100.0, 1.6],
                               [posisi["gang"][0], posisi["gang"][1], 100.0, 600.0, .5]],
                titik=dict(kiri=x0 + 140, kanan=x1 - 160), pintu=[dict(id="ke_gang", x=x0 + 90)],
                batas_pemain=[x0 + 60, x1 - 130], batas_kamera=[x0 + 410, x1 - 410])
    return out_w, pejalan, kend, info


def dinamis(f, posisi, sp):
    q, dl, ds = [], [], []
    X = lambda n, fr: posisi[n][0] + (posisi[n][1] - posisi[n][0]) * fr

    def put(im, x, y, z, s=1.0, sh=.55):
        q.append(M.sprite(im, x, y, z, s))
        if sh:
            ds.append((x, z + 1, 15 * s, 6, sh))

    def anim(nama, jenis, k=3, off=0):
        fr = sp[nama][jenis]
        return fr[(f // k + off) % len(fr)]

    flip = lambda im: im.transpose(Image.FLIP_LEFT_RIGHT)
    # NPC utama dengan kegiatan
    put(anim("tukang_parkir", "atur"), X("laundry", .62), 0, 30)
    put(flip(anim("pengamen", "genjreng")), X("rumah_makan", .78), 0, 30)
    put(anim("mbok_jamu", "tuang", 3), X("pangkas_rambut", .2), 0, 36)
    put(anim("hansip", "kentongan", 2), X("rumah_teras", .62), 0, 44)
    put(flip(anim("ojol", "telepon", 4)), X("fotokopi", .15), 0, 26)
    put(anim("anak_jas_hujan", "lompat", 2), X("mushola", .4), 0, 8)
    put(anim("nenek_tongkat", "jalan", 2), X("gang", .5), 0, 260 - f * 1.0)
    put(flip(anim("pak_haji", "jalan", 1)), X("kelontong", .5) - f * 3.0, 0, 10)
    # NPC dekorasi berjalan di trotoar (dua arah)
    dek = sorted(sp["dekor"])
    xs = np.linspace(posisi[URUT[0]][0], posisi[URUT[-1]][1], len(dek))
    q_ = sp["dekor"]
    put(q_["ibu_09"]["diam"][(f // 4) % 2], X("rumah_teras", .45), 6, 176)          # warga di teras rumah
    put(flip(q_["kakek_06"]["diam"][(f // 4) % 2]), X("rumah_teras", .62), 6, 178)
    for i, n in enumerate(dek):
        arah = 1 if i % 2 else -1
        x = xs[i] + arah * f * (3.0 if "nenek" not in n and "kakek" not in n else 1.8)
        zz = [0, 12, -8, 24, 4][i % 5]
        im = sp["dekor"][n]["jalan"][(f + i) % 8]
        put(im if arah > 0 else flip(im), x, 0, zz)
    # motor lewat di jalan (lajur dekat dan jauh), roda mengikuti jarak tempuh
    kel = 2 * math.pi * 11 * SKALA_MOTOR
    for i, (v, x0, zz, arah, kec) in enumerate((("activa_biru", -100, -78, 1, 150), ("listrik_putih", 2400, -104, -1, 170),
                                                 ("maxi_hitam", 800, -78, 1, 140), ("beat_hitam", 1700, -106, -1, 130),
                                                 ("scoopy_mint", 1300, -80, 1, 120), ("listrik_merah", 300, -108, -1, 160))):
        d = f / 10 * kec
        x = x0 + arah * d
        fr = sp["motor"][v]
        im = fr[int(d / kel * 5 * 8) % 8]
        q.append(M.sprite(im if arah > 0 else flip(im), x, ROAD, zz, s=SKALA_MOTOR))
        dl.append((np.array([x + arah * 46, 24, zz - 6]), np.array((1.0, .95, .85)), 170.0, .8, 0.0))
        ds.append((x, zz + 2, 31, 7, .5))
    return q, dl, ds


def siapkan_sprite():
    sp = {"dekor": {}, "motor": {}}
    sp.update(NB.utama())
    sp["dekor"] = NB.dekor()
    for v, Mo in MB.VARIAN.items():
        sp["motor"][v] = [a.im for a in MB.samping(Mo)]
    return sp


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "dok" / "pratinjau" / "pasar")
    B, posisi = bangun()
    sp = siapkan_sprite()
    pud = kota.puddle_noise()
    sky = M.sky_img()
    W = M.Weather()
    pilih = sys.argv[2:] or ["0", "1", "2", "sapu"]
    if "sapu" in pilih:                                       # kamera bergeser: sisi bangunan berubah lebar
        pilih.remove("sapu")
        from PIL import ImageDraw
        titik = [("lorong laundry", posisi["laundry"][1] + 36), ("gang mawar", sum(posisi["gang"]) / 2),
                 ("fotokopi - mushola", posisi["fotokopi"][1] + 24)]
        geser = (-260, 0, 260)
        sh = Image.new("RGB", (3 * 424, 3 * 444), (20, 20, 30))
        d = ImageDraw.Draw(sh)
        for r_, (nama, wx) in enumerate(titik):
            for c_, dx in enumerate(geser):
                cx = wx + dx
                q, dl, ds = dinamis(20, posisi, sp)
                img, _ = M.render(B.S, M.Cam(x=cx), 20, dyn=q, sky=sky, puddle=pud, weather=None, rain=0, dyn_lights=dl,
                                  dyn_shadows=ds)
                im = M.finish(img)
                sxp = int((M.VW / 2 + (wx - cx) * M.Cam(x=cx).k(100)) * M.SUP)       # posisi layar celah
                x0 = max(0, min(im.width - 420, sxp - 210))
                sh.paste(im.crop((x0, 0, x0 + 420, 420)), (c_ * 424, r_ * 444 + 22))
                d.text((c_ * 424 + 6, r_ * 444 + 5), f"{nama}: kamera {'kiri' if dx < 0 else 'kanan' if dx > 0 else 'tengah'}",
                       fill=(255, 240, 200))
        sh.save(out / "lokasi2_sapuan.png")
        print("selesai sapuan", flush=True)
    kam = [(posisi["laundry"][0] + 40, 12), (posisi["pangkas_rambut"][0] + 60, 30), (posisi["mushola"][0] - 40, 44)]
    for i in pilih:
        cx, f = kam[int(i)]
        q, dl, ds = dinamis(f, posisi, sp)
        img, _ = M.render(B.S, M.Cam(x=cx), f, dyn=q, sky=sky, puddle=pud, weather=W, dyn_lights=dl, dyn_shadows=ds)
        M.finish(img).save(out / f"lokasi2_{i}.png")
        print("selesai", i, flush=True)
