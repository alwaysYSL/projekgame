## Ukur waktu frame rata-rata untuk beberapa susunan efek, lalu simpan tangkapan layar tiap susunan.
##   godot --resolution 1600x720 --script res://alat/ukur.gd -- keluar=/jalur/folder frame=120
## Angka di sandbox (lavapipe, GPU perangkat lunak) hanya untuk membandingkan sebelum/sesudah, bukan angka HP.
extends SceneTree

var _keluar := ""
var _frame := 120


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("keluar="):
			_keluar = a.substr(7)
		elif a.begins_with("frame="):
			_frame = a.substr(6).to_int()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	_jalan.call_deferred(adegan)


func _tunggu(n: int) -> void:
	for i in n:
		await process_frame


func _ukur(nama: String) -> void:
	await _tunggu(20)
	var t0 := Time.get_ticks_usec()
	await _tunggu(_frame)
	var ms := (Time.get_ticks_usec() - t0) / 1000.0 / _frame
	var cahaya := root.get_node_or_null("Utama/Dunia/Pencahayaan")
	var info := ""
	if cahaya:
		info = "  lampu %s/%s bayangan %s" % [cahaya.get("lampu_aktif"), cahaya.get("lampu_total"), cahaya.get("bayangan_aktif")]
	print("UKUR %-28s %7.2f ms%s" % [nama, ms, info])
	if _keluar != "":
		await RenderingServer.frame_post_draw
		DirAccess.make_dir_recursive_absolute(_keluar)
		root.get_texture().get_image().save_png("%s/%s.png" % [_keluar, nama])


func _jalan(adegan: Node) -> void:
	var kam := adegan.get_node("Kamera")
	var cahaya := adegan.get_node("Dunia/Pencahayaan")
	var env := (adegan.get_node("Lingkungan") as WorldEnvironment).environment
	# kamera di persimpangan (bagian paling ramai lampu)
	var pemain := adegan.get_node("Pemain") as Node3D
	pemain.global_position.x = 900.0
	pemain.process_mode = Node.PROCESS_MODE_DISABLED
	kam.lompat()
	print("UKUR layar ", root.get_visible_rect().size, " jendela ", DisplayServer.window_get_size())
	await _ukur("1_semua_efek")
	kam.atur_pantulan(false)
	await _ukur("2_tanpa_pantulan")
	kam.atur_pantulan(true)
	kam.atur_pantulan_setengah(true)
	await _ukur("3_pantulan_setengah")
	kam.atur_pantulan_30hz(true)
	await _ukur("3b_pantulan_setengah_30hz")
	kam.atur_pantulan_30hz(false)
	kam.atur_pantulan_setengah(false)
	env.glow_enabled = false
	await _ukur("4_tanpa_glow")
	env.glow_enabled = true
	cahaya.set("pilah", false)
	await _ukur("5_tanpa_grid_lampu")
	cahaya.set("pilah", true)
	quit()
