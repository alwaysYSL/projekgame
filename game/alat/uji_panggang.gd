## Uji cahaya panggang: tampilan dengan panggang harus sama dengan tanpa panggang (semua lampu dihitung shader),
## juga setelah lampu panggang disembunyikan, dipindah, dan diubah energinya (jalur koreksi).
##   godot --rendering-method mobile --resolution 1600x720 --fixed-fps 24 --script res://alat/uji_panggang.gd
extends SceneTree

const BATAS := 0.05     # persen piksel yang boleh berbeda lebih dari 8/255


func _initialize() -> void:
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	_jalan.call_deferred(adegan)


func _tangkap(adegan: Node) -> Image:
	for efek in ["Hujan", "Dunia/Percikan", "Dunia/UapBakso"]:      # bagian acak dimatikan
		(adegan.get_node(efek) as Node3D).visible = false
	for i in 12:
		adegan.get_node("Kamera").lompat()
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()


func _beda(a: Image, b: Image) -> float:
	var n := 0
	for y in a.get_height():
		for x in a.get_width():
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			if maxf(absf(p.r - q.r), maxf(absf(p.g - q.g), absf(p.b - q.b))) > 8.0 / 255.0:
				n += 1
	return 100.0 * n / (a.get_width() * a.get_height())


func _jalan(adegan: Node) -> void:
	var cahaya := adegan.get_node("Dunia/Pencahayaan")
	var pemain := adegan.get_node("Pemain") as Node3D
	pemain.process_mode = Node.PROCESS_MODE_DISABLED
	for n in adegan.get_children():
		if n.name in ["MotorSimpang", "MotorUtama"] or String(n.name).begins_with("Pejalan"):
			n.process_mode = Node.PROCESS_MODE_DISABLED
	for i in 30:
		await process_frame
	Engine.time_scale = 0.0              # bekukan animasi, kedip, dan riak supaya dua tangkapan bisa dibandingkan
	var lulus := true
	var lampu: Array = adegan.get_node("Dunia/Lampu").get_children().filter(func(l: Node) -> bool: return l.panggang.size() == 8)
	var awal := {}
	for tahap in ["utuh", "diubah"]:
		if tahap == "diubah":
			# tiga lampu panggang terdekat ke tengah layar: sembunyikan, pindahkan, ubah energi
			lampu.sort_custom(func(a: Node3D, b: Node3D) -> bool:
				return absf(a.position.x - 950.0) < absf(b.position.x - 950.0))
			lampu[0].visible = false
			lampu[1].position += Vector3(40, 0, 10)
			lampu[2].energi *= 3.0
		for x in [300.0, 950.0, 1500.0]:
			pemain.global_position.x = x
			cahaya.panggang = true
			var a: Image = await _tangkap(adegan)
			cahaya.panggang = false
			var b: Image = await _tangkap(adegan)
			var beda := _beda(a, b)
			print("panggang %-7s x=%4d: %.3f%% piksel berbeda" % [tahap, x, beda])
			lulus = lulus and beda <= BATAS
			if tahap == "utuh":
				awal[x] = a
			elif x == 950.0:
				# perubahan lampu harus memang terlihat, kalau tidak uji ini tidak membuktikan apa-apa
				var ubah := _beda(awal[x], a)
				print("lampu diubah mengubah %.1f%% piksel" % ubah)
				lulus = lulus and ubah > 0.3
	# dunia disembunyikan lalu ditampilkan lagi: lampu panggang harus kembali ke grid, bukan menjadi lampu tambahan
	var dunia := adegan.get_node("Dunia") as Node3D
	dunia.visible = false
	for i in 5:
		await process_frame
	dunia.visible = true
	for i in 5:
		await process_frame
	print("lampu per piksel setelah dunia disembunyikan lalu tampil: %d" % cahaya.lampu_aktif)
	lulus = lulus and cahaya.lampu_aktif < 20
	print("UJI PANGGANG: %s" % ("LULUS" if lulus else "GAGAL"))
	quit(0 if lulus else 1)
