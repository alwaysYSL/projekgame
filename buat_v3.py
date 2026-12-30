"""Render pratinjau 2.5D + ekspor aset untuk Godot.
Jalankan: python buat_v3.py [--cepat]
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
import karakter as K
import kota
import mesin as M
import tekstur as T

OUT = Path(__file__).parent
GAME = OUT / "game"                 # proyek Godot 4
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
    for old in (GAME / "karakter").glob("*.png"):
        old.unlink()
    meta = {}
    for name, frames in sp.items():
        fn = f"{name}_{len(frames)}f.png"
        save_sheet(frames, GAME / "karakter" / fn)
        meta[name] = dict(file=fn, frames=len(frames), frame_w=K.FW, frame_h=K.FH, telapak_y=K.FOOT,
                          fps=10 if "jalan" in name else (4 if len(frames) > 1 else 0), loop=True)
    (GAME / "karakter" / "animasi.json").write_text(json.dumps(meta, indent=1))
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
        ("gadis_hp", 4, 2, sl0 + 18, kota.ROAD, 520, False, .55),
        ("joko_diam", 7, 0, sr1 - 18, kota.ROAD, 640, True, .55),
    ]
    keys = ("animasi", "langkah", "mulai", "x", "y", "z", "balik", "bayangan")
    return [dict(zip(keys, r)) for r in rows]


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
        put(flip(im) if w["balik"] else im, w["x"], w["y"], w["z"], sh=w["bayangan"])
    # ibu berpayung berjalan ke kiri di belakang MC
    ix = 1320 - f * 3.4
    if -100 < ix < 1500:
        put(flip(sp["ibu_payung_jalan"][(f // 1) % 8]), ix, ground(ix), 34)
    # motor masuk dari jalan samping ke arah kamera
    mz = 1300 - (f % 120) * 11
    if mz > 120:
        mx = r0 + 80
        q.append(M.sprite(kota.motor_front_rider().im, mx, kota.ROAD, mz, s=1.35))
        lights.append((np.array([mx, 30, mz - 14.0]), np.array((1.0, .95, .82)), 260.0, 1.8, 0.0))
    # motor lewat di jalan utama (depan kamera), kanan ke kiri
    rx = 1900 - (f - 60) * 16
    if 60 <= f and -300 < rx < 2000:
        bike = flip(T.motor((40, 70, 140, 255)).im)
        rider = flip(sp["pengendara"][0])
        q.append(M.sprite(bike, rx, kota.ROAD, -95, s=1.3))
        q.append(M.sprite(rider, rx + 6, kota.ROAD + 20, -94, s=1.0))
        lights.append((np.array([rx - 60, 30, -105.0]), np.array((1.0, .95, .85)), 240.0, 1.6, 0.0))
        shadows.append((rx, -93, 40, 8, .5))
    return q, lights, shadows


# ---------------------------------------------------------------- ekspor untuk Godot
def export_godot(B, info, pud, sky):
    data_dir = GAME / "data"
    tex_dir = data_dir / "tekstur"
    tex_dir.mkdir(parents=True, exist_ok=True)
    for old in tex_dir.glob("*.png"):          # buang tekstur lama hasil generator ini
        old.unlink()
    seen, quads = {}, []
    for i, q in enumerate(B.S.quads):
        h = hashlib.md5(q.col.tobytes() + str(q.col.shape).encode()).hexdigest()[:10]
        if h not in seen:
            name = f"q{len(seen):03d}.png"
            Image.fromarray(q.col, "RGBA").save(tex_dir / name)
            if q.emi.any():
                Image.fromarray(q.emi, "L").save(tex_dir / name.replace(".png", "_emisi.png"))
            seen[h] = name
        quads.append(dict(tekstur=seen[h], emisi=bool(q.emi.any()), p0=q.p0.round(2).tolist(), eu=q.eu.round(2).tolist(),
                          ev=q.ev.round(2).tolist(), dua_sisi=bool(q.two), jenis=["", "permukaan", "billboard", "lantai"][q.kind],
                          basah=round(float(q.wet), 2)))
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
        warga=[dict(w, fps=round(FPS / w["langkah"], 2)) for w in warga(info)],
        kendaraan=dict(motor_depan="kendaraan/motor_depan.png", motor_samping="kendaraan/motor_samping.png",
                       pengendara="pengendara_1f.png", skala_motor_depan=1.35, skala_motor_samping=1.3),
    )
    (data_dir / "adegan.json").write_text(json.dumps(data))
    # langit (layar penuh 2x), peta genangan, dan sprite kendaraan
    Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8)).save(data_dir / "langit.png")
    Image.fromarray((pud.peta / .85 * 255).astype(np.uint8), "L").save(data_dir / "genangan.png")
    (data_dir / "kendaraan").mkdir(exist_ok=True)
    kota.motor_front_rider().im.save(data_dir / "kendaraan" / "motor_depan.png")
    T.motor((40, 70, 140, 255)).im.save(data_dir / "kendaraan" / "motor_samping.png")
    return len(seen)


# ---------------------------------------------------------------- utama
def main():
    fast = "--cepat" in sys.argv
    sp = make_cast()
    B, info = kota.build()
    pud = kota.puddle_noise()
    sky = M.sky_img()
    n_tex = export_godot(B, info, pud, sky)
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
