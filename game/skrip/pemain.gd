## Tokoh utama: jalan kiri/kanan di trotoar depan (A/D atau panah). Turun ke aspal saat menyeberang.
## Supaya tidak tenggelam di latar yang gelap: cahaya tepi (sorot) di sprite + lampu isi kecil yang ikut.
class_name Pemain
extends Node3D

@export var kecepatan := 62.0
@export var x_awal := 250.0
@export var batas_kiri := 120.0
@export var batas_kanan := 1960.0
@export var fps_jalan := 10.0
@export var fps_diam := 2.5
## Frame animasi jalan saat telapak menapak (untuk bunyi langkah).
@export var frame_menapak: Array[int] = [0, 4]
@export var suara_langkah: Array[AudioStream] = []

var arah := 1.0
var berjalan := false
## Dimatikan saat dialog berlangsung.
var bisa_gerak := true

var _frame_lalu := -1
var _rng := RandomNumberGenerator.new()

@onready var sprite: SpriteAnim = $Sprite
@onready var langkah: AudioStreamPlayer3D = get_node_or_null("Langkah")


func _ready() -> void:
	position = Vector3(x_awal, DataJalan.tanah(x_awal), 0.0)


## Pindahkan pemain ke x (misalnya saat masuk lokasi), menghadap arah (+1 kanan, -1 kiri).
func letakkan(x: float, arah_baru := 1.0) -> void:
	position = Vector3(clampf(x, batas_kiri, batas_kanan), DataJalan.tanah(x), 0.0)
	arah = arah_baru
	sprite.balik = arah < 0.0


func _process(delta: float) -> void:
	var ax := Input.get_axis("kiri", "kanan") if bisa_gerak else 0.0
	berjalan = absf(ax) > 0.01
	if berjalan:
		arah = signf(ax)
		position.x = clampf(position.x + ax * kecepatan * delta, batas_kiri, batas_kanan)
	sprite.animasi = "mc_jalan" if berjalan else "mc_diam_34"
	sprite.fps = fps_jalan if berjalan else fps_diam
	sprite.balik = arah < 0.0
	position.y = DataJalan.tanah(position.x)
	_bunyi_langkah()


func _bunyi_langkah() -> void:
	if not berjalan:
		_frame_lalu = -1
		return
	var f := sprite.frame_sekarang()
	if f != _frame_lalu and f in frame_menapak and langkah and not suara_langkah.is_empty():
		langkah.stream = suara_langkah[_rng.randi() % suara_langkah.size()]
		langkah.pitch_scale = _rng.randf_range(0.92, 1.08)
		langkah.play()
	_frame_lalu = f
