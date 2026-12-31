## Uji panel debug: buka panel, balik setiap sakelar efek lalu kembalikan, simpan tangkapan layar.
##   godot --script res://alat/uji_panel.gd -- keluar=/jalur/folder
extends SceneTree

var _keluar := ""


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("keluar="):
			_keluar = a.substr(7)
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	_uji.call_deferred(adegan)


func _tunggu(n: int) -> void:
	for i in n:
		await process_frame


func _simpan(nama: String) -> void:
	if _keluar == "":
		return
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(_keluar)
	root.get_texture().get_image().save_png("%s/%s.png" % [_keluar, nama])


func _uji(adegan: Node) -> void:
	var panel: Node = adegan.get_node("PanelDebug")
	adegan.get_node("Pemain").position.x = 990.0
	adegan.get_node("Kamera").lompat()
	await _tunggu(3)
	panel._alih()
	await _tunggu(40)
	await _simpan("panel_buka")
	var sakelar: Array = []
	for b in panel.find_children("*", "Button", true, false):
		if (b as Button).toggle_mode:
			sakelar.append(b)
	for b in sakelar:
		b.button_pressed = not b.button_pressed
	await _tunggu(20)
	await _simpan("panel_dibalik")
	var ok: bool = sakelar.size() == 7 and not adegan.get_node("Hujan").visible
	for b in sakelar:
		b.button_pressed = not b.button_pressed
	await _tunggu(10)
	ok = ok and adegan.get_node("Hujan").visible
	print("sakelar: ", sakelar.size(), "  teks panel:\n", panel._teks.text)
	print("UJI PANEL: ", "LULUS" if ok else "GAGAL")
	quit(0 if ok else 1)
