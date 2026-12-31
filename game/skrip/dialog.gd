## Interaksi berbasis data. Ikon gelembung muncul di atas titik Interaktif terdekat saat pemain dekat; tekan
## E/Enter/Spasi (atau tombol bicara di HP) untuk mulai. Isi percakapan, pilihan jawaban, efek ke Status, dan pindah
## lokasi dibaca dari cerita/cerita.json (lihat skrip/cerita.gd). Teks diketik huruf demi huruf dengan bunyi blip.
## Pilihan jawaban: atas/bawah (W/S, panah) lalu bicara, atau ketuk pilihannya di layar sentuh.
class_name Dialog
extends CanvasLayer

signal selesai(id: String)
signal minta_pindah(lokasi: String, titik: String)

const FONT := preload("res://font/PressStart2P-Regular.ttf")
const MAKS_PILIHAN := 3

@export var pemain: Pemain
@export var potret_pemain: Texture2D = preload("res://ui/potret_mc.png")
@export var huruf_per_detik := 38.0
@export var suara_blip: AudioStream = preload("res://suara/blip.ogg")
@export var suara_buka: AudioStream = preload("res://suara/dialog_buka.ogg")

var aktif := false
## Baris ke berapa di simpul yang sedang tampil.
var _i := 0
var _tampil := 0.0
var _t := 0.0
var _sasaran: Interaktif               # titik terdekat (ikon)
var _lawan: Interaktif                 # yang sedang diajak bicara
var _simpul: Dictionary = {}
var _baris: Array = []
var _pilihan: Array = []               # pilihan yang tampil: [{teks, syarat, efek, ke, boleh}]
var _pilih := -1                       # >= 0: sedang memilih, indeks pilihan
var _pindah: Dictionary = {}

var _ikon: TextureRect
var _ikon_tex: Array[Texture2D] = []
var _petunjuk: Label
var _kotak: NinePatchRect
var _potret: TextureRect
var _nama: Label
var _teks: Label
var _lanjut: Label
var _opsi: Array[Label] = []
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
	add_child(_petunjuk)

	_kotak = NinePatchRect.new()
	_kotak.texture = load("res://ui/kotak_dialog.png")
	for s in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		_kotak.set_patch_margin(s, 6)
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
	for k in MAKS_PILIHAN:
		var o := _label(font, Color(0.94, 0.92, 0.86))
		o.position = Vector2(84, 28 + k * 14)
		o.size = Vector2(510, 12)
		_kotak.add_child(o)
		_opsi.append(o)
	_lanjut = _label(font, Color(1, 0.95, 0.8))
	_lanjut.text = "v"
	_lanjut.position = Vector2(590, 66)
	_kotak.add_child(_lanjut)
	_kotak.visible = false
	_tata_letak()
	get_viewport().size_changed.connect(_tata_letak)
	_bunyi = AudioStreamPlayer.new()
	_bunyi.volume_db = -8.0
	_bunyi.bus = &"Master"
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


# ------------------------------------------------------------------ mencari titik terdekat
## Ada titik interaksi dalam jangkauan pemain.
func dekat() -> bool:
	return _sasaran != null


func _cari_sasaran() -> Interaktif:
	if pemain == null or not pemain.is_inside_tree():
		return null
	var px := pemain.global_position.x
	var terbaik: Interaktif = null
	var jarak_terbaik := INF
	for n in get_tree().get_nodes_in_group("interaktif"):
		var it := n as Interaktif
		if it == null or not it.is_visible_in_tree() or it.id == "":
			continue
		var d := absf(it.global_position.x - px)
		if d < it.jarak and d < jarak_terbaik and Cerita.ada(it.id):
			terbaik = it
			jarak_terbaik = d
	return terbaik


func _process(delta: float) -> void:
	_t += delta
	_sasaran = null if aktif else _cari_sasaran()
	_atur_ikon()
	if not aktif or _pilih >= 0 or _baris.is_empty():
		_lanjut.visible = false
		return
	var teks := _teks_baris()
	var sebelum := int(_tampil)
	_tampil = minf(_tampil + delta * huruf_per_detik, teks.length())
	_teks.visible_characters = int(_tampil)
	if int(_tampil) != sebelum and int(_tampil) % 2 == 0 and teks[int(_tampil) - 1] != " ":
		_bunyi.stream = suara_blip
		_bunyi.pitch_scale = {"npc": 1.15, "pemain": 0.9}.get(String(_baris[_i][0]), 1.0)
		_bunyi.play()
	_lanjut.visible = _tampil >= teks.length() and fmod(_t, 0.8) < 0.5


