## Interaksi berbasis data. Ikon gelembung muncul di atas titik Interaktif terdekat saat pemain dekat; tekan
## E/Enter/Spasi (atau tombol bicara di HP) untuk mulai. Isi percakapan, pilihan jawaban, efek ke Status, dan pindah
## lokasi dibaca dari cerita/cerita.json (lihat skrip/cerita.gd). Teks diketik huruf demi huruf dengan bunyi blip.
## Pilihan jawaban tampil sebagai tombol besar di atas kotak dialog, rata kanan: atas/bawah (W/S, panah) lalu bicara,
## atau sentuh pilihannya (menyala saat disentuh, baru dipilih saat jari diangkat di tombol yang sama).
##
## Sasaran bicara: hanya titik yang dekat di x DAN di kedalaman (z). NPC jauh di belakang (gang samping, teras) tidak
## bisa diajak bicara walau sejajar di layar. Bila beberapa dekat, yang di depan arah hadap pemain lalu yang terdekat
## dipilih, dan namanya tampil di atas ikon supaya jelas siapa yang akan diajak bicara.
class_name Dialog
extends CanvasLayer

signal selesai(id: String)
signal minta_pindah(lokasi: String, titik: String)

const FONT := preload("res://font/PressStart2P-Regular.ttf")
const MAKS_PILIHAN := 3
## Selisih kedalaman (z) paling jauh antara pemain dan titik interaksi (unit dunia). Bu Sari di balik meja warung
## (z 128) masih terjangkau; anak di gang samping (z 300) dan warga di teras rumah (z 176) tidak.
const JANGKAUAN_Z := 150.0
## Sasaran di belakang punggung pemain dianggap sejauh ini lebih jauh.
const DENDA_BELAKANG := 24.0
## Sasaran yang sedang ditandai tetap dipilih kecuali ada yang lebih dekat sejauh ini (ikon tidak loncat-loncat).
const LENGKET := 10.0
## Penanda pintu ke lokasi lain selalu tampil: di atas pintunya bila terlihat, menempel di tepi layar bila di luar.
const TEPI_PENANDA := 4.0
## Tombol pilihan (piksel layar dasar 640x360): besar supaya mudah disentuh di HP.
const LEBAR_OPSI := 300.0
const TINGGI_OPSI := 30.0
const JEDA_OPSI := 6.0
## Sentuhan diabaikan sesaat setelah pilihan muncul, supaya ketukan yang melanjutkan baris tidak ikut memilih.
const TAHAN_OPSI := 0.25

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
var _opsi: Array[NinePatchRect] = []
var _opsi_teks: Array[Label] = []
var _tekan_opsi := -1                 # pilihan yang sedang disentuh (dipilih saat jari diangkat di atasnya)
var _opsi_sejak := 0.0
var _bunyi: AudioStreamPlayer
var _font: FontFile
var _penanda: Array[NinePatchRect] = []


func _ready() -> void:
	layer = 5
	var font := FONT.duplicate() as FontFile
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	font.hinting = TextServer.HINTING_NONE
	font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	_font = font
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
		var o := NinePatchRect.new()
		o.texture = _kotak.texture
		for sisi in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
			o.set_patch_margin(sisi, 6)
		o.size = Vector2(LEBAR_OPSI, TINGGI_OPSI)
		o.visible = false
		add_child(o)
		var l := _label(font, Color(0.94, 0.92, 0.86))
		l.position = Vector2(10, 0)
		l.size = Vector2(LEBAR_OPSI - 20, TINGGI_OPSI)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		o.add_child(l)
		_opsi.append(o)
		_opsi_teks.append(l)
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
	if _pilih >= 0:
		_gambar_pilihan()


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


## Skor jarak sebuah titik dari pemain (INF = di luar jangkauan). Makin kecil makin diutamakan.
func skor(it: Interaktif) -> float:
	if it == null or not it.is_inside_tree() or not it.is_visible_in_tree() or it.id == "":
		return INF
	var dx := it.global_position.x - pemain.global_position.x
	var dz := absf(it.global_position.z - pemain.global_position.z)
	if absf(dx) >= it.jarak or dz > JANGKAUAN_Z or not Cerita.ada(it.id):
		return INF
	var s := absf(dx) + dz * 0.1
	if dx * pemain.arah < -4.0:
		s += DENDA_BELAKANG
	return s


