# Analisis kedalaman frame acuan dan penerapannya

## Temuan utama

Frame acuan bukan tumpukan layer 2D datar. Buktinya terlihat saat kamera bergeser (detik 16 sampai 20):

- Sisi samping tiang, teras, dan bangunan ikut berubah lebar. Pada layer 2D biasa, sisi itu tidak akan berubah.
- Jalan samping di detik 4 mengerucut ke satu titik hilang, dan sudut kerucutnya berubah mengikuti posisi kamera.
- Pantulan di jalan basah memantulkan bagian yang benar, termasuk sisi bangunan, sehingga pantulannya juga dihitung dari ruang 3D.

Kesimpulannya, game itu kemungkinan memakai **adegan 3D sederhana dengan tekstur pixel art**: dinding dan lantai adalah bidang datar bertekstur, dilihat kamera perspektif yang hanya bergeser ke samping, lalu dirender di resolusi rendah. Teknik ini sering disebut 2.5D.

## Layer di frame acuan (dari terdekat ke terjauh)

| No | Lapisan | Detik 4 (minimarket) | Detik 20 (warung kopi) |
|---|---|---|---|
| 1 | Jalan basah | Memantulkan papan nama dan lampu | Memantulkan lampion dan etalase |
| 2 | Kanstin | Tepi trotoar berbelok di sudut jalan | Lurus |
| 3 | Trotoar | Ubin perspektif, makin besar ke depan | Sama, ada tong sampah dan pot |
| 4 | Karakter dan properti depan | Pejalan kaki, tiang lampu | Anak, anjing, pot pohon |
| 5 | Fasad bangunan | Etalase, ATM, papan nama | Toko kelontong dengan rak menjorok ke dalam |
| 6 | Interior | Rak minimarket berlapis | Rak bertingkat, kasir, lampu neon |
| 7 | Bangunan mundur | Tidak ada | Kafe di atas teras bertangga, tiang dan sisi teras terlihat |
| 8 | Jalan samping | Ruko di kedua sisi, motor dan orang mengecil | Gang di balik pohon dengan motor parkir |
| 9 | Latar jauh | Gedung dan pohon dalam kabut | Kabel dan bendera menyeberangi jalan |

## Penerapan di versi 3

| Prinsip | Cara di versi 3 |
|---|---|
| Kamera perspektif | Fokus D = 360, tinggi mata 95 unit, horizon di y = 167 px. Kamera hanya bergeser di sumbu x. |
| Bidang bertekstur | 409 quad: fasad, dinding samping, lantai, plafon, kanopi miring, papan nama tegak lurus jalan |
| Interior menjorok | Warung, bengkel, apotek, dan kios punya ruang dalam: dinding belakang, dua dinding samping, plafon, lantai, rak |
| Bangunan mundur | Warkop berdiri di atas teras tiga anak tangga, dengan tiang 3D dan plafon teras |
| Persimpangan | Jalan Kenanga sepanjang 1.500 unit: deretan ruko di kedua sisi, zebra cross, kanstin berbelok, tiang dan motor |
| Gang | Gang Melati dengan portal, got terbuka, polisi tidur, jemuran melintang, lampu dinding, dan rumah di kedua sisi |
| Kabel | Kabel adalah kurva 3D yang terhubung antar-tiang, ke fasad rumah, dan menyeberangi gang |
| Cahaya | 49 lampu titik di ruang 3D. Sisi dinding yang menghadap lampu lebih terang, ada kilap di lantai basah. |
| Pantulan | Adegan dirender ulang dengan cermin terhadap bidang lantai, lalu dicampur sesuai genangan yang menempel di lantai |
| Kabut | Makin jauh, makin biru dan pudar |

## Pemetaan ke Godot 4

| Versi 3 | Godot 4 |
|---|---|
| Quad bertekstur | `MeshInstance3D` + `QuadMesh`, material `StandardMaterial3D` dengan filter *Nearest* |
| Karakter | `Sprite3D` atau `AnimatedSprite3D`, *billboard* mati, *pixel size* sesuai skala |
| Kamera | `Camera3D` perspektif, FOV horizontal sekitar 83 derajat, dirender ke `SubViewport` 640x360 |
| Lampu | `OmniLight3D` |
| Lantai basah | *Screen-space reflection* di `WorldEnvironment`, roughness diatur tekstur genangan |
| Hujan | `GPUParticles3D` |
| Kabut | *Volumetric fog* atau *depth fog* di `WorldEnvironment` |

File `game/data/adegan.json` berisi posisi semua quad, lampu, dan kabel. Tekstur ada di `game/data/tekstur/`. Skrip `game/alat/impor.gd` membangun adegan Godot dari data ini (lihat bagian Port Godot 4 di bawah).

## Revisi v3.1

- **Skala sprite.** Karakter, kendaraan, dan properti kini berukuran dunia tetap (1 piksel karakter = 1 unit, properti = 1,3 unit). Sebelumnya ukurannya tetap di layar, sehingga orang di ujung jalan samping tampak raksasa. Di Godot: `Sprite3D.pixel_size` sama untuk semua karakter, jangan diskalakan menurut jarak.
- **Interior tertutup.** Setiap ruang menjorok (`recess`) punya dinding penutup di belakang tekstur interior. Warkop punya dinding belakang setinggi plafon dan dinding dalam kiri/kanan, jadi jalan samping tidak lagi terlihat tembus.
- **Jalan Kenanga tanpa trotoar.** Aspal langsung ke kaki bangunan (y = -10). Sudut trotoar utama dan profil tangga warkop ditutup dengan muka samping.
- **Aspal depan.** Ada marka tepi, kisi saluran air, tutup gorong-gorong, jejak ban, dan sampah kecil. Pantulan lampu dioles memanjang ke arah kamera, seperti di aspal basah sungguhan. Di Godot efek ini dibuat dengan shader lantai: SSR atau pantulan cermin, lalu blur vertikal pada bagian terang.
- **Animasi NPC.** Lihat `game/karakter/animasi.json` (nama, jumlah frame, ukuran frame, fps). Di Godot setiap lembar dipakai oleh node `SpriteAnim` (lihat Port Godot 4). Piksel layar HP berwarna (196, 232, 255) adalah area emisi.

## Revisi v3.2: bangunan sebagai volume