func _atur_ikon() -> void:
	var cam := get_viewport().get_camera_3d()
	var tampak := _sasaran != null and cam != null and pemain.bisa_gerak
	_ikon.visible = tampak
	_petunjuk.visible = tampak
	if not tampak:
		return
	var p := cam.unproject_position(_sasaran.global_position + Vector3(0, _sasaran.tinggi_ikon, 0))
	var naik := roundf(sin(_t * 4.0) * 1.5)
	_ikon.texture = _ikon_tex[int(_t * 3.0) % 2]
	_ikon.position = Vector2(roundf(p.x - 9), roundf(p.y - 16 + naik))
	var lbl := _sasaran.label()
	if lbl == "":
		lbl = "" if DisplayServer.is_touchscreen_available() else "E"
	_petunjuk.text = lbl
	_petunjuk.position = _ikon.position + Vector2(roundf(9 - lbl.length() * 4.0), -11)


# ------------------------------------------------------------------ masukan
func _unhandled_input(event: InputEvent) -> void:
	if aktif and _pilih >= 0:
		if event.is_action_pressed("atas") or event.is_action_pressed("kiri"):
			_geser_pilihan(-1)
			get_viewport().set_input_as_handled()
			return
		if event.is_action_pressed("bawah") or event.is_action_pressed("kanan"):
			_geser_pilihan(1)
			get_viewport().set_input_as_handled()
			return
	if event.is_action_pressed("bicara"):
		tekan()
		get_viewport().set_input_as_handled()


## Sama dengan menekan tombol bicara (dipakai juga oleh skrip demo dan uji).
func tekan() -> void:
	if not aktif:
		if _sasaran == null:
			_sasaran = _cari_sasaran()
		if _sasaran != null and pemain.bisa_gerak:
			_buka(_sasaran)
		return
	if _pilih >= 0:
		_ambil_pilihan(_pilih)
		return
	if _baris.is_empty():
		_akhir_simpul()
		return
	if _tampil < _teks_baris().length():
		_tampil = _teks_baris().length()            # tampilkan seluruh baris dulu
		return
	_i += 1
	if _i >= _baris.size():
		_akhir_simpul()
	else:
		_baris_baru()


## Ketukan layar sentuh saat dialog terbuka (posisi dalam koordinat viewport).
func ketuk(pos: Vector2) -> void:
	if _pilih >= 0:
		var lokal := pos - _kotak.position
		for k in _pilihan.size():
			var r := Rect2(_opsi[k].position - Vector2(4, 3), Vector2(_kotak.size.x - 90, 14))
			if r.has_point(lokal):
				if _pilihan[k].boleh:
					_pilih = k
					_ambil_pilihan(k)
				return
		return
	tekan()


# ------------------------------------------------------------------ alur percakapan
func _buka(it: Interaktif) -> void:
	aktif = true
	_lawan = it
	pemain.bisa_gerak = false
	it.mulai_bicara(pemain)
	if it.jenis() != "pintu":
		_kotak.visible = true
		_bunyi.stream = suara_buka
		_bunyi.pitch_scale = 1.0
		_bunyi.play()
	_masuk(Cerita.simpul_awal(it.id))


func _masuk(nama: String) -> void:
	_simpul = Cerita.simpul(_lawan.id, nama) if nama != "" else {}
	if _simpul.is_empty():
		_tutup()
		return
	Status.terapkan(_simpul.get("efek", {}))
	_pindah = _simpul.get("pindah", {})
	_baris = _simpul.get("baris", [])
	_i = 0
	_pilih = -1
	if _baris.is_empty():
		_akhir_simpul()
	else:
		_baris_baru()


func _teks_baris() -> String:
	return Status.isi_teks(String(_baris[_i][1]))


