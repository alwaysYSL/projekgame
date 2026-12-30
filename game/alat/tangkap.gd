## Tangkap layar otomatis untuk memeriksa tampilan tanpa bermain.
##   godot --script res://alat/tangkap.gd -- x=250,450,990 keluar=res://tangkapan
## Untuk setiap x: pemain dipindah ke x, kamera melompat, tunggu beberapa frame, lalu simpan PNG.
extends SceneTree

var _xs: Array[float] = [250.0]
var _keluar := "res://tangkapan"
var _tunggu := 30
var _glow := []
var _env := {}


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("x="):
			_xs.clear()
			for s in a.substr(2).split(","):
				_xs.append(float(s))
		elif a.begins_with("keluar="):
			_keluar = a.substr(7)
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
	var pemain: Node3D = adegan.get_node("Pemain")
	var kam = adegan.get_node("Kamera")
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
