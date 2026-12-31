## Interaksi bicara: ikon gelembung muncul di atas NPC saat pemain dekat, tekan E/Enter/Spasi
## untuk membuka kotak dialog dengan potret, nama, dan teks yang diketik huruf demi huruf.
class_name Dialog
extends CanvasLayer

const FONT := preload("res://font/PressStart2P-Regular.ttf")

@export var pemain: Pemain
## Node sprite NPC yang diajak bicara.
@export var npc: Node3D
@export var nama_npc := "Bu Sari"
@export var animasi_bicara := "bu_sari_diam"
@export var potret_npc: Texture2D = preload("res://ui/potret_bu_sari.png")
@export var potret_pemain: Texture2D = preload("res://ui/potret_mc.png")
@export var jarak := 60.0
@export var tinggi_ikon := 104.0
@export var huruf_per_detik := 38.0
@export var suara_blip: AudioStream = preload("res://suara/blip.ogg")
@export var suara_buka: AudioStream = preload("res://suara/dialog_buka.ogg")
## Baris dialog: [pembicara ("npc" atau "pemain"), teks].
@export var baris: Array = [
	["npc", "Eh, Mas. Hujannya dari sore nggak berhenti-berhenti."],
	["pemain", "Iya, Bu. Numpang neduh sebentar, ya."],
	["npc", "Monggo. Teh anget tiga ribu, pulsa juga ada."],
	["pemain", "Teh anget satu, Bu."],
	["npc", "Siap. Tapi bon yang kemarin jangan lupa, lho."],
]

var aktif := false
var _i := 0
var _tampil := 0.0
var _animasi_asal := ""
var _t := 0.0

var _ikon: TextureRect
var _ikon_tex: Array[Texture2D] = []
var _petunjuk: Label
var _kotak: NinePatchRect
var _potret: TextureRect
var _nama: Label
var _teks: Label
var _lanjut: Label
var _bunyi: AudioStreamPlayer


func _ready() -> void:
	layer = 5
	var font := FONT.duplicate() as FontFile
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	font.hinting = TextServer.HINTING_NONE
	font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	_ikon_tex = [load("res://ui/ikon_bicara_0.png"), load("res://ui/ikon_bicara_1.png")]
	_ikon = TextureRect.new()
	_ikon.texture = _ikon_tex[0]
	_ikon.size = Vector2(18, 16)
	add_child(_ikon)
	_petunjuk = _label(font, Color(1, 0.95, 0.8))
	_petunjuk.text = "" if DisplayServer.is_touchscreen_available() else "E"
	add_child(_petunjuk)

	_kotak = NinePatchRect.new()
	_kotak.texture = load("res://ui/kotak_dialog.png")
	for s in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		_kotak.set_patch_margin(s, 6)
	_kotak.position = Vector2(16, 270)
	_kotak.size = Vector2(608, 82)
	add_child(_kotak)
	_potret = TextureRect.new()
	_potret.position = Vector2(10, 9)
	_potret.size = Vector2(64, 64)
	_potret.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_potret.stretch_mode = TextureRect.STRETCH_SCALE
	_potret.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_kotak.add_child(_potret)
	_nama = _label(font, Color(1.0, 0.82, 0.42))
	_nama.position = Vector2(84, 11)
	_kotak.add_child(_nama)
	_teks = _label(font, Color(0.94, 0.92, 0.86))
	_teks.position = Vector2(84, 28)
	_teks.size = Vector2(510, 44)
	_teks.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_teks.add_theme_constant_override("line_spacing", 4)
	_kotak.add_child(_teks)
	_lanjut = _label(font, Color(1, 0.95, 0.8))
	_lanjut.text = "v"
	_lanjut.position = Vector2(590, 66)
	_kotak.add_child(_lanjut)
	_kotak.visible = false
	_tata_letak()
	get_viewport().size_changed.connect(_tata_letak)
	_bunyi = AudioStreamPlayer.new()
	_bunyi.volume_db = -8.0
	add_child(_bunyi)


## Kotak dialog 608 piksel di tengah bawah layar, apa pun lebar layarnya.
func _tata_letak() -> void:
	var ukuran := get_viewport().get_visible_rect().size
	_kotak.position = Vector2(roundf((ukuran.x - _kotak.size.x) / 2.0), ukuran.y - 90.0)


func _label(font: Font, warna: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", 8)
	l.add_theme_color_override("font_color", warna)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	return l


func dekat() -> bool:
	return pemain != null and npc != null and absf(pemain.global_position.x - npc.global_position.x) < jarak


func _process(delta: float) -> void:
	_t += delta
	_atur_ikon()
	if not aktif:
		return
	var teks: String = baris[_i][1]
	var sebelum := int(_tampil)
	_tampil = minf(_tampil + delta * huruf_per_detik, teks.length())
	_teks.visible_characters = int(_tampil)
	if int(_tampil) != sebelum and int(_tampil) % 2 == 0 and teks[int(_tampil) - 1] != " ":
		_bunyi.stream = suara_blip
		_bunyi.pitch_scale = 1.15 if baris[_i][0] == "npc" else 0.9
		_bunyi.play()
	_lanjut.visible = _tampil >= teks.length() and fmod(_t, 0.8) < 0.5


func _atur_ikon() -> void:
	var cam := get_viewport().get_camera_3d()
	var tampak := dekat() and not aktif and cam != null
	_ikon.visible = tampak
	_petunjuk.visible = tampak
	if not tampak:
		return
	var p := cam.unproject_position(npc.global_position + Vector3(0, tinggi_ikon, 0))
	var naik := roundf(sin(_t * 4.0) * 1.5)
	_ikon.texture = _ikon_tex[int(_t * 3.0) % 2]
	_ikon.position = Vector2(roundf(p.x - 9), roundf(p.y - 16 + naik))
	_petunjuk.position = _ikon.position + Vector2(5, -11)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("bicara"):
		tekan()
		get_viewport().set_input_as_handled()


## Sama dengan menekan tombol bicara (dipakai juga oleh skrip demo).
func tekan() -> void:
	if not aktif:
		if dekat():
			_buka()
		return
	var teks: String = baris[_i][1]
	if _tampil < teks.length():
		_tampil = teks.length()                 # tampilkan seluruh baris dulu
		return
	_i += 1
	if _i >= baris.size():
		_tutup()
	else:
		_baris_baru()


func _buka() -> void:
	aktif = true
	_i = 0
	pemain.bisa_gerak = false
	var sp := npc as SpriteAnim
	if sp:
		_animasi_asal = sp.animasi
		sp.animasi = animasi_bicara
	_kotak.visible = true
	_bunyi.stream = suara_buka
	_bunyi.pitch_scale = 1.0
	_bunyi.play()
	_baris_baru()


func _baris_baru() -> void:
	var siapa: String = baris[_i][0]
	_potret.texture = potret_npc if siapa == "npc" else potret_pemain
	_nama.text = nama_npc if siapa == "npc" else "Kamu"
	_teks.text = baris[_i][1]
	_tampil = 0.0
	_teks.visible_characters = 0


func _tutup() -> void:
	aktif = false
	_kotak.visible = false
	pemain.bisa_gerak = true
	var sp := npc as SpriteAnim
	if sp and _animasi_asal != "":
		sp.animasi = _animasi_asal
