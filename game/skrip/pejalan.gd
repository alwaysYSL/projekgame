## Warga yang berjalan bolak-balik sepanjang jalan depan. Saat diajak bicara (anak Interaktif sibuk), ia berhenti,
## memakai animasi diam, dan menoleh ke pemain; setelah selesai ia melanjutkan perjalanan.
extends Node3D

@export var kecepatan := 34.0
@export var x_awal := 1320.0
## Saat melewati x_akhir, pejalan muncul lagi di x_mulai.
@export var x_mulai := 1500.0
@export var x_akhir := -100.0
## Animasi saat berhenti diajak bicara (kosong = tetap animasi jalan, tapi tidak bergerak).
@export var animasi_diam := ""

var _interaksi: Interaktif
var _sprite: SpriteAnim
var _animasi_jalan := ""


func _ready() -> void:
	position.x = x_awal
	_interaksi = get_node_or_null("Interaksi") as Interaktif
	_sprite = get_node_or_null("Sprite") as SpriteAnim
	if _sprite:
		_animasi_jalan = _sprite.animasi
		_sprite.balik = x_akhir < x_mulai
		if animasi_diam != "":
			SpriteAnim.siapkan_tekstur(animasi_diam)
	if _interaksi and animasi_diam != "":
		_interaksi.animasi_bicara = animasi_diam


func _process(delta: float) -> void:
	if _interaksi and _interaksi.sibuk:
		return
	if _sprite and _sprite.animasi != _animasi_jalan:
		_sprite.animasi = _animasi_jalan
		_sprite.balik = x_akhir < x_mulai
	var arah := signf(x_akhir - x_mulai)
	position.x += arah * kecepatan * delta
	if (arah < 0.0 and position.x < x_akhir) or (arah > 0.0 and position.x > x_akhir):
		position.x = x_mulai
	position.y = DataJalan.tanah(position.x)
