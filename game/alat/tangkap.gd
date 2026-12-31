## Tangkap layar otomatis untuk memeriksa tampilan tanpa bermain.
##   godot --script res://alat/tangkap.gd -- x=250,450,990 keluar=res://tangkapan
## Lokasi lain: -- lokasi=pasar x=400,900
## Deret waktu di satu posisi (pakai --fixed-fps 24): -- x=990 seri=12,13,14 (detik sejak mulai)
## Untuk setiap x: pemain dipindah ke x, kamera melompat, tunggu beberapa frame, lalu simpan PNG.
extends SceneTree

var _xs: Array[float] = [250.0]
var _keluar := "res://tangkapan"
var _tunggu := 30
var _seri: Array[float] = []
var _glow := []
var _env := {}
var _lokasi := ""


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("x="):
			_xs.clear()
			for s in a.substr(2).split(","):
				_xs.append(float(s))
		elif a.begins_with("keluar="):
			_keluar = a.substr(7)
		elif a.begins_with("seri="):
			for v in a.substr(5).split(","):
				_seri.append(float(v))
		elif a.begins_with("lokasi="):
			_lokasi = a.substr(7)
		elif a.begins_with("tunggu="):
			_tunggu = int(a.substr(7))
		elif a.begins_with("env:"):       # env:properti=nilai (untuk menyetel Environment)
			var kv := a.substr(4).split("=")
			_env[kv[0]] = str_to_var(kv[1])
		elif a.begins_with("glow="):      # glow=intensitas,ambang,skala (untuk menyetel)
			_glow = Array(a.substr(5).split(",")).map(func(v): return float(v))
	DirAccess.make_dir_recursive_absolute(_keluar)
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	for k in _env:
		adegan.get_node("Lingkungan").environment.set(k, _env[k])
	if _glow.size() == 3:
		var env: Environment = adegan.get_node("Lingkungan").environment
		env.glow_intensity = _glow[0]
		env.glow_hdr_threshold = _glow[1]
		env.glow_hdr_scale = _glow[2]
	_jalan.call_deferred(adegan)


func _jalan(adegan: Node) -> void:
	adegan.get_node("Waktu").set("jalan", false)
	var lok := adegan.get_node("Lokasi") as Lokasi
	if _lokasi != "" and lok.aktif != _lokasi:
		lok.pasang(_lokasi)
	var pemain: Node3D = adegan.get_node("Pemain")
	var kam = adegan.get_node("Kamera")
	if not _seri.is_empty():
		pemain.position.x = _xs[0]
		var f := 0
		for t in _seri:
			while f < int(t * 24.0):
				kam.lompat()
				await process_frame
				f += 1
			await RenderingServer.frame_post_draw
			var p := "%s/t%05.1f.png" % [_keluar, t]
			root.get_texture().get_image().save_png(p)
			print("tersimpan ", p)
		quit()
		return
	for x in _xs:
		pemain.position.x = x
		for i in _tunggu:
			kam.lompat()
			await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		var p := "%s/x%04d.png" % [_keluar, int(x)]
		img.save_png(p)
		print("tersimpan ", p, " ", img.get_size())
	quit()