- **Sistem `Massa`.** Bangunan tidak lagi dibuat dari fasad lepas. Setiap bangunan adalah satu blok (`Massa.blok`) dengan muka depan, dua dinding samping, pelat belakang, dan atap: dak datar, pelana menghadap jalan (`pelana_x`), atau pelana menyamping (`pelana_z`). Di atasnya bisa ada toren air atau antena. Karena tiap blok tertutup, tidak ada celah ke langit dari sudut kamera mana pun.
- **Gang.** Deretan gang kini berupa rumah berkedalaman dengan atap pelana, dan ujung gang ditutup sebuah rumah, jadi gang tidak lagi tembus ke latar belakang.
- **Jalan samping.** Semua ruko di jalan samping menjadi blok. Lantai atas warkop juga menjadi blok.
- **Baris rumah belakang.** Satu baris rumah acak (z sekitar 330 sampai 390, tinggi 330 sampai 450) mengisi celah langit di antara bangunan depan. Baris ini dilewati di bukaan gang dan persimpangan.
- **Pemeriksaan lubang.** Langit diganti magenta lalu dirender ulang. Piksel magenta yang tersisa berarti ada lubang.
- **Jumlah elemen.** 409 quad, 47 lampu, 52 kabel (`game/data/adegan.json`). Di Godot, satu blok sebaiknya dijadikan satu `MeshInstance3D` (atau `CSGBox3D` saat prototipe) supaya mudah dipindah.

## Port Godot 4 (v4.0)

Proyek ada di `game/` (Godot 4.8, renderer Forward+). Hasilnya dibandingkan langsung dengan pratinjau Python pada posisi kamera yang sama, dan tampilannya hampir identik.

- **Kamera.** `Camera3D` dengan proyeksi *frustum*: tinggi frustum = jarak dekat × 360/360, digeser ke bawah 13/360 supaya horizon jatuh di y = 167 piksel. Kamera hanya bergeser di x dan menyusul pemain (`skrip/kamera.gd`). Viewport 640×360, diperbesar ×2 tanpa filter.
- **Bangunan.** Setiap quad menjadi satu `MeshInstance3D` di `adegan/dunia.tscn`. Sumbu z dibalik (Godot menghadap -z). Semua bidang memakai satu shader, `shader/dunia.gdshader`, yang meniru rumus `mesin.py`: ambien, lampu, bayangan kontak, kabut, emisi, dan lantai basah.
- **Lampu.** Node `Lampu` (bukan `OmniLight3D`). `Pencahayaan` mengumpulkan semua lampu dan bayangan ke tekstur data global setiap frame, lalu shader membacanya. Cara ini tidak dibatasi jumlah lampu per objek dan hasilnya sama di semua renderer.
- **Pantulan aspal.** Kamera kedua di y = -95 merender ke `SubViewport` tanpa lantai, lalu shader lantai membacanya terbalik secara vertikal, digeser riak air, dan diberi garis cahaya memanjang.
- **Hujan dan riak.** `MultiMesh` yang digerakkan sepenuhnya oleh shader. Hujan berupa 900 garis setebal 1 piksel, riak berupa 160 lingkaran di lantai.
- **Glow.** Glow bawaan `Environment` dengan ambang 0,35 dan level 2 sampai 6, disetel supaya mendekati blur 2, 7, dan 20 piksel di Python. Vinyet dan kontras dibuat lewat shader layar (`shader/akhir.gdshader`).
- **Karakter.** `SpriteAnim` adalah quad dunia dengan shader yang sama, jadi karakter ikut terkena lampu, kabut, dan pantulan. Piksel layar HP menyala.

## Revisi v4.1: perbaikan dan suasana hidup

- **Motor gang.** Sprite baru di `kendaraan.py`: tampak samping, depan, dan 3/4, roda berjeruji, spion bertangkai, pengendara berjas hujan. Motor keluar dari jalan samping menuju kamera, berbelok (jari-jari 70) ke lajur jalan utama, lalu terus ke kanan. Sprite berganti menurut arah hadap: depan di bawah 22,5°, 3/4 di bawah 67,5°, sisanya samping. Lampu depan diturunkan (jangkauan 260 menjadi 170, energi 1,8 menjadi 1,0).
- **Roda berputar.** Frame roda dihitung dari jarak tempuh (`frame_paksa`), jadi putarannya sesuai kecepatan.
- **Persimpangan.** Trotoar di mulut persimpangan dihapus dan jalan disambung. Penyebab sisa trotoar: tekstur kerb ikut diskalakan `TX=1,3`. Marka tengah putus-putus ditambahkan.
- **Aspal.** Tekstur baru: butiran agregat, tambalan baru dan lama, retak bercabang, noda oli. Lampu jalan di sisi kamera menerangi aspal depan.
- **Fokus MC.** Shader `dunia` punya cahaya tepi (`sorot`), ditambah lampu pengisi kecil yang mengikuti MC.
- **Latar depan.** Pot, tong, sampah, kursi bertumpuk, motor parkir, ember dan sapu, galon (z < 0, di depan pemain).
- **Gerak kecil.** Ayunan lengan lebih lebar dan siku menekuk saat berjalan. Jemuran bergoyang lewat shader (tag `goyang`). Burung di sangkar beranimasi 8 frame. Uap naik dari gerobak bakso (`uap.gd`).
- **Hujan.** `percikan.gd` memunculkan percikan di trotoar dan riak di genangan (hanya di nilai genangan ≥ 0,45), memakai `MultiMesh`.
- **Suara.** Hujan (2D), motor (3D, puncak suara disetel saat motor di tikungan atau di depan kamera), radio dangdut warung dan ketukan bakso (3D, makin keras saat didekati), langkah kaki di frame 0 dan 4. Sumber di `game/suara/KREDIT.md`.
- **Interaksi.** Dekat Bu Sari muncul ikon bicara. Tekan E, Enter, atau Spasi untuk membuka kotak dialog dengan potret dan teks mengetik. Pemain berhenti selama dialog.

## Revisi v4.2: kamera, trotoar jalan samping, HP