func _cari_sasaran() -> Interaktif:
	if pemain == null or not pemain.is_inside_tree():
		return null
	var terbaik: Interaktif = null
	var skor_terbaik := INF
	for n in get_tree().get_nodes_in_group("interaktif"):
		var it := n as Interaktif
		var sk := skor(it)
		if sk < skor_terbaik:
			terbaik = it
			skor_terbaik = sk
	# sasaran lama hanya dipertahankan selama ia sendiri masih dalam jangkauan (skor INF = di luar jangkauan)
	var lama := _sasaran if is_instance_valid(_sasaran) else null
	if lama != null and lama != terbaik:
		var skor_lama := skor(lama)
		if skor_lama < INF and skor_lama <= skor_terbaik + LENGKET:
			return lama
	return terbaik


func _process(delta: float) -> void:
	_t += delta
	if aktif:
		_sasaran = null
	else:
		_sasaran = _cari_sasaran()
	_atur_ikon()
	_atur_penanda()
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
		lbl = String(Cerita.interaksi(_sasaran.id).get("nama", ""))
		if not DisplayServer.is_touchscreen_available():
			lbl = "E " + lbl if lbl != "" else "E"
	_petunjuk.text = lbl
	var lebar_layar := get_viewport().get_visible_rect().size.x
	var lx := clampf(_ikon.position.x + roundf(9 - lbl.length() * 4.0), 2.0, lebar_layar - lbl.length() * 8.0 - 2.0)
	_petunjuk.position = Vector2(lx, _ikon.position.y - 11)


## Penanda setiap pintu di lokasi aktif. Pintu yang sedang ditandai ikon bicara memakai label ikon itu.
func _atur_penanda() -> void:
	var cam := get_viewport().get_camera_3d()
	var tampak := cam != null and pemain != null and pemain.bisa_gerak and not aktif
	var k := 0
	if tampak:
		var layar := get_viewport().get_visible_rect().size
		for n in get_tree().get_nodes_in_group("interaktif"):
			var it := n as Interaktif
			if it == null or not it.is_inside_tree() or it.jenis() != "pintu" or it == _sasaran:
				continue
			var lbl := it.label()
			if lbl == "":
				continue
			if k >= _penanda.size():
				_penanda.append(_buat_penanda())
			var pn := _penanda[k]
			k += 1
			var l := pn.get_child(0) as Label
			l.text = lbl
			pn.size = Vector2(lbl.length() * 8.0 + 12.0, 18.0)
			var titik := it.global_position + Vector3(0, it.tinggi_ikon, 0)
			var p := cam.unproject_position(titik)
			var di_depan := not cam.is_position_behind(titik)
			var geser := roundf(sin(_t * 4.0) * 2.0)
			var x := p.x - pn.size.x / 2.0
			var keluar := not di_depan or x < TEPI_PENANDA or x + pn.size.x > layar.x - TEPI_PENANDA
			if keluar:                               # menempel di tepi, bergoyang ke arah pintunya
				var kanan := it.global_position.x > pemain.global_position.x
				x = layar.x - pn.size.x - TEPI_PENANDA - 2.0 + geser if kanan else TEPI_PENANDA + 2.0 - geser
				p.y = layar.y * 0.42
			else:
				p.y -= 22.0 - geser * 0.5
			pn.position = Vector2(roundf(x), roundf(clampf(p.y, 22.0, layar.y - 120.0)))
			pn.visible = true
	for j in range(k, _penanda.size()):
		_penanda[j].visible = false


func _buat_penanda() -> NinePatchRect:
	var pn := NinePatchRect.new()
	pn.texture = _kotak.texture
	for sisi in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		pn.set_patch_margin(sisi, 6)
	pn.self_modulate = Color(1, 1, 1, 0.85)
	pn.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var l := _label(_font, Color(1.0, 0.86, 0.5))
	l.position = Vector2(6, 5)
	pn.add_child(l)
	add_child(pn)
	move_child(pn, 0)
	return pn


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


## Sentuhan layar saat dialog terbuka (posisi dalam koordinat viewport). turun = jari menyentuh, false = diangkat.
## Saat memilih jawaban: sentuh menyalakan pilihan, mengangkat jari di pilihan yang sama memilihnya; sentuhan di
## luar tombol pilihan tidak berbuat apa-apa. Di luar itu, sentuhan di mana saja melanjutkan dialog.
func ketuk(pos: Vector2, turun := true) -> void:
	if _pilih < 0:
		if turun:
			tekan()
		return
	var k := opsi_di(pos)
	if turun:
		_tekan_opsi = -1
		if k >= 0 and _pilihan[k].boleh and _t - _opsi_sejak >= TAHAN_OPSI:
			_tekan_opsi = k
			if _pilih != k:
				_pilih = k
				_gambar_pilihan()
		return
	var tekan_k := _tekan_opsi
	_tekan_opsi = -1
	if tekan_k >= 0 and k == tekan_k:
		_ambil_pilihan(k)
	else:
		_gambar_pilihan()


