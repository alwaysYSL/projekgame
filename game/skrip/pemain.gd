## Tokoh utama: jalan kiri/kanan di trotoar depan (A/D atau panah). Turun ke aspal saat menyeberang.
class_name Pemain
extends Node3D

@export var kecepatan := 62.0
@export var x_awal := 250.0
@export var batas_kiri := 120.0
@export var batas_kanan := 1960.0
@export var fps_jalan := 10.0
@export var fps_diam := 2.5

var arah := 1.0
var berjalan := false

@onready var sprite: SpriteAnim = $Sprite


func _ready() -> void:
	position = Vector3(x_awal, DataJalan.tanah(x_awal), 0.0)


func _process(delta: float) -> void:
	var ax := Input.get_axis("kiri", "kanan")
	berjalan = absf(ax) > 0.01
	if berjalan:
		arah = signf(ax)
		position.x = clampf(position.x + ax * kecepatan * delta, batas_kiri, batas_kanan)
	sprite.animasi = "mc_jalan" if berjalan else "mc_diam_34"
	sprite.fps = fps_jalan if berjalan else fps_diam
	sprite.balik = arah < 0.0
	position.y = DataJalan.tanah(position.x)
