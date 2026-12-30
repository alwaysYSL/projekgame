## Motor yang lewat berulang-ulang.
## SIMPANG: keluar dari jalan samping menuju kamera. JALAN: melintas di jalan utama depan.
extends Node3D

enum Mode { SIMPANG, JALAN }

@export var mode := Mode.SIMPANG
@export var kecepatan := 110.0
## Detik menunggu sebelum lintasan pertama.
@export var tunda := 0.0
## Detik kosong di antara dua lintasan.
@export var jeda := 1.3
@export_group("Simpang")
@export var x_jalur := 928.8
@export var z_mulai := 1300.0
@export var z_akhir := 120.0
@export_group("Jalan")
@export var z_jalur := -95.0
@export var x_mulai := 1900.0
@export var x_akhir := -300.0

var _t := 0.0


func _ready() -> void:
	_perbarui()                 # atur posisi dan visibilitas sebelum frame pertama


func _process(delta: float) -> void:
	_t += delta
	_perbarui()


func _perbarui() -> void:
	var a := z_mulai if mode == Mode.SIMPANG else x_mulai
	var b := z_akhir if mode == Mode.SIMPANG else x_akhir
	var lama := absf(a - b) / kecepatan
	var s := fmod(_t - tunda, lama + jeda)
	visible = _t >= tunda and s < lama
	var v := a + signf(b - a) * s * kecepatan
	if mode == Mode.SIMPANG:
		position = Vector3(x_jalur, DataJalan.aspal_y(), -v)
	else:
		position = Vector3(v, DataJalan.aspal_y(), -z_jalur)
