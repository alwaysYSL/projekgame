## Titik lampu. Dikumpulkan oleh Pencahayaan dan dipakai semua shader (bukan OmniLight3D),
## supaya hasilnya sama dengan pratinjau Python dan tidak dibatasi jumlah lampu per objek.
@tool
class_name Lampu
extends Node3D

@export var warna := Color(1.0, 0.84, 0.59):
	set(v):
		warna = v
		kotor = true
@export var jangkauan := 120.0:
	set(v):
		jangkauan = v
		kotor = true
@export var energi := 1.0:
	set(v):
		energi = v
		kotor = true
## 0 = stabil. Nilai > 0 membuat lampu berkedip (neon rusak, api).
@export var kedip := 0.0:
	set(v):
		kedip = v
		kotor = true
## Ikut bergerak (motor, tokoh). Lampu/bayangan diam dimasukkan ke grid lampu sekali di awal.
@export var bergerak := false

## Ada yang berubah (posisi, tampil/sembunyi, nilai di atas) sejak terakhir dikirim ke shader oleh Pencahayaan.
var kotor := true


func _enter_tree() -> void:
	add_to_group("lampu")
	set_notify_transform(true)
	kotor = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED or what == NOTIFICATION_VISIBILITY_CHANGED:
		kotor = true