- **Kamera.** Disesuaikan dengan frame acuan (detik 4 dan 5): kamera dinaikkan dari 95 ke 108 unit dan garis horizon dari y 167 ke y 120. Kaki bangunan tetap di sekitar y 228, tetapi trotoar dan aspal basah tampil lebih lebar dan jalan samping tampak menjauh ke arah horizon. Nilainya ada di `mesin.CAM_TINGGI` dan `mesin.CAM_HORIZON`, diekspor ke `adegan.json` lalu dipakai `impor.gd`.
- **Trotoar jalan samping.** Jalan Kenanga (lebar 240) sekarang terdiri dari trotoar 40, aspal 160, dan trotoar 40 (`SW_SIMPANG`), dengan kanstin menghadap aspal, menyambung dari trotoar utama seperti di frame acuan. Zebra cross tetap di mulut persimpangan.
- **Skala motor.** Motor dan pengendara digambar 0,92 unit per texel (dulu 1,3), jadi tingginya sedikit di bawah orang berdiri. Motor parkir juga 1,0. Lajur mengikuti lalu lintas kiri: motor dari kanan ke kiri lewat di lajur dekat trotoar (z -78), motor dari jalan samping keluar di lajur kiri lalu belok kanan ke lajur sisi kamera (z -112). Motor di lajur sisi kamera tetap tampak sedikit lebih besar dari MC karena lebih dekat ke kamera.
- **Cahaya tepi MC.** Outline di semua sisi diganti cahaya tepi lembut: hanya tepi atas dan samping, memudar 2 texel ke dalam, warnanya mengikuti cahaya di sekitar, kekuatan 0,6.
- **HP Android.** Renderer Mobile, layar mendatar, mode imersif, dan tombol sentuh (`kontrol_sentuh.gd`). Di renderer Mobile, tekstur pantulan tidak boleh dibaca oleh bahan yang sedang digambar ke tekstur itu sendiri, jadi shader lantai (`lantai.gdshader`) dipisah dari shader bidang lain.

## Revisi v4.3: layar penuh, panel performa, rilis otomatis

- **Layar penuh.** Stretch aspect diganti dari `keep` ke `expand` dengan skala tetap bilangan bulat. Di HP 2400x1080 viewport menjadi 800x360 (skala 3), jadi tidak ada bingkai hitam dan piksel tetap tajam. Kamera membaca ukuran viewport sebenarnya: frustum, viewport pantulan, dan bidang langit menyesuaikan, 1 texel di z = 0 tetap 1 piksel. Batas kamera dipersempit sebesar tambahan lebar layar supaya ujung level tidak terlihat. Kotak dialog dan tombol sentuh ditata ulang mengikuti tepi layar.
- **Pilah lampu.** `pencahayaan.gd` hanya mengirim lampu dan bayangan yang jangkauannya bisa menyentuh area terlihat kamera, jadi shader tidak menghitung lampu di luar layar.
- **Panel performa.** `panel_debug.gd`: FPS, waktu frame rata-rata dan terburuk, waktu CPU skrip dan render, waktu GPU (layar + pantulan, dari `viewport_get_measured_render_time_gpu`), draw call, lampu aktif, memori, ukuran layar, renderer, GPU, grafik 120 frame, dan sakelar efek untuk mencari bagian yang paling berat.
- **Pantulan setengah resolusi.** Opsi `pantulan_setengah` di kamera (sakelar "Pantulan 1/2" di panel) merender kamera cermin pada setengah resolusi.
- **Rilis.** Workflow GitHub Actions mengekspor APK bertanda tangan dan menerbitkan prerelease untuk tag `prototipe` atau `prototipe-<versi>`.

## Revisi v4.4: optimasi lampu untuk HP

Dari panel debug di HP (Realme RMX2193, Mali-G52 MC2): 12 FPS, frame 88 ms, CPU render hanya 12 ms. Angka "CPU skrip 94.8 ms" di v4.3 ternyata salah label: `Performance.TIME_PROCESS` di Godot 4 mengukur seluruh langkah frame termasuk menunggu GPU (lihat `main/main.cpp`, `process_ticks` dihitung setelah `RenderingServer::draw`). Jadi yang lambat adalah GPU.

Penyebab utama: setiap piksel dari setiap lapisan (fasad, sprite, lantai, hujan) mengulang semua lampu yang terlihat (47) dan, di lantai, semua bayangan (35), dua kali (layar + pantulan).

- **Grid lampu.** `pencahayaan.gd` membagi bidang x-z menjadi sel 48x48 dan mencatat lampu serta bayangan diam yang menyentuh tiap sel (`lampu_grid`, `lampu_indeks`). Shader hanya menghitung lampu di sel piksel itu (rata-rata 3-7) ditambah lampu bergerak (`bergerak = true` pada lampu tokoh, lampu motor, dan bayangan yang ikut bergerak; lampu "diam" yang ternyata berpindah otomatis dipindah ke daftar bergerak). Hasilnya sama karena lampu di luar sel tidak menjangkau piksel itu.
- **Kedip di CPU.** Energi lampu berkedip dihitung sekali per lampu per frame, bukan per piksel.
- **Pantulan.** Di HP pantulan setengah resolusi menyala sejak awal; garis cahaya memanjang memakai 12 sampel (bukan 24) pada setengah resolusi dengan bobot setara. Sakelar baru "Pantulan 30Hz" memperbarui pantulan tiap 2 frame.
- **Panel.** Label diperbaiki ("Frame" bukan "CPU skrip"), GPU menulis "tidak tersedia" bila HP tidak memberi waktu GPU, RAM dihapus (selalu 0 di build rilis), lampu ditampilkan per piksel.

Ukuran di sandbox (lavapipe, 800x360 x2, persimpangan, `alat/ukur.gd`), hanya untuk membandingkan:

| Susunan | v4.3 | v4.4 |
|---|---|---|
| Semua efek | 132,6 ms | 66,1 ms |
| Tanpa pantulan | 94,2 ms | 46,3 ms |
| Pantulan 1/2 | 106,4 ms | 57,0 ms |
| Pantulan 1/2 + 30 Hz | - | 52,7 ms |
| Grid lampu mati (cara lama) | 155,6 ms | 141,4 ms |

Tangkapan layar sebelum dan sesudah hampir identik (sekitar 3% piksel berbeda, dari hujan dan NPC yang bergerak). Sisa biaya terbesar tanpa lampu (sekitar 34 ms di sandbox) adalah tumpukan bidang bertekstur dengan `discard`, yang di GPU Mali mematikan penolakan piksel tersembunyi lebih awal.

Hasil di HP setelah v4.4 (RMX2193): 29 FPS (32,5 ms) dengan pantulan penuh, 24 FPS (38,6 ms) dengan pantulan 1/2 + 30 Hz. Karena hasil kedua tidak masuk akal (seharusnya lebih cepat), v4.4 juga menambah tombol **Ukur** di panel: 8 susunan efek diukur otomatis di tempat yang sama, dan susunan pertama diulang di akhir untuk mendeteksi penurunan kecepatan karena panas.


