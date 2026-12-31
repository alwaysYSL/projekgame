## Adegan utama: menyiapkan kontrol. Esc untuk keluar.
extends Node3D


func _ready() -> void:
	_aksi("kiri", [KEY_A, KEY_LEFT])
	_aksi("kanan", [KEY_D, KEY_RIGHT])
	_aksi("bicara", [KEY_E, KEY_ENTER, KEY_SPACE])
	var urut := UrutGambar.new()
	urut.name = "UrutGambar"
	urut.akar = get_node_or_null("Dunia")
	add_child(urut)


func _aksi(nama: StringName, tombol: Array) -> void:
	if InputMap.has_action(nama):
		return
	InputMap.add_action(nama)
	for k in tombol:
		var ev := InputEventKey.new()
		ev.physical_keycode = k
		InputMap.action_add_event(nama, ev)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_tree().quit()
