# Projek Game: Gang Kota Kecil

Prototipe side-scroller 2.5D pixel art berlatar jalan kecil di kota kecil Indonesia pada malam hujan: gang, warung, jalan kecil, dan persimpangan. Semua aset dibuat dengan kode Python, lalu dimainkan di Godot 4.

Resolusi dasar 640×360, ditampilkan ×2 menjadi 1280×720.

## Main di Godot

1. Pasang [Godot 4.8](https://godotengine.org/download) (versi standar, bukan .NET).
2. Buka Godot, pilih **Import**, lalu pilih `game/project.godot`.
3. Tekan **F5**. Kontrol: **A/D** atau **panah kiri/kanan** untuk berjalan, **E/Enter/Spasi** untuk bicara (dekat Bu Sari, saat ikon bicara muncul), **F3** untuk panel performa, **Esc** untuk keluar.

`pratinjau_godot.mp4` adalah rekaman Godot versi 4.1 (Movie Maker, dengan suara). Kamera, trotoar jalan samping, dan skala motor sudah berubah sejak rekaman itu.

### Main di HP Android

APK ada di halaman [Releases](https://github.com/alwaysYSL/projekgame/releases) (prerelease "Prototipe ..."). Unduh di HP, izinkan "pasang dari sumber tak dikenal", lalu buka. APK uji coba lama (0.4.2) masih ada di branch `apk`.

- Kontrol sentuh: panah kiri/kanan di kiri bawah, gelembung bicara di kanan bawah saat dekat Bu Sari, ketuk layar untuk melanjutkan dialog.
- Layar penuh tanpa bingkai hitam: lebar dunia yang terlihat mengikuti layar (misalnya 800x360 di HP 20:9), skala tetap bilangan bulat jadi piksel tetap tajam.
- Panel performa: ketuk **FPS** di kiri atas (atau tekan **F3** di PC). Isinya FPS, waktu frame, waktu CPU/GPU, draw call, lampu aktif, memori, ukuran layar, GPU, grafik waktu frame, dan sakelar efek (pantulan, glow, hujan, percikan, uap, grid lampu, pantulan setengah resolusi, pantulan 30 Hz). Di HP, pantulan setengah resolusi menyala sejak awal, dan pantulan otomatis diperbarui 30 kali per detik selama frame sering terlambat (baris kedua panel menulis "pantulan 30 Hz"), lalu kembali ke 60. Tombol **Ukur** menjalankan 9 susunan diagnosa (5 detik per susunan, sekitar 45 detik) dan menampilkan ms per frame, waktu skrip, serta waktu CPU per frame dan nama thread yang paling sibuk. Susunannya: semua efek, semua efek mati, tanpa dunia, lalu lima susunan motor (diam di layar, motor jalan utama melintas, motor jalan samping berbelok, suara motor saja, dua motor dengan suara), dan ulangan susunan pertama untuk melihat apakah HP melambat karena panas. Di luar susunan motor, motor tidak lewat. Di Android batas 60 FPS tetap berlaku, jadi 16,7-17 ms berarti cukup. Bila waktu CPU thread tersibuk hampir sama dengan waktu frame, batasnya CPU; bila jauh lebih kecil, batasnya GPU.

### Rilis APK otomatis (GitHub Actions)

Workflow `.github/workflows/rilis-android.yml` mengekspor APK lalu menerbitkannya sebagai prerelease setiap ada tag `prototipe` atau `prototipe-<versi>`.

1. Isi tiga secret di **Settings > Secrets and variables > Actions**: `ANDROID_KEYSTORE_BASE64` (isi keystore dalam base64), `ANDROID_KEYSTORE_PASSWORD`, dan `ANDROID_KEY_ALIAS`.
2. Buat tag, misalnya dari **Releases > Draft a new release**, tulis tag baru `prototipe-0.4.18`, pilih branch, lalu **Publish**. Bisa juga dari terminal: `git tag prototipe-0.4.18 && git push origin prototipe-0.4.18`.
3. Workflow berjalan sekitar 5-10 menit, lalu APK muncul di release tersebut. `version/code` diisi nomor run, `version/name` diisi versi dari nama tag.

Workflow juga bisa dijalankan manual dari tab **Actions** (APK hanya diunggah sebagai artifact). Pakai keystore yang sama untuk setiap rilis supaya APK baru bisa dipasang menimpa yang lama.

Membuat APK di komputer sendiri: pasang template ekspor Godot 4.8, Android SDK (`build-tools/36.1.0`, `platforms/android-36`, `platform-tools`), dan JDK 17. Isi path SDK dan JDK di Editor Settings, lalu pakai preset **Android** di `export_presets.cfg`. Kunci rilis diberikan lewat variabel lingkungan `GODOT_ANDROID_KEYSTORE_RELEASE_PATH`, `..._USER`, dan `..._PASSWORD`.

```bash
godot --headless --export-release "Android" ../build/GangKotaKecil.apk
```

### Isi proyek `game/`

| Folder | Isi |
|---|---|
| `adegan/dunia.tscn` | Kota statis hasil impor: bidang (dari `bidang.scn`), 59 lampu, kabel, bayangan, warga beranimasi |
| `adegan/bidang_pantul.scn` | Bidang dunia untuk kamera pantulan (tanpa lantai, kisi lebih jarang), dipasang `kamera.gd` saat main |
| `adegan/bidang.scn` | 454 bidang dunia (dinding, lantai, papan) sebagai mesh gabungan yang memakai satu atlas tekstur. Dibuat `alat/impor.gd`, jangan disunting |
| `adegan/utama.tscn` | Adegan main: pemain, kamera, dua motor, ibu berpayung, hujan, percikan dan riak, uap bakso, suara, dialog, lingkungan, efek layar |
| `skrip/` | `kamera.gd` (kamera + pantulan), `pemain.gd`, `sprite_anim.gd`, `lampu.gd`, `pencahayaan.gd`, `kendaraan.gd`, `pejalan.gd`, `hujan.gd`, `percikan.gd`, `uap.gd`, `suara_latar.gd`, `dialog.gd`, `kontrol_sentuh.gd`, `panel_debug.gd`, `data_jalan.gd` |
| `shader/` | `dunia_depan.gdshader` (dinding satu sisi), `dunia.gdshader` (bidang dua sisi), `lantai.gdshader` (lantai + pantulan), `tokoh.gdshader` (sprite), `dunia_inti.gdshaderinc` (isi bersama), `cahaya.gdshaderinc` (rumus cahaya bersama), `langit`, `kabel`, `hujan`, `riak`, `percik`, `akhir` |
| `alat/` | `impor.gd` (buat atlas, mesh gabungan, dan adegan dari data), `ukur.gd` (waktu frame per susunan efek), `ukur_cpu.gd` (draw call, waktu CPU render, waktu skrip), `tangkap.gd` (tangkap layar), `demo.gd` (rekam demo), `uji_jalan.gd` (uji kontrol), `uji_sentuh.gd` (uji tombol sentuh), `uji_panel.gd` (uji panel debug), `uji_panggang.gd` (cahaya panggang sama dengan hitungan langsung) |
| `data/` | `adegan.json`, `tekstur/`, `langit.png`, `genangan.png` (semua dari Python), `atlas/` (gabungan `tekstur/`, dibuat `alat/impor.gd`; hanya atlas yang ikut ke APK) |
| `karakter/` | Sprite sheet karakter, motor, burung, dan `animasi.json` |
| `ui/` | Ikon bicara, kotak dialog, potret, tombol sentuh (dari Python) |
| `suara/` | Suara OGG. Sumber dan lisensi di `suara/KREDIT.md` |
| `font/` | Press Start 2P (OFL) |

Satuan dunia = 1 piksel sprite karakter (sekitar 2 cm). Sumbu x ke kanan, y ke atas, dan kamera menghadap -z.

### Menyunting

- **Lampu:** pilih node di `Dunia/Lampu` atau tambahkan node baru dengan skrip `lampu.gd`. Atur `warna`, `jangkauan`, `energi`, dan `kedip`. Hasilnya langsung terlihat di editor. Cahaya lampu diam dari `adegan.json` sudah dipanggang ke titik sudut bidang saat impor (`panggang` di node lampu); bila lampu seperti itu diubah, selisihnya dikoreksi otomatis, dan impor ulang memanggangnya lagi.
- **Warga:** node di `Dunia/Warga` memakai `SpriteAnim`. Ganti `animasi` dengan nama dari `karakter/animasi.json`.
- **Kamera:** atur `batas_kiri`, `batas_kanan`, dan `kehalusan` di node `Kamera`.
- **Glow dan suasana:** atur `Environment` di node `Lingkungan`.

### Setelah mengubah aset Python

```bash
python buat_v3.py --cepat          # tulis ulang game/data dan game/karakter
cd game
godot --headless --import
godot --headless --script res://alat/impor.gd            # buat ulang data/atlas/, bidang.scn, dunia.tscn
godot --headless --script res://alat/impor.gd -- --utama # juga utama.tscn (suntingan di sana hilang)
```

`impor.gd` menyatukan `data/tekstur/` menjadi atlas (`data/atlas/dunia_0.png` dan `emisi.png`), mengimpornya, lalu menggabungkan semua bidang menjadi mesh di `bidang.scn`. `bidang.scn` dan `dunia.tscn` selalu dibuat ulang. Jadi simpan suntingan Anda di `utama.tscn` atau di adegan lain.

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
