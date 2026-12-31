# Projek Game: Gang Kota Kecil

Prototipe side-scroller 2.5D pixel art berlatar jalan kecil di kota kecil Indonesia pada malam hujan: gang, warung, jalan kecil, dan persimpangan. Semua aset dibuat dengan kode Python, lalu dimainkan di Godot 4.

Resolusi dasar 640×360, ditampilkan ×2 menjadi 1280×720.

## Main di Godot

1. Pasang [Godot 4.8](https://godotengine.org/download) (versi standar, bukan .NET).
2. Buka Godot, pilih **Import**, lalu pilih `game/project.godot`.
3. Tekan **F5**. Kontrol: **A/D** atau **panah kiri/kanan** untuk berjalan, **E/Enter/Spasi** untuk bicara (dekat Bu Sari, saat ikon bicara muncul), **Esc** untuk keluar.

`pratinjau_godot.mp4` adalah rekaman Godot versi 4.1 (Movie Maker, dengan suara). Kamera, trotoar jalan samping, dan skala motor sudah berubah sejak rekaman itu.

### Main di HP Android

APK siap pasang ada di branch `apk`: https://github.com/alwaysYSL/projekgame/raw/apk/GangKotaKecil.apk (arm64, Android 7.0 ke atas). Unduh di HP, izinkan "pasang dari sumber tak dikenal", lalu buka. Kontrol sentuh: tombol panah kiri/kanan di kiri bawah, tombol gelembung di kanan bawah saat dekat Bu Sari, dan ketuk layar untuk melanjutkan dialog.

Membuat APK sendiri: pasang template ekspor Godot 4.8, Android SDK (`build-tools/36.1.0`, `platforms/android-36`, `platform-tools`), dan JDK 17. Isi path SDK dan JDK di Editor Settings, lalu pakai preset **Android** di `export_presets.cfg`. Kunci rilis diberikan lewat variabel lingkungan `GODOT_ANDROID_KEYSTORE_RELEASE_PATH`, `..._USER`, dan `..._PASSWORD` (tidak disimpan di repo).

```bash
godot --headless --export-release "Android" ../build/GangKotaKecil.apk
```

### Isi proyek `game/`

| Folder | Isi |
|---|---|
| `adegan/dunia.tscn` | Kota statis hasil impor: 409 bidang, 47 lampu, kabel, bayangan, warga beranimasi, props latar depan |
| `adegan/utama.tscn` | Adegan main: pemain, kamera, dua motor, ibu berpayung, hujan, percikan dan riak, uap bakso, suara, dialog, lingkungan, efek layar |
| `skrip/` | `kamera.gd` (kamera + pantulan), `pemain.gd`, `sprite_anim.gd`, `lampu.gd`, `pencahayaan.gd`, `kendaraan.gd`, `pejalan.gd`, `hujan.gd`, `percikan.gd`, `uap.gd`, `suara_latar.gd`, `dialog.gd`, `kontrol_sentuh.gd`, `data_jalan.gd` |
| `shader/` | `dunia.gdshader` (bidang dan sprite), `lantai.gdshader` (lantai + pantulan), `dunia_inti.gdshaderinc` (isi bersama), `cahaya.gdshaderinc` (rumus cahaya bersama), `langit`, `kabel`, `hujan`, `riak`, `percik`, `akhir` |
| `alat/` | `impor.gd` (bangun adegan dari data), `tangkap.gd` (tangkap layar), `demo.gd` (rekam demo), `uji_jalan.gd` (uji kontrol), `uji_sentuh.gd` (uji tombol sentuh) |
| `data/` | `adegan.json`, `tekstur/`, `langit.png`, `genangan.png` (semua dari Python) |
| `karakter/` | Sprite sheet karakter, motor, burung, dan `animasi.json` |
| `ui/` | Ikon bicara, kotak dialog, potret, tombol sentuh (dari Python) |
| `suara/` | Suara OGG. Sumber dan lisensi di `suara/KREDIT.md` |
| `font/` | Press Start 2P (OFL) |

Satuan dunia = 1 piksel sprite karakter (sekitar 2 cm). Sumbu x ke kanan, y ke atas, dan kamera menghadap -z.

### Menyunting

- **Lampu:** pilih node di `Dunia/Lampu` atau tambahkan node baru dengan skrip `lampu.gd`. Atur `warna`, `jangkauan`, `energi`, dan `kedip`. Hasilnya langsung terlihat di editor.
- **Warga:** node di `Dunia/Warga` memakai `SpriteAnim`. Ganti `animasi` dengan nama dari `karakter/animasi.json`.
- **Kamera:** atur `batas_kiri`, `batas_kanan`, dan `kehalusan` di node `Kamera`.
- **Glow dan suasana:** atur `Environment` di node `Lingkungan`.

### Setelah mengubah aset Python

```bash
python buat_v3.py --cepat          # tulis ulang game/data dan game/karakter
cd game
godot --headless --import
godot --headless --script res://alat/impor.gd            # buat ulang dunia.tscn
godot --headless --script res://alat/impor.gd -- --utama # juga utama.tscn (suntingan di sana hilang)
```

`dunia.tscn` selalu dibuat ulang. Jadi simpan suntingan Anda di `utama.tscn` atau di adegan lain.

## Pembuat aset (Python)

| File | Isi |
|---|---|
| `mesin.py` | Perender quad 3D untuk pratinjau: kamera, rasterisasi, cahaya, langit, hujan, bloom, kabel, pantulan |
| `tekstur.py` | Pembuat tekstur (dinding, aspal, papan nama, dan lain-lain) |
| `kota.py` | Penyusun kota. Bangunan berupa volume (`Massa.blok`) |
| `kendaraan.py` | Motor (samping/depan/3/4, roda berjeruji), burung sangkar, jemuran, props |
| `karakter.py` | Rig karakter 48×92 piksel, pemeran, dan MC |
| `animasi_npc.py` | Animasi kegiatan NPC |
| `buat_v3.py` | Skrip utama: membuat karakter, pratinjau, dan mengekspor ke `game/` |
| `ANALISA_KEDALAMAN.md` | Analisa kedalaman, catatan revisi, dan cara kerja port Godot |

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python buat_v3.py           # render lengkap, termasuk pratinjau_jalan.mp4
python buat_v3.py --cepat   # hanya gambar diam dan ekspor ke game/
```

## Kekurangan yang diketahui

- Rumah baris belakang masih sederhana, dan atap pelana belum punya talang atau genteng rusak.
- Baru satu interaksi (Bu Sari). Belum ada perpindahan antar-adegan.
- Belum diuji di GPU sungguhan, baru di perender perangkat lunak (lavapipe), termasuk renderer Mobile yang dipakai di HP.