Hasil tombol Ukur di HP: semua susunan 30-36 ms, termasuk "semua efek mati" (33,6 ms). Angka yang menempel di 33,3 ms (30 FPS) adalah tanda Swappy (pengatur ritme frame Android di Godot): mode bawaan `auto_fps_auto_pipeline` menurunkan batas FPS ke 30 bila game tidak stabil di 60, jadi waktu GPU sebenarnya tersembunyi. v4.4 memakai `display/window/frame_pacing/android/swappy_mode=0` (`pipeline_forced_on`, batas = refresh layar) supaya ms per frame menunjukkan biaya sebenarnya, dan menambah susunan "tanpa lampu" di tombol Ukur.

Hasil Ukur 0.4.6 di HP (tanpa kunci 30 FPS): semua efek 32 ms, semua efek mati 40 ms, tanpa lampu 25,5 ms. Mematikan efek hampir tidak berpengaruh dan angkanya naik-turun, tapi tanpa lampu jelas lebih cepat. Waktu skrip di sandbox hanya 0,9 ms per frame (pencahayaan.gd 0,4 ms), jadi CPU bukan penyebabnya. Beban dasar ada di penggambaran dunia.

- **Urutan gambar depan ke belakang** (`skrip/urut_gambar.gd`, dipasang oleh `utama.gd`). Renderer Mobile mengurutkan objek tak tembus pandang menurut nomor shader lalu nomor material, bukan menurut jarak (`render_forward_mobile.h`: `sort_key2 = material_id | shader_id`). Nomor material = urutan pembuatan, jadi bangunan belakang bisa digambar dulu lalu ditimpa. Rata-rata 4 lapisan per piksel dan di area bangunan lebih dari 10 (`DEBUG_DRAW_OVERDRAW`). Skrip membuat ulang 423 material bidang dunia sehingga nomor terkecil jatuh ke bidang terdekat kamera; piksel di belakang lalu ditolak uji kedalaman sebelum shader berjalan.
- **Lantai: cahaya dan kilau dalam satu putaran** (`cahaya_lantai`), data tiap lampu dibaca sekali.

| Susunan (sandbox) | 0.4.4 | 0.4.7 |
|---|---|---|
| Semua efek | 66,1 ms | 51,9 ms |
| Tanpa pantulan | 46,3 ms | 39,7 ms |
| Pantulan 1/2 | 57,0 ms | 44,7 ms |

Tampilan sama (1,7-3,9% piksel berbeda dari hujan dan NPC). Di GPU Mali, penolakan piksel tersembunyi lebih awal biasanya memberi hasil lebih besar daripada di lavapipe.

Hasil 0.4.7 di HP sama dengan 0.4.6: urutan gambar tidak berpengaruh, dan angka tetap menempel di kelipatan vsync (33,3 / 41,7 / 50 ms). Tanpa lampu tetap paling jelas (40 → 25,5 ms) walau hanya sekitar 6 lampu per piksel. Dugaan: data lampu disimpan sebagai float 32 bit (RGBAF, 16 byte per texel) dan GPU Mali membaca format 128 bit dengan seperempat kecepatan; setiap lampu butuh 3 bacaan.

- **Format data lampu:** `lampu_data` RGBA float 16 bit (setengah ukuran), `lampu_grid` RGBA8 (awal 16 bit di dua kanal, bayangan menyusul daftar lampu), `lampu_indeks` R8. Tampilan sama (1,6-2,4% piksel beda dari hujan/NPC).
- **Ukur sebagai diagnosa:** vsync dimatikan selama pengukuran, kolom waktu skrip (penanda `_process` prioritas paling awal sampai panel), dan susunan: tanpa lampu, shader hanya tekstur (`mode_uji = 1`), resolusi 3D 50% (`scaling_3d_scale`), tanpa dunia. Cara membaca: bila resolusi 50% hampir tidak lebih cepat, batasnya bukan jumlah piksel; bila "tanpa dunia" masih lambat, biayanya tetap (UI, layar akhir, sistem); bila skrip besar, CPU.

Hasil 0.4.8 di HP (persimpangan / titik awal): tanpa dunia 17,1 ms dan shader tekstur saja 17,1-17,9 ms, yaitu batas 60 Hz layar (vsync Android tetap aktif). Tanpa lampu 23,6-25,6 ms, dengan lampu 29,6-33,4 ms, resolusi 50% jelas lebih cepat, skrip 1,2-3,6 ms. Kesimpulan: geometri, jumlah objek, efek, dan CPU bukan masalahnya; batasnya hitungan per piksel di shader dunia (sekitar 6-8 ms untuk konversi warna, kabut, lantai basah, dan 6-8 ms untuk lampu).

Perbaikan v4.4 (0.4.9), semua setara secara hitungan dengan versi sebelumnya:
- `ke_linear`: polinomial derajat 4 (dicocokkan, selisih paling besar 1,6/255 di sRGB) menggantikan 3 `pow` per piksel. `pow`, `exp`, `log`, pembagian, dan `length` di GPU Mali dijalankan unit fungsi khusus yang jauh lebih lambat dari perkalian.
- Lampu: jarak dari `inversesqrt`, jangkauan dikirim sebagai 1/r (perkalian, bukan bagi), kuadrat sebagai perkalian, kilau `x^70` dengan pengkuadratan berulang.
- Bayangan: 1/rx, 1/rz dikirim dari CPU, `pow(w, 1.5)` = `w * sqrt(w)`.
- Peta genangan: modulo bilangan bulat diganti pengulangan sampler.
- Fresnel: kuadrat sebagai perkalian, `inversesqrt`.
- Ukur: susunan "tanpa lantai basah" (`mode_uji = 2`) untuk memisahkan biaya lantai dari bangunan.

Tampilan sama (kecerahan rata-rata 40,5 → 40,7 dari 255, selisih per piksel dari hujan/NPC).

Hasil 0.4.9 di HP hampir sama dengan 0.4.8. 0.4.10 mencoba shader tanpa `discard` untuk bidang opak; di HP tidak berpengaruh (susunan "tanpa shader opak" sama cepatnya), jadi perubahan itu dibatalkan.

Hasil 0.4.10 di dua tempat (warung bakso / persimpangan): tanpa lampu 18,6 ms, tanpa lantai basah 18,1 / 26,5 ms, dengan semua lampu 32-35 ms, tekstur saja 17-18 ms. Pemeriksaan dengan **Arm Mali Offline Compiler** (`malioc -c Mali-G52`) pada salinan GLSL shader dunia menunjukkan penyebab yang cocok:

