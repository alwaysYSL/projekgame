## Uji kontrol sentuh tanpa HP: tombol dipaksa tampil, lalu ketukan disimulasikan.
##   godot --script res://alat/uji_sentuh.gd -- keluar=/jalur/folder
## Mencetak "UJI SENTUH: LULUS" bila tombol kanan menggerakkan pemain dan ketukan membuka serta melanjutkan dialog.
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


func _sentuh(pos: Vector2, tekan: bool, indeks := 0) -> void:
	var ev := InputEventScreenTouch.new()
	ev.index = indeks
	ev.position = pos
	ev.pressed = tekan
	root.push_input(ev, true)


func _tengah(b: TouchScreenButton) -> Vector2:
	return b.position + Vector2(20, 20) * b.scale


func _uji(adegan: Node) -> void:
	var pemain: Node3D = adegan.get_node("Pemain")
	var dialog = adegan.get_node("Dialog")
	var sentuh: Node = adegan.get_node("KontrolSentuh")
	await _tunggu(2)
	for b in sentuh.get_children():
		(b as TouchScreenButton).visibility_mode = TouchScreenButton.VISIBILITY_ALWAYS
	var ok := true
	# tahan tombol kanan 1 detik
	pemain.position.x = 150.0
	var x0 := pemain.position.x
	_sentuh(_tengah(sentuh.get_node("Tombol_kanan")), true)
	await _tunggu(30)
	if _keluar != "":
		await RenderingServer.frame_post_draw
		DirAccess.make_dir_recursive_absolute(_keluar)
		root.get_texture().get_image().save_png(_keluar + "/sentuh_jalan.png")
	_sentuh(_tengah(sentuh.get_node("Tombol_kanan")), false)
	await _tunggu(3)
	print("kanan: x %.1f -> %.1f" % [x0, pemain.position.x])
	ok = ok and pemain.position.x > x0 + 20.0
	# ke dekat Bu Sari, ketuk tombol bicara
	pemain.position.x = 252.0
	await _tunggu(5)
	var tb: TouchScreenButton = sentuh.get_node("Tombol_bicara")
	print("tombol bicara tampil: ", tb.visible)
	ok = ok and tb.visible
	if _keluar != "":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(_keluar + "/sentuh_dekat.png")
	_sentuh(_tengah(tb), true)
	await _tunggu(2)
	_sentuh(_tengah(tb), false)
	await _tunggu(2)
	print("dialog aktif setelah ketuk: ", dialog.aktif)
	ok = ok and dialog.aktif
	# ketuk di mana saja: baris penuh, lalu baris berikutnya
	var i0: int = dialog._i
	for k in 2:
		_sentuh(Vector2(320, 120), true, 1)
		await _tunggu(2)
		_sentuh(Vector2(320, 120), false, 1)
		await _tunggu(2)
	if _keluar != "":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(_keluar + "/sentuh_dialog.png")
	print("baris dialog: %d -> %d" % [i0, dialog._i])
	ok = ok and dialog._i == i0 + 1
	print("UJI SENTUH: ", "LULUS" if ok else "GAGAL")
	quit(0 if ok else 1)
