# Projek Game: Gang Kota Kecil

Prototipe side-scroller 2.5D pixel art berlatar jalan kecil di kota kecil Indonesia pada malam hujan. Ada dua lokasi: **Gang Melati** (gang, warung, persimpangan) dan **Jalan Pasar** (deretan toko, Gang Mawar, mushola). Semua aset dibuat dengan kode Python, lalu dimainkan di Godot 4.

Resolusi dasar 640×360, ditampilkan ×2 menjadi 1280×720.

## Susunan repo

| Folder | Isi |
|---|---|
| `game/` | Proyek Godot 4.8: adegan, skrip, shader, data, dan aset yang dipakai game |
| `aset/` | Pembuat aset (Python): tekstur, bangunan, karakter, motor, dan data adegan untuk `game/` |
| `dok/` | `ANALISA_KEDALAMAN.md` (analisa, catatan revisi, hasil ukur di HP) dan `pratinjau/` (gambar pratinjau dari Python) |
| `.github/workflows/` | `uji.yml` (uji otomatis setiap PR) dan `rilis-android.yml` (APK setiap tag `prototipe-*`) |
| `.kiro/steering/` | Aturan kerja untuk agen Kiro di repo ini |

## Main di Godot

1. Pasang [Godot 4.8](https://godotengine.org/download) (versi standar, bukan .NET).
2. Buka Godot, pilih **Import**, lalu pilih `game/project.godot`.
3. Tekan **F5**. Game dibuka dengan menu utama (Lanjutkan, Mulai baru, Pengaturan, Keluar). Kontrol: **A/D** atau **panah kiri/kanan** untuk berjalan, **E/Enter/Spasi** untuk bicara atau memeriksa saat ikon gelembung muncul, **W/S** atau **panah atas/bawah** untuk memilih jawaban, **Esc/P** untuk jeda, **F3** untuk panel performa.

### Isi permainan

- **Interaksi berbasis data.** Semua dialog, pilihan jawaban, benda yang bisa diperiksa, dan pintu ke lokasi lain ada di `game/cerita/cerita.json` (ditulis tangan). Bentuk datanya dijelaskan di `skrip/cerita.gd`. Pilihan bisa bersyarat (uang cukup, flag, jam) dan berefek (uang, flag, jam, cuaca, pindah lokasi). Warga dekorasi memakai kalimat acak dari entri jenisnya (`warga_ibu`, `warga_bapak`, ...). Hanya titik yang dekat di x dan di kedalaman (selisih z paling jauh 150) yang bisa diajak bicara, jadi NPC jauh di belakang tidak terjangkau. Bila beberapa dekat, yang di depan arah hadap pemain diutamakan, dan namanya tampil di atas ikon bicara. Pintu ke lokasi lain selalu punya penanda di layar (menempel di tepi bila pintunya di luar layar).
- **Keadaan game** (`skrip/status.gd`): jam malam, uang, flag cerita, lokasi, dan posisi. Disimpan ke `user://simpanan.json` lewat menu jeda dan otomatis setiap pindah lokasi.
- **Jam dan cuaca** (`skrip/waktu.gd`): malam dimulai 19:00 dan jam berjalan 0,5 menit per detik saat pemain bebas bergerak. Hujan deras di awal malam, lalu reda sampai berhenti menjelang subuh, dan langit serta cahaya sekitar berangsur terang sampai 05:30. Jadwalnya ada di `cerita.json` ("waktu"), dan cerita bisa memaksa cuaca dengan efek `"hujan"`.
- **Dua lokasi** (`skrip/lokasi.gd`): jalan ke ujung kanan Gang Melati (ikon "Jalan Pasar >") untuk pindah, dengan layar menggelap lalu terang lagi.
- **Menu dan pengaturan** (`skrip/menu.gd`, `skrip/pengaturan.gd`): menu utama di atas dunia yang tetap hidup, menu jeda, preset kualitas Rendah/Sedang/Tinggi (bawaan HP: Sedang), volume, dan tampil/sembunyi jam serta tombol FPS. Pengaturan disimpan di `user://pengaturan.cfg`.
- **Contoh alur:** Pak RT menitip pesan untuk Pak Darto, hansip di Jalan Pasar. Bu Sari, Mas Joko, Mbok Sum, pengamen, dan angkringan menjual sesuatu. Mbah Ijah minta diantar ke mushola.

Video pratinjau (render Python dan rekaman Godot versi 4.1) tidak lagi disimpan di repo. Tautannya ada di rilis [Video pratinjau](https://github.com/alwaysYSL/projekgame/releases/tag/media-pratinjau).

### Main di HP Android

APK ada di halaman [Releases](https://github.com/alwaysYSL/projekgame/releases) (prerelease "Prototipe ..."). Unduh di HP, izinkan "pasang dari sumber tak dikenal", lalu buka.

- Kontrol sentuh: panah kiri/kanan di kiri bawah, gelembung bicara di kanan bawah saat dekat titik interaksi, tombol jeda di kanan atas (tombol kembali Android juga membuka jeda). Ketuk layar untuk melanjutkan dialog. Pilihan jawaban tampil sebagai tombol besar di atas kotak dialog (rata kanan): sentuh menyalakan pilihan, jawaban baru dipilih saat jari diangkat di tombol yang sama.
- Layar penuh tanpa bingkai hitam: lebar dunia yang terlihat mengikuti layar (misalnya 800x360 di HP 20:9), skala tetap bilangan bulat jadi piksel tetap tajam.
- Panel performa: ketuk **FPS** di kiri atas (atau tekan **F3** di PC). Isinya FPS, waktu frame, waktu CPU/GPU, draw call, lampu aktif, memori, ukuran layar, GPU, grafik waktu frame, dan sakelar efek (pantulan, glow, hujan, percikan, uap, grid lampu, pantulan setengah resolusi, pantulan 30 Hz). Di HP, pantulan setengah resolusi menyala sejak awal, dan pantulan otomatis diperbarui 30 kali per detik selama frame sering terlambat (baris kedua panel menulis "pantulan 30 Hz"), lalu kembali ke 60. Tombol **Ukur** menjalankan 9 susunan diagnosa (5 detik per susunan, sekitar 45 detik) dan menampilkan ms per frame, waktu skrip, serta waktu CPU per frame dan nama thread yang paling sibuk. Susunannya: semua efek, semua efek mati, tanpa dunia, lalu lima susunan motor (diam di layar, motor jalan utama melintas, motor jalan samping berbelok, suara motor saja, dua motor dengan suara), dan ulangan susunan pertama untuk melihat apakah HP melambat karena panas. Di luar susunan motor, motor tidak lewat. Di Android batas 60 FPS tetap berlaku, jadi 16,7-17 ms berarti cukup. Bila waktu CPU thread tersibuk hampir sama dengan waktu frame, batasnya CPU; bila jauh lebih kecil, batasnya GPU.

### Rilis APK otomatis (GitHub Actions)

Workflow `.github/workflows/rilis-android.yml` mengekspor APK lalu menerbitkannya sebagai prerelease setiap ada tag `prototipe` atau `prototipe-<versi>`.

1. Isi tiga secret di **Settings > Secrets and variables > Actions**: `ANDROID_KEYSTORE_BASE64` (isi keystore dalam base64), `ANDROID_KEYSTORE_PASSWORD`, dan `ANDROID_KEY_ALIAS`.
2. Buat tag, misalnya dari **Releases > Draft a new release**, tulis tag baru `prototipe-0.5.4`, pilih branch, lalu **Publish**. Bisa juga dari terminal: `git tag prototipe-0.5.4 && git push origin prototipe-0.5.4`.
3. Workflow berjalan sekitar 5-10 menit, lalu APK muncul di release tersebut. `version/code` diisi nomor run, `version/name` diisi versi dari nama tag.

Workflow juga bisa dijalankan manual dari tab **Actions** (APK hanya diunggah sebagai artifact). Pakai keystore yang sama untuk setiap rilis supaya APK baru bisa dipasang menimpa yang lama.

Membuat APK di komputer sendiri: pasang template ekspor Godot 4.8, Android SDK (`build-tools/36.1.0`, `platforms/android-36`, `platform-tools`), dan JDK 17. Isi path SDK dan JDK di Editor Settings, lalu pakai preset **Android** di `export_presets.cfg`. Kunci rilis diberikan lewat variabel lingkungan `GODOT_ANDROID_KEYSTORE_RELEASE_PATH`, `..._USER`, dan `..._PASSWORD`.

```bash
godot --headless --export-release "Android" ../build/GangKotaKecil.apk
```

### Isi proyek `game/`

| Folder | Isi |
|---|---|
| `adegan/utama.tscn` | Cangkang permainan: pemain, kamera, hujan, suara hujan, dialog, pengatur lokasi, jam dan cuaca, kontrol sentuh, menu, panel debug, efek layar. Dibuat `alat/impor.gd -- --utama` |
| `adegan/lokasi_gang.tscn`, `adegan/lokasi_pasar.tscn` | Satu lokasi: dunia + pejalan, motor, suara setempat, pintu, dan titik interaksi. Dipasang `skrip/lokasi.gd` saat main. Dibuat ulang setiap impor |
| `adegan/dunia.tscn` | Kota statis Gang Melati hasil impor: bidang (dari `bidang.scn`), lampu, kabel, bayangan, warga beranimasi. Jalan Pasar: `adegan/pasar/` |
| `adegan/bidang_pantul.scn` | Bidang dunia untuk kamera pantulan (tanpa lantai, kisi lebih jarang), dipasang `kamera.gd` saat main |
| `adegan/bidang.scn` | 454 bidang dunia (dinding, lantai, papan) sebagai mesh gabungan yang memakai satu atlas tekstur. Dibuat `alat/impor.gd`, jangan disunting |
| `skrip/` | `kamera.gd` (kamera + pantulan), `pemain.gd`, `sprite_anim.gd`, `lampu.gd`, `pencahayaan.gd`, `kendaraan.gd`, `pejalan.gd`, `hujan.gd`, `percikan.gd`, `uap.gd`, `suara_latar.gd`, `dialog.gd` (interaksi berbasis data), `interaktif.gd` (titik interaksi), `cerita.gd` (baca `cerita.json`), `status.gd` (keadaan + simpan/muat), `waktu.gd` (jam + cuaca), `lokasi.gd` (pasang/pindah lokasi), `menu.gd`, `pengaturan.gd`, `kontrol_sentuh.gd`, `panel_debug.gd`, `data_jalan.gd` |
| `cerita/` | `cerita.json`: keadaan awal, jadwal jam dan cuaca, daftar lokasi, dan semua interaksi (ditulis tangan) |
| `shader/` | `dunia_depan.gdshader` (dinding satu sisi), `dunia.gdshader` (bidang dua sisi), `lantai.gdshader` (lantai + pantulan), `tokoh.gdshader` (sprite), `dunia_inti.gdshaderinc` (isi bersama), `cahaya.gdshaderinc` (rumus cahaya bersama), `langit`, `kabel`, `hujan`, `riak`, `percik`, `akhir` |
| `alat/` | `impor.gd` (buat atlas, mesh gabungan, dan adegan dari data), `ukur.gd` (waktu frame per susunan efek), `ukur_cpu.gd` (draw call, waktu CPU render, waktu skrip; `lokasi=pasar` untuk Jalan Pasar), `tangkap.gd` (tangkap layar), `demo.gd` (rekam demo), `uji_jalan.gd` (uji kontrol), `uji_sentuh.gd` (uji tombol sentuh), `uji_panel.gd` (uji panel debug), `uji_panggang.gd` (cahaya panggang sama dengan hitungan langsung), `uji_cerita.gd` (dialog dan pilihan, pindah lokasi, jam dan cuaca, simpan/muat, menu, preset kualitas) |
| `data/` | `adegan.json`, `langit.png`, `genangan.png` (dari Python) dan `atlas/` (gabungan tekstur bidang, dibuat `alat/impor.gd`). `tekstur/` (tekstur lepas dari Python, masukan untuk atlas) tidak ikut di repo dan dibuat ulang oleh `aset/buat_v3.py`. Jalan Pasar: `data/pasar/` dengan susunan yang sama |
| `karakter/` | Sprite sheet karakter, NPC Jalan Pasar (`hansip_*`, `ojol_*`, ...), warga dekorasi (`warga_*`), 10 motor (`motor_<model>_<warna>_<arah>`), burung, dan `animasi.json` |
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
python aset/buat_v3.py --cepat     # tulis ulang game/data (termasuk tekstur lepas), game/karakter, game/ui
cd game
godot --headless --import
godot --headless --script res://alat/impor.gd            # buat ulang data/atlas/, bidang.scn, dunia.tscn, lokasi_*.tscn
godot --headless --script res://alat/impor.gd -- --utama # juga utama.tscn (suntingan di sana hilang)
```

`impor.gd` menyatukan `data/tekstur/` menjadi atlas (`data/atlas/dunia_0.png` dan `emisi.png`), mengimpornya, lalu menggabungkan semua bidang menjadi mesh di `bidang.scn`. Tekstur lepas tidak ikut di repo, jadi di clone baru `buat_v3.py` harus dijalankan dulu; tanpa itu `impor.gd` berhenti dengan pesan galat dan tidak mengubah apa pun. Adegan hasil impor hanya ditulis bila isinya berubah (nomor acak yang diberikan Godot ke node diabaikan), jadi impor ulang tanpa perubahan tidak mengubah berkas. Isi `bidang.scn`, `dunia.tscn`, dan `lokasi_*.tscn` selalu berasal dari data, jadi simpan suntingan Anda di `utama.tscn` atau di adegan lain.

Kedua langkah ini bisa diulang persis: dengan sumber yang sama, hasilnya sama byte demi byte dengan yang ada di repo.

### Uji

```bash
cd game
godot --rendering-method mobile --fixed-fps 24 --script res://alat/uji_cerita.gd   # juga uji_jalan, uji_sentuh, uji_panel, uji_panggang
```

Setiap skrip mencetak `UJI ...: LULUS` dan keluar dengan kode 0 bila semua pemeriksaan benar. Kelimanya dijalankan otomatis di setiap PR oleh `.github/workflows/uji.yml` (Godot dengan perender perangkat lunak).

## Pembuat aset (Python, folder `aset/`)

| File | Isi |
|---|---|
| `mesin.py` | Perender quad 3D untuk pratinjau: kamera, rasterisasi, cahaya, langit, hujan, bloom, kabel, pantulan |
| `tekstur.py` | Pembuat tekstur (dinding, aspal, papan nama, dan lain-lain) |
| `kota.py` | Penyusun kota. Bangunan berupa volume (`Massa.blok`) |
| `kendaraan.py` | Motor lama, burung sangkar, jemuran, props |
| `motor.py` | Lima model motor matic (activa, scoopy, listrik, beat, maxi) × dua warna dengan pengendara: samping 8 frame (roda berputar, pengendara dan bodi bergetar), depan, 3/4 depan, 3/4 belakang, belakang, parkir |
| `karakter.py` | Rig karakter 48×92 piksel, pemeran, dan MC. Pakaian: kaos, kemeja, jaket, batik, daster, ponco, kebaya, koko, rompi; sarung, rok, jarik; penutup kepala termasuk tudung, kupluk, pet |
| `animasi_npc.py` | Animasi kegiatan NPC (termasuk hansip, tukang parkir, pengamen, mbok jamu, anak melompat, nenek bertongkat, menelepon) |
| `npc_kota.py` | 24 warga dekorasi acak-tetap (jalan + diam) dan 8 NPC utama Jalan Pasar |
| `properti.py` | Props baru (gerobak nasi goreng, angkringan, etalase rokok, rak galon, payung tenda, sepeda onthel, ...) |
| `bangunan_pasar.py` | Fasad Jalan Pasar (ruko konter, laundry, rumah makan, pangkas rambut, rumah berteras, fotokopi, mushola, kelontong) |
| `jalan_pasar.py` | Penyusun Jalan Pasar (bangunan maju-mundur dengan dinding samping, balkon, kanopi, Gang Mawar, lorong, halaman) dan data Godot-nya. Di akhir penyusunan, `Massa.periksa_tumpang` (kota.py) menghentikan build bila ada blok bangunan yang saling menimpa, atau fasad/papan nama yang tertutup blok lain atau bertumpuk dengan papan bangunan lain. Gang Melati (`kota.build`) diperiksa dengan aturan blok yang sama |
| `buat_v3.py` | Skrip utama: membuat karakter, pratinjau, dan mengekspor ke `game/` |

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python aset/buat_v3.py           # render lengkap, termasuk dok/pratinjau/pratinjau_jalan.mp4 (tidak dilacak git)
python aset/buat_v3.py --cepat   # hanya gambar diam (dok/pratinjau/) dan ekspor ke game/
```

## Kekurangan yang diketahui

- Rumah baris belakang masih sederhana, dan atap pelana belum punya talang atau genteng rusak.
- Saat jam mencapai 05:30 hanya ada narasi penutup; belum ada akhir cerita yang bergantung pada pilihan pemain.
- Angkringan dan gerobak nasi goreng punya dialog di `cerita.json`, tetapi titik interaksinya belum dipasang di Jalan Pasar.
- Gerakan belok motor hanya memakai satu sudut 3/4 di antara depan dan samping.
- Performa di HP baru diukur sampai versi 0.4.18 (Gang Melati, Mali-G52). Jalan Pasar dan versi 0.5 belum diukur.
