## Adegan utama: menyiapkan kontrol. Esc untuk keluar.
extends Node3D


func _ready() -> void:
	_aksi("kiri", [KEY_A, KEY_LEFT])
	_aksi("kanan", [KEY_D, KEY_RIGHT])
	_aksi("bicara", [KEY_E, KEY_ENTER, KEY_SPACE])
	# tidak ada Area3D pengatur gema di adegan ini: suara 3D tidak perlu menanyai mesin fisika setiap langkah
	for s in find_children("*", "AudioStreamPlayer3D", true, false):
		(s as AudioStreamPlayer3D).area_mask = 0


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