func _baris_baru() -> void:
	_sembunyikan_pilihan()
	var siapa := String(_baris[_i][0])
	var info := Cerita.interaksi(_lawan.id)
	match siapa:
		"pemain":
			_potret.texture = potret_pemain
			_nama.text = "Kamu"
		"narasi":
			_potret.texture = null
			_nama.text = ""
		_:
			var id_lain := _lawan.id if siapa == "npc" else siapa
			var info_lain := info if siapa == "npc" else Cerita.interaksi(siapa)
			_potret.texture = _cari_potret(id_lain, info_lain)
			_nama.text = String(info_lain.get("nama", ""))
	var kiri := 84.0 if _potret.texture else 14.0
	_potret.visible = _potret.texture != null
	_nama.position.x = kiri
	_teks.position.x = kiri
	_teks.size.x = 594.0 - kiri
	_teks.text = _teks_baris()
	_teks.visible = true
	_tampil = 0.0
	_teks.visible_characters = 0


func _cari_potret(id: String, info: Dictionary) -> Texture2D:
	var p := String(info.get("potret", id))
	if p == "":
		return null
	var jalur := "res://ui/potret_%s.png" % p
	return load(jalur) if ResourceLoader.exists(jalur) else null


## Semua baris simpul sudah tampil: pilihan, pindah lokasi, simpul berikutnya, atau tutup.
func _akhir_simpul() -> void:
	var p: Array = _simpul.get("pilihan", [])
	if not p.is_empty():
		_tampilkan_pilihan(p)
		return
	if not _pindah.is_empty():
		var tujuan := _pindah
		_tutup()
		minta_pindah.emit(String(tujuan.get("lokasi", "")), String(tujuan.get("titik", "")))
		return
	var ke := String(_simpul.get("ke", ""))
	if ke != "":
		_masuk(ke)
	else:
		_tutup()


func _tampilkan_pilihan(p: Array) -> void:
	_pilihan = []
	for k in mini(p.size(), MAKS_PILIHAN):
		var o: Dictionary = p[k].duplicate()
		o["boleh"] = Status.penuhi(o.get("syarat", {}))
		_pilihan.append(o)
	_teks.visible = false
	_lanjut.visible = false
	_pilih = -1
	for k in _pilihan.size():
		if _pilihan[k].boleh:
			_pilih = k
			break
	if _pilih < 0:                             # tidak ada yang boleh dipilih (seharusnya tidak terjadi)
		_tutup()
		return
	_gambar_pilihan()


func _gambar_pilihan() -> void:
	for k in MAKS_PILIHAN:
		var o := _opsi[k]
		o.visible = k < _pilihan.size()
		if not o.visible:
			continue
		var p: Dictionary = _pilihan[k]
		o.position.x = _teks.position.x
		o.text = ("> " if k == _pilih else "  ") + Status.isi_teks(String(p.teks))
		var warna := Color(1.0, 0.86, 0.5) if k == _pilih else Color(0.94, 0.92, 0.86)
		if not p.boleh:
			warna = Color(0.5, 0.5, 0.55)
		o.add_theme_color_override("font_color", warna)


func _geser_pilihan(arah: int) -> void:
	var n := _pilihan.size()
	for langkah in range(1, n + 1):
		var k := posmod(_pilih + arah * langkah, n)
		if _pilihan[k].boleh:
			_pilih = k
			break
	_bunyi.stream = suara_blip
	_bunyi.pitch_scale = 1.3
	_bunyi.play()
	_gambar_pilihan()


func _ambil_pilihan(k: int) -> void:
	var p: Dictionary = _pilihan[k]
	if not p.boleh:
		return
	_sembunyikan_pilihan()
	Status.terapkan(p.get("efek", {}))
	var tujuan: Dictionary = p.get("pindah", {})
	if not tujuan.is_empty():
		_tutup()
		minta_pindah.emit(String(tujuan.get("lokasi", "")), String(tujuan.get("titik", "")))
		return
	_masuk(String(p.get("ke", "")))


func _sembunyikan_pilihan() -> void:
	_pilih = -1
	for o in _opsi:
		o.visible = false


func _tutup() -> void:
	aktif = false
	_kotak.visible = false
	_sembunyikan_pilihan()
	_baris = []
	_simpul = {}
	pemain.bisa_gerak = true
	if _lawan:
		var id := _lawan.id
		Status.flag["bicara_" + id] = true
		_lawan.selesai_bicara()
		_lawan = null
		selesai.emit(id)
