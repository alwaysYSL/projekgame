## Mengumpulkan semua node Lampu dan Bayangan ke tekstur data global "lampu_data" setiap frame.
## Berjalan juga di editor (@tool), jadi adegan terlihat terang saat disunting.
##
## Grid lampu (saat main): lantai dunia dibagi sel SEL x SEL (bidang x-z). Setiap sel menyimpan daftar lampu
## dan bayangan diam yang jangkauannya menyentuh sel itu. Shader hanya menghitung lampu di sel piksel tersebut
## (rata-rata 3-4) ditambah lampu yang bergerak (lampu motor, lampu tokoh), bukan semua lampu yang terlihat (sekitar 47).
## Hasilnya sama persis: lampu di luar sel memang tidak menjangkau piksel itu.
## Kedip lampu juga dihitung di CPU sekali per lampu, bukan di setiap piksel.
@tool
class_name Pencahayaan
extends Node

const MAKS := 96
const SEL := 48.0
const LEBAR_INDEKS := 256

## Pakai grid lampu (hanya saat main). Mati = shader memeriksa semua lampu (cara lama, untuk pembanding).
@export var pilah := true
## Uji saja: semua lampu dan bayangan dimatikan (hanya cahaya sekitar), untuk mengukur biaya pencahayaan.
var tanpa_lampu := false

var lampu_aktif := 0                  # lampu yang dihitung shader rata-rata per piksel (perkiraan di sel kamera)
var lampu_total := 0
var bayangan_aktif := 0
var grid_sel := Vector2i.ZERO

var _gambar: Image
var _tekstur: ImageTexture
var _grid_tekstur: ImageTexture
var _indeks_tekstur: ImageTexture
var _lampu: Array[Lampu] = []
var _bayangan: Array[Bayangan] = []
var _diam_lampu := {}                 # Lampu -> posisi saat grid dibuat
var _diam_bayangan := {}
var _grid_siap := false
var _grid_isi := PackedInt32Array()   # per sel: [jumlah lampu, jumlah bayangan]
var _asal := Vector2.ZERO


func _ready() -> void:
	_gambar = Image.create(MAKS, 6, false, Image.FORMAT_RGBAH)   # float 16 bit: GPU Mali membaca 2x lebih cepat dari 32 bit
	_tekstur = ImageTexture.create_from_image(_gambar)
	RenderingServer.global_shader_parameter_set("lampu_data", _tekstur)
	RenderingServer.global_shader_parameter_set("grid_aktif", false)


func _process(_delta: float) -> void:
	if _gambar == null:
		return
	var main := not Engine.is_editor_hint()
	_kumpulkan()
	if main and pilah and not _grid_siap:
		_bangun_grid.call_deferred()
		_grid_siap = true                # cegah dibangun dua kali sebelum deferred berjalan
	var pakai_grid := main and pilah and _grid_tekstur != null

	var t := Time.get_ticks_msec() * 0.01   # sama dengan TIME * 10 di shader (pratinjau Python 10 fps)
	var dinamis := 0
	var berubah := false
	for i in _lampu.size():
		var l := _lampu[i]
		var p := l.global_position
		var py := Vector3(p.x, p.y, -p.z)
		var r := l.jangkauan if l.is_visible_in_tree() else 0.0
		var k := l.energi
		if l.kedip > 0.0:
			k *= 1.0 + l.kedip * (sin(t * 2.3 + py.x) * 0.6 + sin(t * 7.1 + py.z) * 0.4)
		_gambar.set_pixel(i, 0, Color(py.x, py.y, py.z, 1.0 / r if r > 0.0 else 1e4))   # shader memakai 1/jangkauan
		_gambar.set_pixel(i, 1, Color(l.warna.r, l.warna.g, l.warna.b, k))
		if pakai_grid:
			if _diam_lampu.has(l):
				if (_diam_lampu[l] as Vector3).distance_squared_to(p) > 0.25:
					_diam_lampu.erase(l)     # lampu "diam" ternyata bergerak: pindahkan ke daftar dinamis
					berubah = true
			if not _diam_lampu.has(l) and r > 0.0:
				_gambar.set_pixel(dinamis, 2, Color(i, 0, 0, 0))
				dinamis += 1
	var dinamis_b := 0
	for i in _bayangan.size():
		var b := _bayangan[i]
		var p := b.global_position
		var kuat := b.kuat if b.is_visible_in_tree() else 0.0
		_gambar.set_pixel(i, 3, Color(p.x, -p.z, 1.0 / maxf(b.rx, 0.01), 1.0 / maxf(b.rz, 0.01)))
		_gambar.set_pixel(i, 4, Color(kuat, 0, 0, 0))
		if pakai_grid:
			if _diam_bayangan.has(b):
				if (_diam_bayangan[b] as Vector3).distance_squared_to(p) > 0.25:
					_diam_bayangan.erase(b)
					berubah = true
			if not _diam_bayangan.has(b) and kuat > 0.0:
				_gambar.set_pixel(dinamis_b, 5, Color(i, 0, 0, 0))
				dinamis_b += 1
	if berubah:
		_bangun_grid.call_deferred()

	lampu_total = _lampu.size()
	if pakai_grid:
		var n := _di_sel_kamera()
		lampu_aktif = n.x + dinamis
		bayangan_aktif = n.y + dinamis_b
	else:
		lampu_aktif = _lampu.size()
		bayangan_aktif = _bayangan.size()
	_tekstur.update(_gambar)
	if tanpa_lampu:
		pakai_grid = false
	RenderingServer.global_shader_parameter_set("grid_aktif", pakai_grid)
	RenderingServer.global_shader_parameter_set("lampu_jumlah", 0 if tanpa_lampu else _lampu.size())
	RenderingServer.global_shader_parameter_set("bayangan_jumlah", 0 if tanpa_lampu else _bayangan.size())
	RenderingServer.global_shader_parameter_set("lampu_dinamis", dinamis)
	RenderingServer.global_shader_parameter_set("bayangan_dinamis", dinamis_b)


