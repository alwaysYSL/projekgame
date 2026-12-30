# Projek Game: Gang Kota Kecil (prototipe aset)

Aset pixel art 2.5D untuk game side-scroller berlatar jalan kecil di kota kecil Indonesia pada malam hujan: gang, warung, jalan kecil, dan persimpangan. Semua aset dibuat dengan kode Python. Target akhirnya Godot 4.

Resolusi dasar 640×360, pratinjau dirender ×2 menjadi 1280×720.

## Isi

| File / folder | Isi |
|---|---|
| `mesin.py` | Perender quad 3D sederhana: kamera, rasterisasi, bayangan, langit, hujan, bloom, kabel, pantulan aspal basah |
| `tekstur.py` | Pembuat tekstur (dinding, aspal, papan nama, dan lain-lain) |
| `kota.py` | Penyusun adegan. Bangunan dibuat sebagai volume (`Massa.blok`): depan, samping, belakang, atap dak/pelana, toren, antena |
| `karakter.py` | Rig karakter 48×92 piksel, pemeran, dan MC |
| `animasi_npc.py` | Animasi NPC (Bu Sari melayani, Pak RT ngopi, montir, Joko aduk bakso, dan lain-lain) |
| `buat_v3.py` | Skrip utama: membuat karakter, merender pratinjau, dan mengekspor data Godot |
| `karakter/` | Sprite sheet karakter dan `animasi.json` (frame, ukuran, fps, loop) |
| `godot/` | `adegan.json` (quad, lampu, kabel) dan `tekstur/` untuk diimpor ke Godot |
| `pratinjau_*.png`, `pratinjau_jalan.mp4` | Gambar dan video pratinjau |
| `ANALISA_KEDALAMAN.md` | Analisa kedalaman, pemetaan ke node Godot, dan catatan revisi |

## Menjalankan

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python buat_v3.py           # render lengkap, termasuk video
python buat_v3.py --cepat   # hanya gambar diam
```

Hasil ditulis ke folder yang sama dengan skrip.

## Rencana berikutnya (Godot 4)

- Skrip impor `godot/adegan.json`, satu blok bangunan menjadi satu `MeshInstance3D`.
- NPC memakai `AnimatedSprite3D` berdasarkan `karakter/animasi.json`.
- `Camera3D` yang dirender ke `SubViewport` 640×360.
- Menutup kedua ujung level, merapikan rumah baris belakang, dan menambah detail atap pelana.