- Shader lantai memakai 62 register dan shader dinding 52. Mali-G52 hanya berjalan dengan okupansi penuh bila shader memakai paling banyak 32 register; di atas itu, jumlah piksel yang dikerjakan bersamaan turun separuh dan waktu tunggu baca tekstur tidak tertutup. Register dihitung untuk jalur terberat, jadi semua piksel menanggungnya walau cabang berat (cahaya tepi tokoh, pantulan) tidak dijalankan.
- Per lampu: ~1 siklus aritmetika untuk dinding dan ~2,5 untuk lantai (dengan kilau), dikalikan ~6 lampu dan ~4 lapisan per piksel.

Perbaikan (0.4.11):
- **Shader dipecah tiga:** `dunia` (dinding), `lantai` (`#define LANTAI`), `tokoh` (`#define TOKOH`, sprite beranimasi dengan cahaya tepi). Masing-masing hanya membawa kode yang dipakai.
- **Cahaya lampu per titik sudut** untuk dinding dan lantai. `urut_gambar.gd` memecah setiap bidang menjadi kisi titik sudut berjarak 12 unit dunia (sampai 48 untuk bidang jauh), dipotong paling panjang 640 unit supaya potongan di luar layar tidak dihitung; 423 bidang menjadi sekitar 49 ribu titik sudut (dibuat 80 ms saat mulai di sandbox). Cahaya lampu meredup sepanjang 60-330 unit, jadi hasil rata-rata titik sudut hampir sama dengan per piksel. Kilau lantai basah (pangkat 70) dan bayangan kontak tetap per piksel. Tokoh tetap per piksel.
- **Garis cahaya memanjang di genangan** (24 sampel per piksel lantai) dihitung sekali per texel pantulan di viewport terpisah (`shader/coret.gdshader`, `PantulanCoret` di kamera), lalu lantai cukup membaca satu texel.
- **Fase riak** dihitung di CPU (`riak`), lantai memakai normal tetap (0, 1, 0) karena semua lantai datar.
- Hasil `malioc`: shader dinding 26 register (okupansi penuh, siklus aritmetika jalur terpanjang 1,9 dari 19,8), lantai 56 (masih 50%, tapi tanpa putaran cahaya lampu), tokoh 43.
- `mediump` dicoba lalu tidak dipakai: pemroses SPIR-V Godot 4.8 mencetak "SPIR-V Parsing error" untuk shader dengan mediump.

Tampilan hampir sama (2-4% piksel beda dari hujan, NPC, dan motor yang lewat; kecerahan rata-rata 40,7 → 40,8). Draw call 657 (sebelumnya 607). Di sandbox frame lebih lambat (lavapipe menjalankan vertex shader di CPU), jadi hasilnya hanya bisa dinilai di HP.

Hasil 0.4.11 di HP (RMX2193, Mali-G52 MC2, 1600x720): semua efek 27-48 ms, semua efek mati 26-34 ms, tanpa lampu 25-27 ms, shader tekstur saja 21-25 ms, resolusi 3D 50% 23-26 ms. Shader paling murah dan setengah jumlah piksel tetap di atas 21 ms, jadi batas bawahnya bukan hitungan per piksel. Panel menunjukkan penyebabnya: **CPU render 10,4 ms** untuk 669 draw call dan 1106 objek, ditambah skrip 2-3,5 ms. CPU render hanya waktu Godot menyusun perintah gambar; pengiriman ke driver Vulkan belum terhitung. Kesimpulan 0.4.6 ("CPU bukan penyebabnya") berasal dari waktu skrip di sandbox, bukan dari waktu render di HP. Setiap bidang punya material sendiri (teksturnya berbeda), jadi tidak ada yang bisa digabung oleh mesin.

Perbaikan v4.5 (0.4.12):
- **Atlas tekstur + mesh gabungan.** `alat/impor.gd` menyatukan 307 tekstur bidang ke satu atlas 4096x2000 (`data/atlas/dunia_0.png`; tepi tiap tekstur diulang 1 piksel supaya bacaan di pinggir sama dengan tekstur terpisah) dan 101 tekstur emisi ke `data/atlas/emisi.png` (4096x864, susunan sendiri lewat UV2). 423 bidang lalu digabung menjadi 61 mesh di `adegan/bidang.scn`, dikelompokkan menurut shader (dinding satu sisi, dua sisi, lantai) dan kolom x. Kolom selebar 160 unit untuk bidang dekat sampai satu kelompok untuk latar jauh, karena bidang dekat hanya terlihat di rentang x yang sempit. Nilai yang dulu uniform per material (kebasahan, goyangan jemuran, papan menghadap kamera) pindah ke titik sudut (`CUSTOM0`).
- **Segitiga diurutkan depan ke belakang di dalam mesh**, menggantikan `urut_gambar.gd` (dihapus). Kisi titik sudut untuk cahaya per titik sudut sekarang dibuat saat impor, bukan saat game mulai.
- **Sisi belakang dibuang GPU** (`cull_back` di `dunia_depan` dan `lantai`), bukan dengan `discard` per piksel. Cahaya sekitar ikut dihitung per titik sudut (nilainya tetap per bidang, jadi hasilnya sama).
- **Skrip:** `pencahayaan.gd` hanya menulis ulang lampu/bayangan yang berubah (tanda `kotor` di `lampu.gd` dan `bayangan.gd`, dinyalakan oleh perubahan posisi, tampil/sembunyi, atau nilai) dan lampu yang berkedip. `percikan.gd` mengirim satu angka fase per frame; umur butir dihitung shader, dan hanya butir yang baru dipindah (sekitar 10 per frame) yang dikirim, bukan 260 butir setiap frame. `sprite_anim.gd` mengirim nomor frame hanya saat berganti.
- **Riak dan cipratan:** piksel kosong dibuang sebelum hitungan lampu (hasil sama, karena piksel itu memang tidak menambah apa pun).
- Kedip lampu dan fase riak memakai jumlah delta, bukan jam dinding, supaya sejalan dengan `TIME` di shader (juga saat merekam dengan Movie Maker).
- `data/tekstur/*` tidak lagi ikut ke APK (hanya atlas).

| Per frame, sandbox (4 posisi) | 0.4.11 | 0.4.12 |
|---|---|---|
| Draw call | 545-631 | 75-89 |
| Objek | 550-636 | 80-95 |
| CPU render | 0,71-0,78 ms | 0,34 ms |
| Segitiga | 79-87 ribu | 99-106 ribu |
| Memori tekstur | 51,5 MB | 54,5 MB |

