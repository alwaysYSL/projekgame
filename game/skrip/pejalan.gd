## Warga yang berjalan bolak-balik sepanjang jalan depan (contoh: ibu berpayung).
extends Node3D

@export var kecepatan := 34.0
@export var x_awal := 1320.0
## Saat melewati x_akhir, pejalan muncul lagi di x_mulai.
@export var x_mulai := 1500.0
@export var x_akhir := -100.0


func _ready() -> void:
	position.x = x_awal


func _process(delta: float) -> void:
	var arah := signf(x_akhir - x_mulai)
	position.x += arah * kecepatan * delta
	if (arah < 0.0 and position.x < x_akhir) or (arah > 0.0 and position.x > x_akhir):
		position.x = x_mulai
	position.y = DataJalan.tanah(position.x)
