## Tombol layar sentuh untuk HP: kiri, kanan, dan bicara. Hanya tampil di perangkat layar sentuh.
## Saat dialog terbuka, tombol disembunyikan dan ketukan di mana saja melanjutkan dialog.
class_name KontrolSentuh
extends CanvasLayer

@export var dialog: Dialog
@export var ukuran := 1.6              # tombol 40x40 texel digambar 1,6x (64x64 piksel layar dasar 640x360)
@export var tepi := 14.0

var _kiri: TouchScreenButton
var _kanan: TouchScreenButton
var _bicara: TouchScreenButton


func _ready() -> void:
	layer = 6
	var layar := Vector2(640, 360)
	var s := 40.0 * ukuran
	_kiri = _tombol("kiri", "kiri", Vector2(tepi, layar.y - s - tepi))
	_kanan = _tombol("kanan", "kanan", Vector2(tepi * 2.0 + s, layar.y - s - tepi))
	_bicara = _tombol("bicara", "bicara", Vector2(layar.x - s - tepi, layar.y - s - tepi))


func _tombol(nama: String, aksi: StringName, pos: Vector2) -> TouchScreenButton:
	var b := TouchScreenButton.new()
	b.name = "Tombol_" + nama
	b.texture_normal = load("res://ui/tombol_%s.png" % nama)
	b.texture_pressed = load("res://ui/tombol_%s_tekan.png" % nama)
	b.action = aksi
	b.visibility_mode = TouchScreenButton.VISIBILITY_TOUCHSCREEN_ONLY
	b.position = pos
	b.scale = Vector2(ukuran, ukuran)
	var bentuk := CircleShape2D.new()             # area sentuh sedikit lebih lebar dari gambar
	bentuk.radius = 24.0
	b.shape = bentuk
	b.shape_centered = true
	b.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(b)
	return b


func _process(_delta: float) -> void:
	var aktif := dialog != null and dialog.aktif
	_kiri.visible = not aktif
	_kanan.visible = not aktif
	_bicara.visible = not aktif and dialog != null and dialog.dekat()


func _input(event: InputEvent) -> void:
	if dialog == null or not dialog.aktif:
		return
	var t := event as InputEventScreenTouch
	if t and t.pressed:
		dialog.tekan()
		get_viewport().set_input_as_handled()