Diukur dengan `alat/ukur_cpu.gd` (angka sisi CPU tidak bergantung pada kecepatan GPU). Segitiga naik karena kelompok lebih kasar daripada potongan per bidang. Memori video total yang dilaporkan di sandbox naik dari 77 ke 109 MB walau tekstur hanya naik 3 MB; selisihnya bukan tekstur maupun buffer dan belum diketahui asalnya (kemungkinan cara pengalokasi memori membagi blok untuk satu tekstur besar), jadi baris VRAM di HP perlu dilihat.

Tampilan: 0,13-0,24% piksel berbeda lebih dari 8/255 dari 0.4.11 di 5 posisi dan 4 waktu (motor lewat), kecerahan rata-rata sama. Selisih ada di garis tepi bidang dan uap bakso (acak). Dua kali menjalankan 0.4.11 sendiri berbeda 0-0,16%.

Yang belum bisa diukur di sandbox: waktu frame di HP. Lavapipe menghitung piksel di CPU, jadi waktu frame sandbox (56 → 55 ms) tidak menggambarkan HP.

Hasil 0.4.12 di HP: CPU render 10,4 → 3,7 ms, draw call 669 → 111 (dengan panel terbuka), rata-rata saat main 35,7 → 26,7 ms (26 → 36 FPS) di depan tambal ban. VRAM 89 → 111 MB. Ukur: semua efek 32-33 ms, semua efek mati 26-30 ms, tanpa lampu 21-24 ms, tekstur saja 18-24 ms; waktu skrip 1-2 ms tanpa efek dan 2-5 ms dengan efek. Susunan "resolusi 3D 50%" tidak membedakan apa pun: dengan vsync, frame jatuh ke 16,7 atau 33,3 ms, jadi rata-rata 25 ms hanya berarti separuh frame terlambat. Belum 60 FPS, dan Ukur lama tidak bisa menunjukkan apakah sisanya di CPU (driver, pengiriman perintah) atau di GPU.

Perubahan 0.4.13:
- **Cahaya lampu diam dipanggang saat impor.** 41 dari 54 lampu di `adegan.json` diam dan tidak berkedip. `alat/impor.gd` menghitung cahayanya di setiap titik sudut bidang dan menyimpannya di mesh (`CUSTOM1`, float 16 bit). Shader titik sudut hanya menghitung lampu yang berkedip (13), bergerak (3), atau ditambahkan sendiri; sebelumnya setiap titik sudut (48 ribu, dua kali per frame untuk layar dan pantulan) menghitung sekitar 6 lampu dengan 3 bacaan tekstur per lampu. Hitungan per piksel (tokoh, kilau lantai, hujan, cipratan) tetap memakai semua lampu. Daftar lampu per sel grid sekarang diawali jumlah lampu untuk titik sudut, dan lampu yang tidak dipanggang ditaruh di depan.
- **Lampu panggang yang diubah tetap benar** (`Lampu.panggang` menyimpan nilai saat dipanggang): lampu itu dihitung lagi seperti lampu biasa dan cahaya panggangnya dihapus dengan lampu koreksi berenergi negatif. `alat/uji_panggang.gd` membandingkan tampilan dengan dan tanpa panggang (waktu dibekukan), juga setelah lampu disembunyikan, dipindah, dan diubah energinya: 0,000% piksel berbeda lebih dari 8/255.
- **Percikan:** titik acak yang sah disiapkan ke kumpulan (2048 per jenis, 8 per frame), butir yang dipindah mengambil satu titik dari kumpulan. Mencari titik baru untuk 10-20 butir per frame adalah bagian terbesar waktu skrip saat efek menyala.
- **Ukur baru:** setiap efek dinyalakan sendiri di atas "semua efek mati", ditambah "tanpa dunia"; vsync dibiarkan; kolom baru waktu CPU thread utama dan semua thread per frame (dari `/proc/thread-self/stat` dan `/proc/self/stat`). Bila waktu CPU thread utama hampir sama dengan waktu frame, batasnya CPU; bila jauh lebih kecil, thread utama menunggu GPU. Baris kedua panel juga menampilkan "CPU utama".
- `mode_uji` (shader tekstur saja, lantai kering) dihapus dari shader.

Tampilan dibanding 0.4.12: 0,09-0,23% piksel berbeda lebih dari 8/255 (letak cipratan sekarang dari kumpulan, uap acak); 1,6-18% piksel berbeda 1-7 tingkat dari pembulatan cahaya panggang. Jemuran yang bergoyang memakai cahaya panggang di posisi diamnya (goyangan paling jauh 2 unit, jangkauan lampu 60-330).

Hasil 0.4.13 di HP: saat baru dibuka FPS sempat 59-60, lalu turun dan menetap di sekitar 30 (rata-rata 29,4 ms, grafik rata). CPU render 0,9 ms dan skrip 1-3 ms, jadi CPU yang terukur bukan batasnya. Ukur (vsync nyala): semua efek 32-35 ms, semua efek mati 27-32 ms, tanpa lampu 25 ms, tanpa dunia 18 ms; selisih antar susunan lebih kecil dari naik-turun antar dua kali uji. Kolom waktu CPU thread kosong: Godot di Android tidak bisa membuka `/proc` lewat `FileAccess`. CPU render turun dari 3,7 ke 0,9 ms tanpa perubahan pada draw call, jadi kecepatan CPU HP sendiri berubah besar antar uji (pengatur frekuensi).

Waktu frame yang rata di 30 FPS setelah sempat 60 lebih cocok dengan pengatur ritme frame daripada dengan beban: beban yang sedikit di atas 16,7 ms membuat setiap frame menunggu vsync berikutnya. Proyek memakai Swappy (frame pacing Android di Godot), yang menahan frame supaya ritmenya rata.

Perubahan 0.4.14 (sengaja sedikit, supaya bisa dibandingkan dengan 0.4.13):
- **Frame pacing Android dimatikan** (`display/window/frame_pacing/android/enable_frame_pacing=false`): vsync biasa tanpa Swappy. Bila beban sedikit di atas 16,7 ms, hasilnya di antara 30 dan 60 FPS, bukan terkunci di 30, dan angka Ukur menunjukkan biaya sebenarnya.
- **Ukur:** kolom `cpu` = waktu CPU per frame dan nama thread tersibuk, dibaca dengan `cat /proc/<pid>/task/*/stat`. Susunan "kisi kasar" memakai `adegan/bidang_kasar.scn` (846 segitiga, bukan 77.770) untuk mengukur biaya jumlah segitiga di HP; menggantikan "tanpa lampu".

