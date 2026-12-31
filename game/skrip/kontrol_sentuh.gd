## Tombol layar sentuh untuk HP: kiri, kanan, bicara, dan jeda. Hanya tampil di perangkat layar sentuh.
## Saat dialog terbuka, tombol disembunyikan dan ketukan di mana saja melanjutkan dialog (atau memilih jawaban).
class_name KontrolSentuh
extends CanvasLayer

@export var dialog: Dialog
@export var ukuran := 1.6              # tombol 40x40 texel digambar 1,6x (64x64 piksel layar dasar 640x360)
@export var tepi := 14.0
## Tombol jeda di pojok kanan atas (piksel layar dasar): 44 = sekitar 8 mm di HP 720p.
const UKURAN_JEDA := 44.0

var _kiri: TouchScreenButton
var _kanan: TouchScreenButton
var _bicara: TouchScreenButton
var _jeda: TouchScreenButton


func _ready() -> void:
	layer = 6
	_kiri = _tombol("kiri", "kiri")
	_kanan = _tombol("kanan", "kanan")
	_bicara = _tombol("bicara", "bicara")
	_jeda = _tombol("jeda", "jeda")
	_jeda.scale = Vector2(UKURAN_JEDA, UKURAN_JEDA) / 40.0
	_tata_letak()
	get_viewport().size_changed.connect(_tata_letak)


## Kiri/kanan di pojok kiri bawah, bicara di pojok kanan bawah layar yang sebenarnya.
func _tata_letak() -> void:
	var layar := get_viewport().get_visible_rect().size
	var s := 40.0 * ukuran
	_kiri.position = Vector2(tepi, layar.y - s - tepi)
	_kanan.position = Vector2(tepi * 2.0 + s, layar.y - s - tepi)
	_bicara.position = Vector2(layar.x - s - tepi, layar.y - s - tepi)
	_jeda.position = Vector2(layar.x - UKURAN_JEDA - 6.0, 4.0)


func _tombol(nama: String, aksi: StringName) -> TouchScreenButton:
	var b := TouchScreenButton.new()
	b.name = "Tombol_" + nama
	b.texture_normal = load("res://ui/tombol_%s.png" % nama)
	b.texture_pressed = load("res://ui/tombol_%s_tekan.png" % nama)
	b.action = aksi
	b.visibility_mode = TouchScreenButton.VISIBILITY_TOUCHSCREEN_ONLY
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
	_jeda.visible = not aktif
	_bicara.visible = not aktif and dialog != null and dialog.dekat()


func _input(event: InputEvent) -> void:
	if dialog == null or not dialog.aktif:
		return
	var t := event as InputEventScreenTouch
	if t:
		dialog.ketuk(t.position, t.pressed)
		get_viewport().set_input_as_handled()
