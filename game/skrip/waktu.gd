## Jam malam dan cuaca sebagai keadaan game. Jam (Status.menit) berjalan saat pemain bebas bergerak, berhenti saat
## dialog, menu, jeda, atau pindah lokasi. Derasnya hujan dan terangnya langit menjelang subuh mengikuti jadwal di
## cerita/cerita.json ("waktu"), kecuali cerita memaksa cuaca tertentu (Status.hujan_paksa, efek "hujan").
## Yang diatur: intensitas garis hujan, volume suara hujan, banyak cipratan/riak, cahaya sekitar dan langit (fajar).
## Juga menampilkan jam dan uang kecil di pojok kanan atas.
class_name Waktu
extends CanvasLayer

const FONT := preload("res://font/PressStart2P-Regular.ttf")
## Tambahan cahaya sekitar saat fajar penuh (cahaya malam = (0,30, 0,35, 0,56), lihat shader/cahaya.gdshaderinc).
const CAHAYA_FAJAR := Vector3(0.38, 0.30, 0.10)

@export var dialog: Dialog
## Seberapa cepat cuaca menyusul sasaran (per detik). Hujan tidak langsung berhenti saat jadwal berubah.
@export var kehalusan := 0.35
@export var tampil_jam := true

## Hujan saat ini (0..1) dan sasaran dari jadwal/cerita.
var hujan := -1.0
var terang := 0.0
var jalan := true                        # diatur Menu (berhenti di menu utama dan saat jeda)

var _label: Label
var _hujan_lalu := -2.0
var _terang_lalu := -1.0
var _jeda_label := 0.0


func _ready() -> void:
	layer = 4
	var font := FONT.duplicate() as FontFile
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	font.hinting = TextServer.HINTING_NONE
	_label = Label.new()
	_label.add_theme_font_override("font", font)
	_label.add_theme_font_size_override("font_size", 8)
	_label.add_theme_color_override("font_color", Color(0.96, 0.92, 0.8))
	_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_label.add_theme_constant_override("shadow_offset_x", 1)
	_label.add_theme_constant_override("shadow_offset_y", 1)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(_label)
	_tata_letak()
	get_viewport().size_changed.connect(_tata_letak)


func _tata_letak() -> void:
	var w := get_viewport().get_visible_rect().size.x
	_label.position = Vector2(w - 190, 6)             # kanannya menyisakan tempat tombol jeda (44 px)
	_label.size = Vector2(130, 10)


func _berjalan() -> bool:
	if not jalan or get_tree().paused:
		return false
	if dialog and dialog.aktif:
		return false
	var lok := get_parent().get_node_or_null("Lokasi") as Lokasi
	return not (lok and lok.sedang_pindah)


func _process(delta: float) -> void:
	var w := Cerita.waktu()
	if _berjalan():
		var selesai := float(w.get("selesai", 29.5)) * 60.0
		Status.menit = minf(Status.menit + delta * float(w.get("menit_per_detik", 0.5)), selesai)
	_cek_selesai(w)
	var jam := Status.jam()
	var sasaran := Status.hujan_paksa if Status.hujan_paksa >= 0.0 else Cerita.jadwal(w.get("hujan", []), jam, 1.0)
	if hujan < 0.0:
		hujan = sasaran                          # awal permainan / muat: langsung
	else:
		hujan = move_toward(hujan, sasaran, delta * kehalusan * 0.25)
	terang = Cerita.jadwal(w.get("terang", []), jam, 0.0)
	_terapkan()
	_jeda_label -= delta
	if _jeda_label <= 0.0:
		_jeda_label = 0.25
		_label.visible = tampil_jam and jalan
		_label.text = "%s  %s" % [Status.jam_teks(), Status.rupiah(Status.uang)]


## Jam mencapai akhir malam (waktu.selesai): sekali saja, tampilkan narasi penutup (waktu.akhir di cerita.json).
## Sesudahnya jam berhenti di subuh dan pemain tetap bebas berjalan.
func _cek_selesai(w: Dictionary) -> void:
	if Status.flag.get("malam_selesai", false) or Status.menit < float(w.get("selesai", 29.5)) * 60.0:
		return
	if dialog == null or dialog.aktif or not _berjalan():
		return
	var pemain := get_parent().get_node_or_null("Pemain") as Pemain
	if pemain == null or not pemain.bisa_gerak:
		return
	Status.flag["malam_selesai"] = true
	dialog.narasi(w.get("akhir", []))


## Kirim keadaan ke hujan, suara, percikan, dan shader (hanya bila berubah cukup banyak).
func _terapkan() -> void:
	var akar := get_parent()
	if absf(hujan - _hujan_lalu) > 0.004:
		_hujan_lalu = hujan
		var h := akar.get_node_or_null("Hujan")
		if h:
			h.set("intensitas", hujan)
		var sh := akar.get_node_or_null("SuaraHujan") as AudioStreamPlayer
		if sh:
			sh.volume_db = -3.0 + linear_to_db(maxf(0.04, 0.35 + 0.65 * hujan)) if hujan > 0.01 else -60.0
		var p := akar.get_node_or_null("Dunia/Percikan")
		if p and p.has_method("atur_kepadatan"):
			p.atur_kepadatan(hujan)
	if absf(terang - _terang_lalu) > 0.002:
		_terang_lalu = terang
		var c := CAHAYA_FAJAR * terang
		RenderingServer.global_shader_parameter_set("suasana", Vector4(c.x, c.y, c.z, terang))


## Lokasi baru dipasang: percikan baru perlu diberi kepadatan lagi.
func segarkan() -> void:
	_hujan_lalu = -2.0
	_terang_lalu = -1.0


## Uji/debug: majukan jam (menit).
func majukan(menit: float) -> void:
	Status.menit += menit
	hujan = -1.0