Hasil 0.4.14 di HP (Swappy mati): 50-60 FPS saat berjalan, sesekali turun ke 30-an. Di depan tambal ban 16,7 ms rata; di persimpangan saat motor lewat 22,7 ms (46 FPS). Ukur di persimpangan: semua efek 19,7 ms, semua efek mati 17,3 ms, + pantulan 19,9 ms, + glow 17,0 ms, + hujan/percikan/uap 17,2 ms, kisi kasar 17,0 ms, tanpa dunia 16,9 ms. Jadi kunci 30 FPS memang dari Swappy, dan sekarang hanya pantulan yang mendorong frame melewati 16,7 ms (sekitar 2,6 ms). Thread tersibuk `VkThread` (skrip + render) 7-11 ms per frame, juga tanpa dunia, jadi CPU masih punya ruang.

Pantulan menggambar ulang semua bidang dunia (42 ribu segitiga) ke gambar 400x180. Jumlah pikselnya kecil, jadi biayanya ada di segitiga.

Perubahan 0.4.15:
- **Mesh khusus pantulan** (`adegan/bidang_pantul.scn`, lapis 32, hanya kamera pantulan; dipasang `kamera.gd`). Bidang dunia utama pindah ke lapis 64 (hanya kamera utama). Tokoh dan kendaraan tetap dipakai kedua kamera.
- **Kisi adaptif** (`_resolusi` di `alat/impor.gd`): bidang memakai kisi lebih jarang bila cahaya lampu diam di titik kisi halus tetap terwakili dengan selisih di bawah toleransi (0,002 satuan cahaya untuk layar = setengah tingkat warna; 0,012 untuk pantulan). Di daerah yang bisa dijangkau lampu bergerak (lampu tokoh dan dua motor, `_zona_gerak`), kisi layar tetap 12 unit dan kisi pantulan paling jarang 36 unit. Layar: 77.770 → 62.682 segitiga. Pantulan: 19.100 segitiga.
- **Tekstur sprite ditahan** (`SpriteAnim._tekstur_cache`) dan tekstur ketiga arah motor dimuat di awal. Sebelumnya motor yang berbelok melepas tekstur lamanya dan memuatnya lagi dari berkas, yang bisa membuat satu frame tersendat.

Sandbox: segitiga per frame 99-106 ribu → 62-67 ribu; tampilan dibanding 0.4.14: 0,02-0,15% piksel berbeda lebih dari 8/255 (0,03-0,20% lebih dari 4/255), sebagian besar uap yang acak.

Hasil 0.4.15 di HP (bawaan, pantulan 1/2): persimpangan 17,8 ms (58 FPS); Ukur semua efek 18,0 ms (sebelumnya 19,7), + pantulan 17,1 ms (sebelumnya 19,9). Saat motor lewat masih turun ke 40-an FPS. Dengan pantulan resolusi penuh (sakelar "Pantulan 1/2" dimatikan) 28 ms: pantulan penuh empat kali jumlah pikselnya dan garis cahayanya (`coret.gdshader`) memakai 24 bacaan per piksel, bukan 12. Semua susunan Ukur sekarang menempel di 17 ms (batas layar 60 Hz), jadi sisa ruang tiap susunan tidak terlihat, dan biaya motor belum terukur.

Perubahan 0.4.16 (pengukuran, tampilan tidak berubah):
- **Ukur tanpa batas vsync.** Tanpa Swappy, `VSYNC_DISABLED` seharusnya benar-benar melepas batas 60 FPS, jadi angka di bawah 16,7 ms menunjukkan sisa ruang. Judul menulis "vsync mati" bila berhasil.
- **Susunan motor:** motor jalan utama diam di layar dengan lampu menyala, lalu dengan lampu mati (tanpa suara). Di susunan lain kedua motor diparkir supaya tidak lewat di tengah pengukuran. "Kisi kasar" dan `bidang_kasar.scn` dihapus.
- `pencahayaan.gd`: daftar lampu/bayangan tambahan hanya disusun ulang saat ada yang menyala/mati atau berpindah golongan, bukan setiap frame selama ada yang bergerak.

Hasil 0.4.16 di HP: judul "vsync mati", tetapi semua susunan tetap 16,8-17,5 ms, jadi Android tetap membatasi 60 FPS dan sisa ruang tidak terlihat. Yang penting: motor **diam** di layar dengan lampu menyala 17,0 ms dan dengan lampu mati 16,8 ms, sama dengan tanpa motor. Jadi lampu dan sprite motor bukan penyebab turunnya FPS saat motor lewat; sisanya gerakan (motor jalan samping berganti sprite saat berbelok) atau suara.

Perubahan 0.4.17 (pengukuran saja): susunan Ukur diganti menjadi motor diam, motor jalan utama melintas berulang tanpa suara, motor jalan samping berbelok berulang tanpa suara, suara motor saja, dan dua motor dengan suara. Vsync tidak lagi diubah selama Ukur.

Hasil 0.4.17 di HP: semua efek 18,2 ms, motor diam 18,1, motor jalan utama melintas 17,5, motor jalan samping 18,0, suara motor saja 20,2, dua motor + suara 21,1, ulang semua efek 23,0 ms. Gerakan motor tidak menambah apa pun. Tiga susunan terakhir makin lambat sementara waktu CPU `VkThread` per frame turun (8,1 / 8,7 / 7,5 ms, sebelumnya 9,5-11,4), dan susunan terakhir tidak berisi motor maupun suara. Jadi thread utama menunggu, bukan bekerja: GPU HP melambat setelah sekitar 35 detik (panas atau pengatur frekuensi), bukan karena motor. Pada keadaan biasa beban semua efek tepat di batas 16,7 ms, jadi gangguan kecil apa pun menjatuhkan FPS ke 40-50.

Perubahan 0.4.18:
- **Pantulan hanya merender pita yang terpakai.** Lantai hanya ada di bawah garis horizon, jadi shader lantai hanya membaca 74% bagian atas gambar pantulan. Kamera pantulan dipersempit ke pita itu (`_ukuran_pantul`, `_atur` di `kamera.gd`, `riak.w` di shader lantai): 26% lebih sedikit piksel untuk pantulan dan garis cahayanya, hasil sama persis.
- **Cahaya hujan, cipratan, riak, dan kabel dihitung per titik sudut**, bukan per piksel (garis hujan 16 unit, petak cipratan 16 x 12, riak 34 x 34; cahaya lampu meredup sepanjang 60-330 unit).
- **Pantulan adaptif di HP** (`pantulan_adaptif` di `kamera.gd`): bila lebih dari sekitar 12% frame terakhir terlambat (lebih lama dari 1,25 x selang layar), pantulan dan garis cahayanya diperbarui bergantian, masing-masing 30 kali per detik, jadi beban tiap frame rata. Setelah 4 detik dicoba kembali ke 60; bila langsung terlambat lagi, jeda coba berikutnya dilipatduakan sampai 30 detik. Sakelar "Pantulan 30Hz" tetap memaksa mode itu, dan sekarang juga bergantian.
- Suara 3D tidak lagi menanyai mesin fisika (`area_mask = 0`; tidak ada Area3D di adegan).

