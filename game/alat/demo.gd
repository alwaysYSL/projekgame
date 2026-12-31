## Rekam demo: pemain berjalan ke warung, bicara dengan Bu Sari, lalu lanjut berjalan ke kanan.
## Dengan audio (Movie Maker Godot, hasil AVI):
##   godot --write-movie /jalur/demo.avi --fixed-fps 24 --script res://alat/demo.gd
## Hanya gambar (deretan PNG):
##   godot --fixed-fps 24 --script res://alat/demo.gd -- keluar=/jalur/folder
extends SceneTree

var _keluar := ""
var _fps := 24
var _detik_maks := 60.0


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("keluar="):
			_keluar = a.substr(7)
		elif a.begins_with("fps="):
			_fps = int(a.substr(4))
		elif a.begins_with("detik="):
			_detik_maks = float(a.substr(6))
	if _keluar != "":
		DirAccess.make_dir_recursive_absolute(_keluar)
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	_jalan.call_deferred(adegan)


var _f := 0


func _bingkai() -> void:
	await process_frame
	if _keluar != "":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%05d.png" % [_keluar, _f])
	_f += 1


func _tunggu(detik: float) -> void:
	for i in int(detik * _fps):
		await _bingkai()


func _jalan_ke(pemain: Node3D, x: float) -> void:
	var aksi := "kanan" if x > pemain.position.x else "kiri"
	Input.action_press(aksi)
	while (aksi == "kanan" and pemain.position.x < x) or (aksi == "kiri" and pemain.position.x > x):
		await _bingkai()
		if _f > _detik_maks * _fps:
			break
	Input.action_release(aksi)


func _jalan(adegan: Node) -> void:
	var pemain: Node3D = adegan.get_node("Pemain")
	var dialog = adegan.get_node("Dialog")
	pemain.position.x = 110.0
	adegan.get_node("Kamera").lompat()
	await _tunggu(1.5)
	await _jalan_ke(pemain, 252.0)                     # mendekati warung: ikon bicara muncul
	await _tunggu(1.0)
	dialog.tekan()                                    # buka dialog
	while dialog.aktif:
		await _tunggu(0.25)
		if dialog._pilih >= 0:                        # pilihan jawaban: ambil yang pertama
			await _tunggu(1.1)
			dialog.tekan()
			continue
		if dialog._baris.is_empty():
			continue
		if dialog._tampil >= dialog._teks_baris().length():
			await _tunggu(1.1)                        # beri waktu membaca
			dialog.tekan()
	await _tunggu(0.8)
	await _jalan_ke(pemain, 830.0)
	adegan.get_node("MotorSimpang").belok_dalam(4.5)  # motor keluar gang saat pemain di persimpangan
	await _jalan_ke(pemain, 900.0)
	await _tunggu(5.0)                                # lihat motor belok ke jalan utama
	await _jalan_ke(pemain, 1480.0)
	await _tunggu(2.5)
	print("demo selesai: ", _f, " frame")
	quit()
