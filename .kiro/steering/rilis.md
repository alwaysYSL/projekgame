# Rilis APK

- Setiap selesai satu putaran perubahan yang memengaruhi game (kode, aset, data, cerita) dan semua uji lulus:
  commit, push ke branch kerja, lalu langsung buat dan push tag `prototipe-<versi>` tanpa bertanya dulu.
  Tag memicu `.github/workflows/rilis-android.yml` yang membangun APK bertanda tangan dan rilis di GitHub.
- Versi naik di angka terakhir (0.5.1 -> 0.5.2) kecuali pengguna meminta lain.
- Perubahan yang hanya menyentuh dokumen atau berkas `.kiro/` tidak perlu tag sendiri.
- Setelah tag dipush, pantau workflow sampai selesai dan laporkan tautan rilis serta nama berkas APK.