Sandbox: tampilan dibanding 0.4.17 berbeda 0,00-0,02% piksel (lebih dari 4/255) di luar uap yang acak; logika adaptif diuji dengan frame lambat (masuk mode hemat, jeda 4 → 8 → 16 detik) dan frame tepat waktu (kembali ke 60 dan menetap).

## Versi 0.5: tinjauan dan perapian repo

Tinjauan PR 0.5 (interaksi berbasis data, simpan/muat, Jalan Pasar, jam dan cuaca, menu) menemukan tiga bug, diperbaiki di 0.5.2 dengan uji di `alat/uji_cerita.gd`:
- Sasaran bicara tidak dilepas saat pemain menjauh ke tempat tanpa NPC lain: ikon menempel dan NPC yang sudah jauh masih bisa diajak bicara (`_cari_sasaran` mempertahankan sasaran lama walau di luar jangkauan).
- Dialog terbuka, jeda, "Ke menu utama", lalu "Lanjutkan" mengunci pemain: lokasi dipasang ulang sementara dialog masih memegang NPC yang sudah dibuang. Sekarang `Dialog.batal()` dipanggil sebelum lokasi dipasang dan saat kembali ke menu utama.
- "Mulai baru" langsung menimpa simpanan lewat simpan otomatis. Sekarang simpan otomatis hanya saat pindah lewat pintu, dan "Mulai baru" bertanya dulu bila ada simpanan.

Belum dikerjakan (lihat juga "Kekurangan yang diketahui" di README): progres hanya tersimpan saat pindah lokasi atau lewat menu jeda; simpanan dengan lokasi tak dikenal tidak ditolak; pejalan yang lewat bisa merebut sasaran bicara dari NPC utama; Jalan Pasar padat (18 pejalan di jalur pemain); `cerita.json` belum punya pemeriksa rujukan simpul.

Perapian repo (0.5.3):
- Pembuat aset Python pindah ke `aset/`, dokumen dan gambar pratinjau ke `dok/`. `buat_v3.py` dijalankan dari akar repo: `python aset/buat_v3.py --cepat`.
- `game/data/**/tekstur/` (1.544 berkas, 15 MB) tidak lagi dilacak: hanya masukan untuk atlas, dibuat ulang Python dalam 20 detik. `impor.gd` berhenti dengan pesan jelas bila tekstur belum dibuat.
- Video pratinjau (26 MB) keluar dari repo; tautannya di rilis `media-pratinjau`.
- `impor.gd` hanya menulis adegan yang isinya berubah. Godot memberi nomor acak baru ke setiap node dan sumber daya di setiap penyimpanan, jadi dulu setiap impor mengubah 9 berkas adegan. Adegan teks dibandingkan tanpa nomor itu; adegan biner (mesh gabungan) dibandingkan lewat sidik isi yang disimpan di mesh pertamanya.
- `.github/workflows/uji.yml`: kelima uji game di setiap PR, dan pemeriksaan bahwa hasil `buat_v3.py` + `impor.gd` sama dengan berkas di repo. Versi pustaka Python dikunci di `requirements.txt` supaya hasilnya sama byte demi byte.


Interior warung dan warkop diperdalam (0.5.4):

Dua interior Gang Melati yang paling sering dilihat dari dekat dulu hanya berisi satu dinding belakang bergambar rak. Sekarang keduanya tersusun dari beberapa lapis kedalaman, sehingga isi ruangan saling bergeser saat kamera bergerak (`aset/kota.py`, bagian B dan G di `build()`).

- **Warung Bu Sari**: kedalaman 82 menjadi 120 unit. Dinding belakang setinggi ruangan (`warung_back`) berisi rak per jenis barang, jam, dan pintu ke ruang keluarga (`ruang_belakang`, 44 unit lebih dalam, diterangi TV biru) dengan tirai tersibak. Dinding samping bergambar (`dinding_warung`): rak di kiri, rak rokok, sandal gantung, dan dus air di kanan. Benda berdiri sendiri: kulkas minuman berbentuk kotak (depan, sisi, atas), karung beras, kardus, tabung gas, kerupuk gantung, lampu bohlam gantung, timbangan dan telur di atas etalase.
- **Warkop Kenangan**: dinding belakang mundur dari z 180 ke 250 dan kini setinggi ruangan (`warkop_dinding`): pintu dapur, papan menu, neon, jam, TV, rak gelas dan toples. Dapur (`dapur_back`) berada 70 unit di balik pintu dengan cahaya neon dingin sebagai kontras warna. Meja saji berbentuk kotak di z 205-227 membawa dua baris barang (`saji_depan`, `saji_belakang`), dengan bangku bar, pisang dan lampu gantung, set meja ketiga, krat botol, dan dispenser. Dinding samping (`dinding_warkop`) berisi jendela, poster, meteran, dan kalender.
- `Builder.recess` mendapat `tutup=False` untuk dinding belakang berlubang. `rak_barang` menggantikan rak acak di kedua tempat. Etalase warung memakai `etalase_warung`; `etalase` yang juga dipakai Jalan Pasar tidak berubah, jadi Jalan Pasar sama persis. Dinding lama warkop tetap dipakai kios mie ayam dengan nama `kedai_back`.
- Kamera setinggi 108 unit dan tirai kanopi menutup bagian atas ruangan, jadi plafon tidak terlihat; semua benda gantung ditaruh di bawah garis pandang itu (y < 92 di warung, y < 145 di warkop).
- Biaya: 423 menjadi 454 bidang, 307 menjadi 336 tekstur (atlas tetap satu halaman, 4096x2024), 54 menjadi 59 lampu di Gang Melati. Kelima lampu baru diam dan tidak berkedip, jadi dipanggang ke titik sudut (46 lampu panggang) dan tidak menambah hitungan shader per frame.

Sandbox tidak punya layar atau Vulkan, jadi tampilan hanya diperiksa di perender Python (`dok/pratinjau/`). `uji_jalan.gd` dan `uji_cerita.gd` lulus tanpa layar; uji lain dan tampilan di Godot dijalankan workflow `uji.yml`.
