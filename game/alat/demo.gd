## Rekam demo berjalan sebagai deretan PNG (lalu gabungkan dengan ffmpeg).
##   godot --fixed-fps 24 --script res://alat/demo.gd -- keluar=/jalur/folder detik=24
## Pemain diam 2,2 detik, berjalan ke kanan sampai x = 1480, lalu diam lagi.
extends SceneTree

var _keluar := "res://tangkapan/demo"
var _detik := 24.0
var _fps := 24


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("keluar="):
			_keluar = a.substr(7)
		elif a.begins_with("detik="):
			_detik = float(a.substr(6))
		elif a.begins_with("fps="):
			_fps = int(a.substr(4))
	DirAccess.make_dir_recursive_absolute(_keluar)
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	_jalan.call_deferred(adegan)


func _jalan(adegan: Node) -> void:
	var pemain: Node3D = adegan.get_node("Pemain")
	var n := int(_detik * _fps)
	for f in n:
		var t := float(f) / _fps
		var jalan := t > 2.2 and pemain.position.x < 1480.0
		if jalan:
			Input.action_press("kanan")
		else:
			Input.action_release("kanan")
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%05d.png" % [_keluar, f])
		if f % 48 == 0:
			print("frame ", f, "/", n)
	quit()
