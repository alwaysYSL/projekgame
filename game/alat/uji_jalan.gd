## Uji otomatis: tekan "kanan" beberapa detik lalu "kiri", periksa pemain dan kamera ikut bergerak.
##   godot --script res://alat/uji_jalan.gd
extends SceneTree


func _initialize() -> void:
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	_jalan.call_deferred(adegan)


func _tunggu(detik: float) -> void:
	await create_timer(detik).timeout


func _jalan(adegan: Node) -> void:
	var pemain: Node3D = adegan.get_node("Pemain")
	var kam = adegan.get_node("Kamera")
	await _tunggu(0.5)
	var x0 := pemain.position.x
	Input.action_press("kanan")
	await _tunggu(3.0)
	Input.action_release("kanan")
	var x1 := pemain.position.x
	var anim1: String = pemain.get_node("Sprite").animasi
	await _tunggu(1.0)
	var anim_diam: String = pemain.get_node("Sprite").animasi
	Input.action_press("kiri")
	await _tunggu(1.0)
	Input.action_release("kiri")
	var x2 := pemain.position.x
	var balik: bool = pemain.get_node("Sprite").balik
	print("x awal %.1f -> kanan %.1f -> kiri %.1f | animasi jalan=%s diam=%s balik=%s | kamera x=%.1f" % [x0, x1, x2, anim1, anim_diam, balik, kam.x])
	var ok: bool = x1 > x0 + 150.0 and x2 < x1 - 40.0 and anim1 == "mc_jalan" and anim_diam == "mc_diam_34" and balik and kam.x > 300.0
	print("UJI JALAN: ", "LULUS" if ok else "GAGAL")
	quit(0 if ok else 1)
