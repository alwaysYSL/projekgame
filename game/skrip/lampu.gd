## Titik lampu. Dikumpulkan oleh Pencahayaan dan dipakai semua shader (bukan OmniLight3D),
## supaya hasilnya sama dengan pratinjau Python dan tidak dibatasi jumlah lampu per objek.
@tool
class_name Lampu
extends Node3D

@export var warna := Color(1.0, 0.84, 0.59)
@export var jangkauan := 120.0
@export var energi := 1.0
## 0 = stabil. Nilai > 0 membuat lampu berkedip (neon rusak, api).
@export var kedip := 0.0
## Ikut bergerak (motor, tokoh). Lampu/bayangan diam dimasukkan ke grid lampu sekali di awal.
@export var bergerak := false


func _enter_tree() -> void:
	add_to_group("lampu")
