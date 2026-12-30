## Bayangan kontak berbentuk elips di lantai (di bawah kaki, roda, properti).
@tool
class_name Bayangan
extends Node3D

@export var rx := 15.0
@export var rz := 6.0
@export_range(0.0, 1.0) var kuat := 0.55


func _enter_tree() -> void:
	add_to_group("bayangan")
