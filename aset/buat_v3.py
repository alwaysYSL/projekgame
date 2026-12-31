"""Render pratinjau 2.5D + ekspor aset untuk Godot.
Jalankan dari akar repo: python aset/buat_v3.py [--cepat]
Butuh: Pillow, numpy, imageio-ffmpeg (untuk MP4).
"""
import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import animasi_npc as AN
import jalan_pasar as JP
import karakter as K
import kendaraan as KD
import kota
import mesin as M
import motor as MB
import npc_kota as NB
import tekstur as T

AKAR = Path(__file__).resolve().parent.parent
GAME = AKAR / "game"                # proyek Godot 4
OUT = AKAR / "dok" / "pratinjau"    # gambar dan video pratinjau
FPS = 10


def save_sheet(frames, path):
    sh = Image.new("RGBA", (K.FW * len(frames), K.FH))
    for i, f in enumerate(frames):
        sh.alpha_composite(f, (K.FW * i, 0))
    path.parent.mkdir(parents=True, exist_ok=True)
    sh.save(path)


def flip(im):
    return im.transpose(Image.FLIP_LEFT_RIGHT)


# ---------------------------------------------------------------- pemeran
def _atas(frames, fh):
    """Tinggi piksel tertinggi yang terisi (kepala/payung) diukur dari dasar frame, untuk letak ikon bicara."""
    top = fh
    for f in frames:
        kotak = f.getchannel("A").getbbox()
        if kotak:
            top = min(top, kotak[1])
    return fh - top


