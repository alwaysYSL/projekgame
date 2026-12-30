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

File `godot/adegan.json` berisi posisi semua quad, lampu, dan kabel. Tekstur ada di `godot/tekstur/`. Skrip impor kecil bisa membangun adegan ini otomatis di Godot.

## Revisi v3.1

- **Skala sprite.** Karakter, kendaraan, dan properti kini berukuran dunia tetap (1 piksel karakter = 1 unit, properti = 1,3 unit). Sebelumnya ukurannya tetap di layar, sehingga orang di ujung jalan samping tampak raksasa. Di Godot: `Sprite3D.pixel_size` sama untuk semua karakter, jangan diskalakan menurut jarak.
- **Interior tertutup.** Setiap ruang menjorok (`recess`) punya dinding penutup di belakang tekstur interior. Warkop punya dinding belakang setinggi plafon dan dinding dalam kiri/kanan, jadi jalan samping tidak lagi terlihat tembus.
- **Jalan Kenanga tanpa trotoar.** Aspal langsung ke kaki bangunan (y = -10). Sudut trotoar utama dan profil tangga warkop ditutup dengan muka samping.
- **Aspal depan.** Ada marka tepi, kisi saluran air, tutup gorong-gorong, jejak ban, dan sampah kecil. Pantulan lampu dioles memanjang ke arah kamera, seperti di aspal basah sungguhan. Di Godot efek ini dibuat dengan shader lantai: SSR atau pantulan cermin, lalu blur vertikal pada bagian terang.
- **Animasi NPC.** Lihat `karakter/animasi.json` (nama, jumlah frame, ukuran frame, fps). Di Godot setiap lembar dipakai oleh `AnimatedSprite3D` dengan `SpriteFrames`. Piksel layar HP berwarna (196, 232, 255) adalah area emisi.

## Revisi v3.2: bangunan sebagai volume

- **Sistem `Massa`.** Bangunan tidak lagi dibuat dari fasad lepas. Setiap bangunan adalah satu blok (`Massa.blok`) dengan muka depan, dua dinding samping, pelat belakang, dan atap: dak datar, pelana menghadap jalan (`pelana_x`), atau pelana menyamping (`pelana_z`). Di atasnya bisa ada toren air atau antena. Karena tiap blok tertutup, tidak ada celah ke langit dari sudut kamera mana pun.
- **Gang.** Deretan gang kini berupa rumah berkedalaman dengan atap pelana, dan ujung gang ditutup sebuah rumah, jadi gang tidak lagi tembus ke latar belakang.
- **Jalan samping.** Semua ruko di jalan samping menjadi blok. Lantai atas warkop juga menjadi blok.
- **Baris rumah belakang.** Satu baris rumah acak (z sekitar 330 sampai 390, tinggi 330 sampai 450) mengisi celah langit di antara bangunan depan. Baris ini dilewati di bukaan gang dan persimpangan.
- **Pemeriksaan lubang.** Langit diganti magenta lalu dirender ulang. Piksel magenta yang tersisa berarti ada lubang.
- **Jumlah elemen.** 409 quad, 47 lampu, 52 kabel (`godot/adegan.json`). Di Godot, satu blok sebaiknya dijadikan satu `MeshInstance3D` (atau `CSGBox3D` saat prototipe) supaya mudah dipindah.