## Daftar node tetap urut seperti di pohon adegan; hanya diperbarui bila jumlahnya berubah.
func _kumpulkan() -> void:
	var gl := get_tree().get_nodes_in_group("lampu")
	var gb := get_tree().get_nodes_in_group("bayangan")
	if gl.size() == _lampu.size() and gb.size() == _bayangan.size():
		return
	_lampu.clear()
	for n in gl:
		if n is Lampu and _lampu.size() < MAKS:
			_lampu.append(n)
	_bayangan.clear()
	for n in gb:
		if n is Bayangan and _bayangan.size() < MAKS:
			_bayangan.append(n)
	_grid_siap = false


func _bergerak(n: Node) -> bool:
	return bool(n.get("bergerak"))


## Susun grid dari lampu dan bayangan yang tidak bergerak. Dipanggil sekali di awal
## (dan lagi bila ada lampu "diam" yang ternyata berpindah).
func _bangun_grid() -> void:
	var lampu_diam: Array[int] = []
	var bayangan_diam: Array[int] = []
	var x0 := INF
	var z0 := INF
	var x1 := -INF
	var z1 := -INF
	var keep_l := {}
	var keep_b := {}
	for i in _lampu.size():
		var l := _lampu[i]
		if _bergerak(l) or (_grid_tekstur != null and not _diam_lampu.has(l)):
			continue
		var p := l.global_position
		keep_l[l] = p
		lampu_diam.append(i)
		x0 = minf(x0, p.x - l.jangkauan)
		x1 = maxf(x1, p.x + l.jangkauan)
		z0 = minf(z0, -p.z - l.jangkauan)
		z1 = maxf(z1, -p.z + l.jangkauan)
	for i in _bayangan.size():
		var b := _bayangan[i]
		if _bergerak(b) or (_grid_tekstur != null and not _diam_bayangan.has(b)):
			continue
		var p := b.global_position
		keep_b[b] = p
		bayangan_diam.append(i)
		x0 = minf(x0, p.x - b.rx)
		x1 = maxf(x1, p.x + b.rx)
		z0 = minf(z0, -p.z - b.rz)
		z1 = maxf(z1, -p.z + b.rz)
	_diam_lampu = keep_l
	_diam_bayangan = keep_b
	if lampu_diam.is_empty() and bayangan_diam.is_empty():
		x0 = 0.0
		z0 = 0.0
		x1 = SEL
		z1 = SEL
	var w := int(ceil((x1 - x0) / SEL)) + 1
	var h := int(ceil((z1 - z0) / SEL)) + 1
	var sel_l: Array = []
	var sel_b: Array = []
	sel_l.resize(w * h)
	sel_b.resize(w * h)
	for c in w * h:
		sel_l[c] = []                    # Array biasa (referensi); PackedInt32Array disalin per nilai
		sel_b[c] = []

	for i in lampu_diam:
		var l := _lampu[i]
		var px := l.global_position.x
		var pz := -l.global_position.z
		var r := l.jangkauan
		for cz in range(int((pz - r - z0) / SEL), int((pz + r - z0) / SEL) + 1):
			for cx in range(int((px - r - x0) / SEL), int((px + r - x0) / SEL) + 1):
				# titik sel terdekat ke lampu: masuk jika lingkaran jangkauan menyentuh sel
				var qx := clampf(px, x0 + cx * SEL, x0 + (cx + 1) * SEL)
				var qz := clampf(pz, z0 + cz * SEL, z0 + (cz + 1) * SEL)
				if (qx - px) * (qx - px) + (qz - pz) * (qz - pz) < r * r:
					(sel_l[cz * w + cx] as Array).append(i)
	for i in bayangan_diam:
		var b := _bayangan[i]
		var px := b.global_position.x
		var pz := -b.global_position.z
		for cz in range(int((pz - b.rz - z0) / SEL), int((pz + b.rz - z0) / SEL) + 1):
			for cx in range(int((px - b.rx - x0) / SEL), int((px + b.rx - x0) / SEL) + 1):
				(sel_b[cz * w + cx] as Array).append(i)

	var total := 0
	for c in w * h:
		total += (sel_l[c] as Array).size() + (sel_b[c] as Array).size()
	var tinggi_indeks := maxi(1, ceili(float(total) / LEBAR_INDEKS))
	# format 8 bit (dibaca GPU dengan kecepatan penuh): grid = (awal rendah, awal tinggi, jumlah lampu, jumlah bayangan),
	# daftar bayangan sel langsung menyusul daftar lampunya; indeks = nomor lampu/bayangan (< 256)
	var grid := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var indeks := Image.create(LEBAR_INDEKS, tinggi_indeks, false, Image.FORMAT_R8)
	_grid_isi.resize(w * h * 2)
	var o := 0
	for c in w * h:
		var a: Array = sel_l[c]
		var bb: Array = sel_b[c]
		grid.set_pixel(c % w, c / w, Color8(o & 255, (o >> 8) & 255, mini(a.size(), 255), mini(bb.size(), 255)))
		_grid_isi[c * 2] = a.size()
		_grid_isi[c * 2 + 1] = bb.size()
		for v in a:
			indeks.set_pixel(o % LEBAR_INDEKS, o / LEBAR_INDEKS, Color8(v, 0, 0))
			o += 1
		for v in bb:
			indeks.set_pixel(o % LEBAR_INDEKS, o / LEBAR_INDEKS, Color8(v, 0, 0))
			o += 1
	_grid_tekstur = ImageTexture.create_from_image(grid)
	_indeks_tekstur = ImageTexture.create_from_image(indeks)
	_asal = Vector2(x0, z0)
	grid_sel = Vector2i(w, h)
	RenderingServer.global_shader_parameter_set("lampu_grid", _grid_tekstur)
	RenderingServer.global_shader_parameter_set("lampu_indeks", _indeks_tekstur)
	RenderingServer.global_shader_parameter_set("grid_info", Vector4(x0, z0, 1.0 / SEL, 0.0))
	RenderingServer.global_shader_parameter_set("grid_ukuran", grid_sel)
	_grid_siap = true


## Jumlah lampu dan bayangan diam di sel lantai tepat di bawah kamera (untuk panel debug).
func _di_sel_kamera() -> Vector2i:
	var cam := get_viewport().get_camera_3d()
	if cam == null or _grid_isi.is_empty():
		return Vector2i.ZERO
	var cx := int((cam.global_position.x - _asal.x) / SEL)
	var cz := int((0.0 - _asal.y) / SEL)           # garis trotoar tempat pemain berjalan
	if cx < 0 or cz < 0 or cx >= grid_sel.x or cz >= grid_sel.y:
		return Vector2i.ZERO
	var c := cz * grid_sel.x + cx
	return Vector2i(_grid_isi[c * 2], _grid_isi[c * 2 + 1])