def make_cast():
    C = K.cast()
    mc_walk = [K.person(K.MC, "walk", 2 * math.pi * i / 8) for i in range(8)]
    mc_idle34 = [K.person34(K.MC, b, blink=(i == 3)) for i, b in enumerate((0, 0, 1, 1, 1, 0))]
    mc_idle = [K.person(K.MC, "idle", b) for b in (0, 0, 1, 1)]
    C["ibu_payung"].extra["payung"] = (58, 84, 140)
    sp = {
        "mc_jalan": mc_walk, "mc_diam_34": mc_idle34, "mc_diam_samping": mc_idle,
        "ibu_payung_jalan": [K.person(C["ibu_payung"], "walk", 2 * math.pi * i / 8) for i in range(8)],
        "pak_rt_duduk": [K.person(C["pak_rt"], "sit", 0), K.person(C["pak_rt"], "sit", 0, blink=True)],
        "mbah_jongkok": [K.person(C["mbah"], "squat", 0)],
        "bu_sari_diam": [K.person(C["bu_sari"], "idle", b) for b in (0, 1)],
        "joko_diam": [K.person(C["joko"], "idle", b) for b in (0, 1)],
        "mas_kacamata_duduk": [K.person(C["mas_kacamata"], "sit", 0)],
        "pemuda_duduk": [K.person(C["pemuda_jabrik"], "sit", 0)],
        "montir_jongkok": [K.person(C["montir"], "squat", 0)],
        "anak_diam": [K.person(C["anak"], "idle", b) for b in (0, 1)],
        "gadis_diam": [K.person(C["gadis"], "idle", b) for b in (0, 1)],
        "pengendara": [K.person(C["pemuda_jabrik"], "sit", 0)],
    }
    sp.update(AN.semua(C))                       # animasi kegiatan NPC (loop)
    for nama, anim in NB.dekor().items():         # warga pengisi keramaian (jalan + diam)
        for a, fr in anim.items():
            sp[f"warga_{nama}_{a}"] = fr
    for nama, anim in NB.utama().items():         # NPC utama lokasi Jalan Pasar
        for a, fr in anim.items():
            sp[f"{nama}_{a}"] = fr
    lain = lembar_lain()
    for old in (GAME / "karakter").glob("*.png"):
        old.unlink()
    meta = {}
    for name, frames in sp.items():
        fn = f"{name}_{len(frames)}f.png"
        save_sheet(frames, GAME / "karakter" / fn)
        meta[name] = dict(file=fn, frames=len(frames), frame_w=K.FW, frame_h=K.FH, telapak_y=K.FOOT,
                          fps=10 if "jalan" in name else (4 if len(frames) > 1 else 0), loop=True,
                          atas=_atas(frames, K.FH))
    for name, (frames, fps) in lain.items():
        fn = f"{name}_{len(frames)}f.png"
        fw, fh = frames[0].w, frames[0].h
        col = Image.new("RGBA", (fw * len(frames), fh))
        emi = Image.new("L", (fw * len(frames), fh))
        for i, a in enumerate(frames):
            col.alpha_composite(a.im, (fw * i, 0))
            emi.paste(a.e, (fw * i, 0))
        col.save(GAME / "karakter" / fn)
        if emi.getbbox():
            emi.save(GAME / "karakter" / fn.replace(".png", "_emisi.png"))
        meta[name] = dict(file=fn, frames=len(frames), frame_w=fw, frame_h=fh, telapak_y=fh - 1, fps=fps, loop=True,
                          atas=_atas([a.im for a in frames], fh))
        sp[name] = [a.im for a in frames]
    (GAME / "karakter" / "animasi.json").write_text(json.dumps(meta, indent=1))
    for imp in (GAME / "karakter").glob("*.png.import"):     # .import yatim (gambarnya sudah tidak dibuat)
        if not imp.with_suffix("").exists():
            imp.unlink()
    # lembar perbandingan
    names = ["mc_diam_34", "mc_diam_samping", "pak_rt_duduk", "mbah_jongkok", "bu_sari_diam", "ibu_payung_jalan",
             "joko_diam", "mas_kacamata_duduk", "pemuda_duduk", "montir_jongkok", "anak_diam", "gadis_diam"]
    sheet = Image.new("RGBA", (K.FW * len(names), K.FH), (84, 88, 110, 255))
    for i, n in enumerate(names):
        sheet.alpha_composite(sp[n][0], (K.FW * i, 0))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(OUT / "pratinjau_pemeran.png")
    # lembar animasi NPC: satu baris per kegiatan
    an = list(AN.semua(C).keys())
    cols = max(len(sp[n]) for n in an)
    sh = Image.new("RGBA", (K.FW * cols, K.FH * len(an)), (84, 88, 110, 255))
    for r_, n in enumerate(an):
        for c_, fr in enumerate(sp[n]):
            sh.alpha_composite(fr, (K.FW * c_, K.FH * r_))
    sh.resize((sh.width * 3, sh.height * 3), Image.NEAREST).save(OUT / "pratinjau_animasi_npc.png")
    # GIF animasi NPC (diperbesar 3x)
    gif = []
    for i in range(24):
        fr = Image.new("RGBA", (K.FW * len(an), K.FH), (84, 88, 110, 255))
        for c_, n in enumerate(an):
            fr.alpha_composite(sp[n][i % len(sp[n])], (K.FW * c_, 0))
        gif.append(fr.resize((fr.width * 3, fr.height * 3), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
    gif[0].save(OUT / "pratinjau_animasi_npc.gif", save_all=True, append_images=gif[1:], duration=160, loop=0)
    return sp


def lembar_lain():
    """Sprite non-manusia: motor + pengendara (samping, 3/4, depan) dan burung di sangkar."""
    out = {"burung_sangkar": (KD.burung(), 3)}
    for v, mo in MB.VARIAN.items():               # motor matic baru (motor.py): 6 arah per varian
        for jenis, (frames, fps) in MB.lembar(mo).items():
            out[f"motor_{v}_{jenis}"] = (frames, fps)
    return out


def export_ui(sp):
    """Gambar UI pixel art: ikon bicara, kotak dialog (nine-patch), potret wajah, tombol layar sentuh."""
    d = GAME / "ui"
    d.mkdir(exist_ok=True)
    for k in range(2):                                            # ikon gelembung bicara, 2 frame
        im = Image.new("RGBA", (18, 16))
        A = T.Art(18, 16)
        A.d.rounded_rectangle([1, 1, 16, 11], 3, fill=(246, 242, 228, 255), outline=(30, 28, 40, 255))
        A.poly([(4, 11), (8, 11), (4, 15)], (246, 242, 228, 255))
        A.line([(4, 11), (4, 15), (8, 11)], (30, 28, 40, 255))
        for i, x in enumerate((5, 8, 11)):
            dy = -1 if (i == k or i == k + 1) else 0
            A.rect([x, 6 + dy, x + 1, 7 + dy], (60, 56, 80, 255))
        A.im.save(d / f"ikon_bicara_{k}.png")
    A = T.Art(24, 24)                                             # kotak dialog
    A.rect([0, 0, 23, 23], (16, 18, 34, 235))
    A.rect([1, 1, 22, 22], (226, 218, 196, 255))
    A.rect([3, 3, 20, 20], (16, 18, 34, 235))
    A.rect([4, 4, 19, 4], (44, 48, 80, 235))
    for x, y in ((0, 0), (23, 0), (0, 23), (23, 23)):
        A.rect([x, y, x, y], (0, 0, 0, 0))
    A.im.save(d / "kotak_dialog.png")
    potret = [("bu_sari", "bu_sari_diam"), ("mc", "mc_diam_34"), ("joko", "joko_diam"), ("pak_rt", "pak_rt_duduk"),
              ("ibu_payung", "ibu_payung_jalan"),
              ("mbah", "mbah_jongkok"), ("montir", "montir_jongkok"), ("anak", "anak_diam"), ("gadis", "gadis_diam"),
              ("mas_kacamata", "mas_kacamata_duduk"), ("pemuda", "pemuda_duduk")]
    potret += [(n, f"{n}_diam") for n in NB.utama()] + [(f"warga_{n}", f"warga_{n}_diam") for n in NB.dekor()]
    for nama, anim in potret:                     # potret 32x32 dari frame pertama
        fr = sp[anim][0]
        box = fr.getbbox()
        cx = (box[0] + box[2]) // 2
        crop = fr.crop((cx - 16, box[1] - 4, cx + 16, box[1] + 28))
        bg = Image.new("RGBA", (32, 32), (44, 48, 80, 255))
        bg.alpha_composite(crop)
        bg.save(d / f"potret_{nama}.png")
    for nama, gambar in (("kiri", "panah"), ("kanan", "panah"), ("bicara", "gelembung"), ("jeda", "jeda")):  # tombol sentuh
        for tekan in (False, True):
            A = T.Art(40, 40)
            isi = (236, 230, 214, 120) if tekan else (20, 22, 40, 110)
            garis = (236, 230, 214, 210) if not tekan else (255, 250, 236, 240)
            A.d.ellipse([1, 1, 38, 38], fill=isi, outline=garis, width=2)
            tinta = (20, 22, 40, 230) if tekan else (236, 230, 214, 220)
            if gambar == "panah":
                pts = [(25, 11), (25, 29), (13, 20)] if nama == "kiri" else [(15, 11), (15, 29), (27, 20)]
                A.d.polygon(pts, fill=tinta)
            elif gambar == "jeda":
                A.d.rectangle([13, 11, 17, 29], fill=tinta)
                A.d.rectangle([23, 11, 27, 29], fill=tinta)
            else:
                A.d.rounded_rectangle([10, 11, 30, 25], 4, fill=tinta)
                A.d.polygon([(14, 25), (19, 25), (14, 30)], fill=tinta)
                for x in (14, 19, 24):
                    A.d.rectangle([x, 17, x + 1, 18], fill=isi[:3] + (255,))
            A.im.save(d / f"tombol_{nama}{'_tekan' if tekan else ''}.png")


# ---------------------------------------------------------------- jalur kendaraan
def jalur_simpang(info):
    """Motor dari jalan samping (lajur kiri, lalu lintas Indonesia) lurus ke arah kamera,
    lalu belok kanan (ke +x) ke lajur jalan utama di sisi kamera."""
    r0, r1 = info["simpang"]
    return dict(x=r0 + (r1 - r0) * .3, z_mulai=1300.0, z_lajur=-112.0, jari=70.0, x_akhir=2700.0, kecepatan=95.0, jeda=2.5)


def titik_simpang(j, d):
    """Posisi (x, z) dan arah hadap (derajat: 0 = ke kamera, 90 = ke kanan) pada jarak tempuh d."""
    lurus = j["z_mulai"] - (j["z_lajur"] + j["jari"])
    busur = math.pi / 2 * j["jari"]
    if d < lurus:
        return j["x"], j["z_mulai"] - d, 0.0
    if d < lurus + busur:
        th = (d - lurus) / j["jari"]
        cx, cz = j["x"] + j["jari"], j["z_lajur"] + j["jari"]
        return cx - j["jari"] * math.cos(th), cz - j["jari"] * math.sin(th), math.degrees(th)
    return j["x"] + j["jari"] + (d - lurus - busur), j["z_lajur"], 90.0


def panjang_simpang(j):
    return (j["z_mulai"] - (j["z_lajur"] + j["jari"])) + math.pi / 2 * j["jari"] + (j["x_akhir"] - j["x"] - j["jari"])


JALUR_UTAMA = dict(z=-78.0, x_mulai=2300.0, x_akhir=-500.0, kecepatan=160.0, tunda=6.0, jeda=4.0)
SKALA_MOTOR = .92                              # motor + pengendara sedikit lebih rendah dari orang berdiri
MOTOR_SIMPANG = "motor_listrik_merah"           # varian motor.py yang berbelok dari jalan samping
MOTOR_UTAMA = "motor_activa_biru_samping"
KELILING_RODA = 2 * math.pi * 11 * SKALA_MOTOR  # unit dunia per putaran roda


# ---------------------------------------------------------------- jadwal adegan
def timeline(info, n_frames):
    """Posisi MC dan kamera per frame."""
    plan = []
    x = 250.0
    for f in range(n_frames):
        if f < 22:
            state = "idle34"
        elif x < 1480:
            state = "walk"
            x += 6.2
        else:
            state = "idle34"
        plan.append((state, x))
    return plan


# animasi warga -> id interaksi di cerita/cerita.json (warga tanpa id tidak bisa diajak bicara)
ID_WARGA = {"bu_sari_melayani": "bu_sari", "pak_rt_ngopi": "pak_rt", "mbah_kipas": "mbah", "montir_kunci": "montir",
            "joko_aduk_bakso": "joko", "mas_kacamata_hp": "mas_kacamata", "pemuda_makan_mie": "pemuda",
            "anak_bola": "anak", "gadis_hp": "gadis", "joko_diam": "joko_kedua"}


def warga(info):
    """Penempatan NPC: animasi, posisi dunia, arah hadap, langkah frame (frame video per frame animasi)."""
    g0, _ = info["gang"]
    px0, pz0 = info["pos_ronda"]
    w0, _ = info["warkop"]
    sl0, sr1 = info["simpang_dinding"]
    rows = [  # animasi, langkah, mulai, x, y, z, balik, bayangan
        ("bu_sari_melayani", 3, 0, 262, 12, 128, False, 0),          # berdiri di lantai warung yang ditinggikan
        ("pak_rt_ngopi", 3, 0, px0 + 40, 22, pz0 + 50, False, 0),
        ("mbah_kipas", 2, 0, g0 + 24, 0, 118, False, .55),
        ("montir_kunci", 2, 0, 1000 - 230, 0, 46, True, .55),
        ("joko_aduk_bakso", 2, 0, info["tree"] + 232, 0, 32, True, .55),
        ("mas_kacamata_hp", 4, 0, w0 + 78, 34, 106, True, 0),
        ("pemuda_makan_mie", 3, 3, w0 + 196, 34, 116, False, 0),
        ("anak_bola", 2, 0, g0 + 50, 0, 300, False, .55),
        ("gadis_hp", 4, 0, g0 + 30, 0, 470, True, .55),
        ("gadis_hp", 4, 2, sl0 + 18, 0, 520, False, .55),
        ("joko_diam", 7, 0, sr1 - 18, 0, 640, True, .55),
    ]
    keys = ("animasi", "langkah", "mulai", "x", "y", "z", "balik", "bayangan")
    out = [dict(zip(keys, r), skala=1.0) for r in rows]
    # burung kenari di sangkar (sangkar: bill x -20, y 130, z 70, skala 1.35)
    out.append(dict(animasi="burung_sangkar", langkah=3, mulai=0, x=-19.0, y=130 + 9 * 1.35, z=70.6, balik=False,
                    bayangan=0, skala=1.35))
    return out


def dynamic(sp, info, f, mc_state, mc_x, B):
    t = f
    q, lights, shadows = [], [], []

    def put(im, x, y, z, sh=.55, s=1.0):
        q.append(M.sprite(im, x, y, z, s))
        if sh:
            shadows.append((x, z + 1, 15 * s, 6, sh))

    def anim(name, k=3, off=0):
        fr = sp[name]
        return fr[(f // k + off) % len(fr)]

    r0, r1 = info["simpang"]

    def ground(x):                      # turun ke aspal saat menyeberang jalan samping
        return kota.ROAD if r0 + 2 < x < r1 - 2 else 0.0

    # MC
    if mc_state == "walk":
        put(sp["mc_jalan"][(f // 1) % 8], mc_x, ground(mc_x), 0)
    else:
        put(sp["mc_diam_34"][(f // 4) % 6], mc_x, 0, 0)
    # warga dengan animasi kegiatan (daftar yang sama diekspor ke Godot)
    for w in warga(info):
        fr = sp[w["animasi"]]
        im = fr[(f // w["langkah"] + w["mulai"]) % len(fr)]
        put(flip(im) if w["balik"] else im, w["x"], w["y"], w["z"], sh=w["bayangan"], s=w["skala"])
    # ibu berpayung berjalan ke kiri di belakang MC
    ix = 1320 - f * 3.4
    if -100 < ix < 1500:
        put(flip(sp["ibu_payung_jalan"][(f // 1) % 8]), ix, ground(ix), 34)
    # motor dari jalan samping: lurus ke kamera lalu belok kanan ke jalan utama
    j = jalur_simpang(info)
    d = (f / FPS * j["kecepatan"]) % (panjang_simpang(j) + j["jeda"] * j["kecepatan"])
    if d < panjang_simpang(j):
        mx, mz, hd = titik_simpang(j, d)
        nama = MOTOR_SIMPANG + ("_depan" if hd < 22.5 else ("_34" if hd < 67.5 else "_samping"))
        fr = sp[nama]
        im = fr[int(d / KELILING_RODA * 5 * len(fr)) % len(fr)] if nama.endswith("samping") else fr[(f // 3) % len(fr)]
        q.append(M.sprite(im, mx, kota.ROAD, mz, s=SKALA_MOTOR))
        hx, hz = math.sin(math.radians(hd)), -math.cos(math.radians(hd))
        lights.append((np.array([mx + hx * 24, 24, mz + hz * 24]), np.array((1.0, .95, .82)), 170.0, .8, 0.0))
        shadows.append((mx, mz + 1, 14 + 17 * hd / 90, 7, .5))
    # motor lewat di jalan utama (lajur dekat trotoar), kanan ke kiri
    ju = JALUR_UTAMA
    rx = ju["x_mulai"] - (f / FPS - ju["tunda"]) * ju["kecepatan"]
    if f / FPS >= ju["tunda"] and ju["x_akhir"] < rx < ju["x_mulai"]:
        fr = sp[MOTOR_UTAMA]
        im = flip(fr[int((ju["x_mulai"] - rx) / KELILING_RODA * 5 * len(fr)) % len(fr)])
        q.append(M.sprite(im, rx, kota.ROAD, ju["z"], s=SKALA_MOTOR))
        lights.append((np.array([rx - 46, 24, ju["z"] - 6]), np.array((1.0, .95, .85)), 170.0, .8, 0.0))
        shadows.append((rx, ju["z"] + 2, 31, 7, .5))
    return q, lights, shadows


# ---------------------------------------------------------------- ekspor untuk Godot
def _tulis_quads(B, tex_dir):
    """Tekstur unik ke tex_dir (qNNN.png + _emisi.png) dan daftar quad untuk adegan.json."""
    tex_dir.mkdir(parents=True, exist_ok=True)
    for old in tex_dir.glob("*.png"):
        old.unlink()
    seen, quads = {}, []
    for q in B.S.quads:
        h = hashlib.md5(q.col.tobytes() + str(q.col.shape).encode()).hexdigest()[:10]
        if h not in seen:
            name = f"q{len(seen):03d}.png"
            Image.fromarray(q.col, "RGBA").save(tex_dir / name)
            if q.emi.any():
                Image.fromarray(q.emi, "L").save(tex_dir / name.replace(".png", "_emisi.png"))
            seen[h] = name
        quads.append(dict(tekstur=seen[h], emisi=bool(q.emi.any()), p0=q.p0.round(2).tolist(), eu=q.eu.round(2).tolist(),
                          ev=q.ev.round(2).tolist(), dua_sisi=bool(q.two), jenis=["", "permukaan", "billboard", "lantai"][q.kind],
                          basah=round(float(q.wet), 2), tag=q.tag))
    for imp in tex_dir.glob("*.png.import"):                 # .import yatim
        if not imp.with_suffix("").exists():
            imp.unlink()
    return quads, len(seen)


def export_pasar():
    """Lokasi kedua (jalan_pasar.py) ke game/data/pasar/: adegan.json + tekstur/. Langit dan genangan dipakai bersama."""
    B, posisi = JP.bangun()
    warga_p, pejalan, kend, info = JP.data_godot(posisi)
    data_dir = GAME / "data" / "pasar"
    quads, n = _tulis_quads(B, data_dir / "tekstur")
    data = dict(
        catatan="Lokasi Jalan Pasar. Format sama dengan data/adegan.json.",
        kamera=dict(D=M.Cam().D, tinggi=M.Cam().h, horizon_px=M.Cam().hz, resolusi=[M.VW, M.VH]),
        quads=quads,
        lampu=[dict(pos=p.round(1).tolist(), warna=c.round(3).tolist(), jangkauan=r, energi=k, kedip=fl)
               for p, c, r, k, fl in B.S.lights],
        kabel=[dict(titik=p.round(1).tolist(), tebal=w) for p, c, w in B.S.cables],
        bayangan=[dict(x=round(x, 1), z=round(z, 1), rx=round(rx, 1), rz=round(rz, 1), kuat=k) for x, z, rx, rz, k in B.S.shadows],
        info=info, jalan=dict(trotoar_y=0.0, aspal_y=kota.ROAD, fps_video=FPS), warga=warga_p, pejalan=pejalan,
        kendaraan=kend)
    (data_dir / "adegan.json").write_text(json.dumps(data))
    return n


def export_godot(B, info, pud, sky):
    data_dir = GAME / "data"
    tex_dir = data_dir / "tekstur"
    quads, n_unik = _tulis_quads(B, tex_dir)
    data = dict(
        catatan="Koordinat dunia: x kanan, y atas, z menjauh dari kamera. Quad = p0 + u*eu + v*ev (u,v 0..1, v=0 di tepi atas tekstur).",
        kamera=dict(D=M.Cam().D, tinggi=M.Cam().h, horizon_px=M.Cam().hz, resolusi=[M.VW, M.VH],
                    fov_horizontal_derajat=round(2 * math.degrees(math.atan(M.VW / 2 / M.Cam().D)), 1)),
        quads=quads,
        lampu=[dict(pos=p.round(1).tolist(), warna=c.round(3).tolist(), jangkauan=r, energi=k, kedip=fl)
               for p, c, r, k, fl in B.S.lights],
        kabel=[dict(titik=p.round(1).tolist(), tebal=w) for p, c, w in B.S.cables],
        bayangan=[dict(x=round(x, 1), z=round(z, 1), rx=round(rx, 1), rz=round(rz, 1), kuat=k) for x, z, rx, rz, k in B.S.shadows],
        info={k: (list(v) if isinstance(v, tuple) else v) for k, v in info.items()},
        jalan=dict(trotoar_y=0.0, aspal_y=kota.ROAD, fps_video=FPS),
        warga=[dict(w, fps=round(FPS / w["langkah"], 2), id=ID_WARGA.get(w["animasi"], "")) for w in warga(info)],
        pejalan=[dict(id="ibu_payung", animasi="ibu_payung_jalan", animasi_diam="ibu_payung_jalan", x_awal=1320.0, z=34.0,
                      kecepatan=34.0, x_mulai=1500.0, x_akhir=-100.0)],
        kendaraan=dict(simpang=dict(jalur_simpang(info), animasi_depan=MOTOR_SIMPANG + "_depan",
                                    animasi_34=MOTOR_SIMPANG + "_34", animasi_samping=MOTOR_SIMPANG + "_samping"),
                       utama=dict(JALUR_UTAMA, animasi=MOTOR_UTAMA),
                       skala=SKALA_MOTOR, keliling_roda=round(KELILING_RODA, 2)),
    )
    info_g = data["info"]
    info_g.setdefault("titik", dict(kiri=250.0, kanan=info["end"] - 200.0))
    info_g.setdefault("pintu", [dict(id="ke_pasar", x=info["end"] - 170.0)])
    info_g.setdefault("batas_pemain", [120.0, info["end"] - 130.0])
    info_g.setdefault("batas_kamera", [300.0, info["end"] - 410.0])
    (data_dir / "adegan.json").write_text(json.dumps(data))
    # langit (layar penuh 2x), peta genangan, dan sprite kendaraan
    Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8)).save(data_dir / "langit.png")
    Image.fromarray((pud.peta / .85 * 255).astype(np.uint8), "L").save(data_dir / "genangan.png")
    for old in (data_dir / "kendaraan").glob("*"):          # sprite kendaraan kini ada di karakter/
        old.unlink()
    if (data_dir / "kendaraan").exists():
        (data_dir / "kendaraan").rmdir()
    return n_unik


# ---------------------------------------------------------------- utama
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fast = "--cepat" in sys.argv
    sp = make_cast()
    export_ui(sp)
    B, info = kota.build()
    pud = kota.puddle_noise()
    sky = M.sky_img()
    n_tex = export_godot(B, info, pud, sky)
    print("tekstur unik Jalan Pasar:", export_pasar())
    W = M.Weather()

    def frame(f, state, x, cam_x):
        dq, dl, ds = dynamic(sp, info, f, state, x, B)
        cam = M.Cam(x=cam_x)
        img, _ = M.render(B.S, cam, f, dyn=dq, sky=sky, puddle=pud, weather=W, dyn_lights=dl, dyn_shadows=ds)
        return M.finish(img)

    stills = {"pratinjau_warung.png": (8, "idle34", 250, 300), "pratinjau_gang.png": (40, "walk", 420, 450),
              "pratinjau_persimpangan.png": (130, "walk", 970, 990), "pratinjau_warkop_apotek.png": (175, "walk", 1250, 1300)}
    for name, (f, st, x, cx) in stills.items():
        frame(f, st, x, cx).save(OUT / name)
    print("tekstur unik:", n_tex)
    if fast:
        return

    n = 236
    plan = timeline(info, n)
    ff = subprocess.Popen([__import__("imageio_ffmpeg").get_ffmpeg_exe(), "-loglevel", "error", "-y", "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-s", f"{M.VW * M.SUP}x{M.VH * M.SUP}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", str(OUT / "pratinjau_jalan.mp4")],
                          stdin=subprocess.PIPE)
    cam_x = plan[0][1] + 50
    for f, (st, x) in enumerate(plan):
        target = x + 50
        cam_x += (target - cam_x) * .18                 # kamera menyusul dengan halus
        ff.stdin.write(frame(f, st, x, cam_x).tobytes())
        if f % 20 == 0:
            print("frame", f, flush=True)
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main()
