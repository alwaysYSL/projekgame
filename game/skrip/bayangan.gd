## Bayangan kontak berbentuk elips di lantai (di bawah kaki, roda, properti).
@tool
class_name Bayangan
extends Node3D

@export var rx := 15.0:
	set(v):
		rx = v
		kotor = true
@export var rz := 6.0:
	set(v):
		rz = v
		kotor = true
@export_range(0.0, 1.0) var kuat := 0.55:
	set(v):
		kuat = v
		kotor = true
## Ikut bergerak (motor, tokoh). Lampu/bayangan diam dimasukkan ke grid lampu sekali di awal.
@export var bergerak := false

## Ada yang berubah (posisi, tampil/sembunyi, nilai di atas) sejak terakhir dikirim ke shader oleh Pencahayaan.
var kotor := true


func _enter_tree() -> void:
	add_to_group("bayangan")
	set_notify_transform(true)
	kotor = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED or what == NOTIFICATION_VISIBILITY_CHANGED:
		kotor = true