## Indeks tombol pilihan di posisi layar itu (-1 = tidak ada). Area sentuh sedikit lebih besar dari gambarnya.
func opsi_di(pos: Vector2) -> int:
	for k in _pilihan.size():
		var o := _opsi[k]
		if o.visible and Rect2(o.position, o.size).grow_individual(4, JEDA_OPSI / 2.0, 4, JEDA_OPSI / 2.0).has_point(pos):
			return k
	return -1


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


## Narasi tanpa lawan bicara (misalnya penutup malam). baris: [[siapa, teks], ...].
func narasi(baris: Array) -> void:
	if aktif or baris.is_empty():
		return
	aktif = true
	_lawan = null
	pemain.bisa_gerak = false
	_kotak.visible = true
	_bunyi.stream = suara_buka
	_bunyi.pitch_scale = 1.0
	_bunyi.play()
	_simpul = {"baris": baris}
	_pindah = {}
	_baris = baris
	_i = 0
	_pilih = -1
	_baris_baru()


func _masuk(nama: String) -> void:
	_simpul = Cerita.simpul(_lawan.id, nama) if nama != "" and is_instance_valid(_lawan) else {}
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
	var id_lawan := _lawan.id if is_instance_valid(_lawan) else ""
	var info := Cerita.interaksi(id_lawan) if id_lawan != "" else {}
	match siapa:
		"pemain":
			_potret.texture = potret_pemain
			_nama.text = "Kamu"
		"narasi":
			_potret.texture = null
			_nama.text = ""
		_:
			var id_lain := id_lawan if siapa == "npc" else siapa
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
	_teks.visible = not _baris.is_empty()          # kalimat terakhir tetap terbaca di kotak selagi memilih
	_lanjut.visible = false
	_pilih = -1
	_tekan_opsi = -1
	_opsi_sejak = _t
	for k in _pilihan.size():
		if _pilihan[k].boleh:
			_pilih = k
			break
	if _pilih < 0:                             # tidak ada yang boleh dipilih (seharusnya tidak terjadi)
		_tutup()
		return
	_gambar_pilihan()


## Tombol pilihan bertumpuk di atas kotak dialog, rata kanan dengan kotaknya; pilihan terakhir paling bawah.
func _gambar_pilihan() -> void:
	var n := _pilihan.size()
	var x := _kotak.position.x + _kotak.size.x - LEBAR_OPSI
	var y0 := _kotak.position.y - JEDA_OPSI - n * TINGGI_OPSI - (n - 1) * JEDA_OPSI
	for k in MAKS_PILIHAN:
		var o := _opsi[k]
		o.visible = k < n
		if not o.visible:
			continue
		var p: Dictionary = _pilihan[k]
		o.position = Vector2(x, y0 + k * (TINGGI_OPSI + JEDA_OPSI))
		var dipilih := k == _pilih
		_opsi_teks[k].text = ("> " if dipilih else "  ") + Status.isi_teks(String(p.teks))
		var warna := Color(1.0, 0.86, 0.5) if dipilih else Color(0.94, 0.92, 0.86)
		if not p.boleh:
			warna = Color(0.5, 0.5, 0.55)
		_opsi_teks[k].add_theme_color_override("font_color", warna)
		o.self_modulate = Color(1.35, 1.1, 0.75) if dipilih else (Color(0.6, 0.6, 0.65) if not p.boleh else Color.WHITE)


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
	_tekan_opsi = -1
	for o in _opsi:
		o.visible = false


func _tutup() -> void:
	aktif = false
	_kotak.visible = false
	_sembunyikan_pilihan()
	_baris = []
	_simpul = {}
	pemain.bisa_gerak = true
	if is_instance_valid(_lawan):
		var id := _lawan.id
		Status.flag["bicara_" + id] = true
		_lawan.selesai_bicara()
		_lawan = null
		selesai.emit(id)
	_lawan = null


## Tutup dialog yang sedang terbuka tanpa menyelesaikannya: tidak ada efek, flag, atau pindah lokasi.
## Dipakai saat lawan bicaranya akan hilang (lokasi dipasang ulang, kembali ke menu utama).
func batal() -> void:
	if not aktif:
		return
	if is_instance_valid(_lawan):
		_lawan.selesai_bicara()
	_lawan = null
	_sasaran = null
	_pindah = {}
	aktif = false
	_kotak.visible = false
	_sembunyikan_pilihan()
	_baris = []
	_simpul = {}
	pemain.bisa_gerak = true
