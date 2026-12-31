## Mengumpulkan semua node Lampu dan Bayangan ke tekstur data global "lampu_data".
## Setiap frame hanya lampu/bayangan yang berubah (bergerak, disunting, tampil/sembunyi: tanda `kotor` di node)
## dan lampu yang berkedip yang ditulis ulang; sisanya sudah ada di tekstur.
## Berjalan juga di editor (@tool), jadi adegan terlihat terang saat disunting.
##
## Grid lampu (saat main): lantai dunia dibagi sel SEL x SEL (bidang x-z). Setiap sel menyimpan daftar lampu
## dan bayangan diam yang jangkauannya menyentuh sel itu. Shader hanya menghitung lampu di sel piksel tersebut
## (rata-rata 3-4) ditambah lampu yang bergerak (lampu motor, lampu tokoh), bukan semua lampu yang terlihat (sekitar 47).
## Hasilnya sama persis: lampu di luar sel memang tidak menjangkau piksel itu.
## Kedip lampu juga dihitung di CPU sekali per lampu, bukan di setiap piksel.
##
## Lampu yang dipanggang (Lampu.panggang, diisi alat/impor.gd) sudah ada di titik sudut bidang dunia, jadi tidak
## masuk daftar lampu untuk titik sudut. Bila lampu seperti itu berubah setelah dipanggang (dipindah, disembunyikan,
## nilainya diganti), ia dihitung lagi di titik sudut seperti lampu biasa, dan cahaya panggangnya dihapus dengan
## lampu koreksi berenergi negatif (petak KOREKSI ke atas). Bila kembali seperti semula, panggang berlaku lagi.
@tool
class_name Pencahayaan
extends Node

const MAKS := 96
const KOREKSI := 96                  # petak lampu_data untuk lampu koreksi (cahaya panggang yang dihapus)
const LEBAR := 256                    # cukup untuk MAKS lampu + MAKS lampu koreksi, jadi tidak bisa penuh
const SEL := 48.0
const LEBAR_INDEKS := 256

## Pakai grid lampu (hanya saat main). Mati = shader memeriksa semua lampu (cara lama, untuk pembanding).
@export var pilah := true
## Pakai cahaya panggang di titik sudut. Mati = semua lampu dihitung shader titik sudut setiap frame (cara lama,
## untuk pembanding; tampilannya sama).
@export var panggang := true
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
var _pos_lampu := PackedVector3Array() # posisi (koordinat py), jangkauan, dan kekuatan yang terakhir dikirim
var _r_lampu := PackedFloat32Array()
var _utuh := PackedByteArray()        # 1 = cahaya lampu ini sudah ada di titik sudut (panggang masih berlaku)
var _titik := 0
var _kuat_bayangan := PackedFloat32Array()
var _dinamis := 0
var _dinamis_b := 0
var _tulis_semua := true
var _pakai_grid := false
var _tanpa_lampu := false
var _panggang := true
var _waktu := 0.0                     # detik sejak mulai (jumlah delta), sejalan dengan TIME di shader


func _ready() -> void:
	_gambar = Image.create(LEBAR, 7, false, Image.FORMAT_RGBAH)   # float 16 bit: GPU Mali membaca 2x lebih cepat dari 32 bit
	_tekstur = ImageTexture.create_from_image(_gambar)
	RenderingServer.global_shader_parameter_set("lampu_data", _tekstur)
	RenderingServer.global_shader_parameter_set("grid_aktif", false)


func _process(delta: float) -> void:
	if _gambar == null:
		return
	_waktu += delta
	var main := not Engine.is_editor_hint()
	_kumpulkan()
	if main and pilah and not _grid_siap:
		_bangun_grid.call_deferred()
		_grid_siap = true                # cegah dibangun dua kali sebelum deferred berjalan
	var pakai_grid := main and pilah and _grid_tekstur != null and not tanpa_lampu
	# susunan berubah (grid nyala/mati, uji tanpa lampu, daftar node baru): tulis ulang semuanya
	var semua := _tulis_semua or pakai_grid != _pakai_grid or tanpa_lampu != _tanpa_lampu or panggang != _panggang
	if panggang != _panggang and _grid_tekstur != null:
		_bangun_grid.call_deferred()     # urutan lampu di sel bergantung pada panggang
	_panggang = panggang
	_tulis_semua = false
	_pakai_grid = pakai_grid
	_tanpa_lampu = tanpa_lampu

	var t := _waktu * 10.0                  # sama dengan TIME * 10 di shader (pratinjau Python 10 fps)
	var berubah := false                    # ada lampu/bayangan "diam" yang ternyata berpindah
	var daftar := semua                     # daftar tambahan (baris 2 dan 5) perlu disusun ulang
	var tulis := semua
	for i in _lampu.size():
		var l := _lampu[i]
		var kedip := l.kedip
		if not (l.kotor or semua or kedip > 0.0):
			continue
		tulis = true
		var k := l.energi
		if kedip > 0.0:
			var q := _pos_lampu[i]
			k *= 1.0 + kedip * (sin(t * 2.3 + q.x) * 0.6 + sin(t * 7.1 + q.z) * 0.4)
		if l.kotor or semua:
			l.kotor = false
			var p := l.global_position
			var py := Vector3(p.x, p.y, -p.z)
			var r := l.jangkauan if l.is_visible_in_tree() else 0.0
			# daftar tambahan hanya berubah bila lampu menyala/mati atau berpindah golongan, bukan saat bergerak
			if (r > 0.0) != (_r_lampu[i] > 0.0):
				daftar = true
			_pos_lampu[i] = py
			_r_lampu[i] = r
			var utuh := panggang and l.panggang_utuh()
			if utuh != (_utuh[i] == 1):
				daftar = true
				if pakai_grid and not semua:
					berubah = true           # urutan lampu di sel bergantung pada panggang: susun ulang grid
			_utuh[i] = 1 if utuh else 0
			if kedip > 0.0:
				k = l.energi * (1.0 + kedip * (sin(t * 2.3 + py.x) * 0.6 + sin(t * 7.1 + py.z) * 0.4))
			_gambar.set_pixel(i, 0, Color(py.x, py.y, py.z, 1.0 / r if r > 0.0 else 1e4))   # shader memakai 1/jangkauan
			if pakai_grid and _diam_lampu.has(l) and (_diam_lampu[l] as Vector3).distance_squared_to(p) > 0.25:
				_diam_lampu.erase(l)         # lampu "diam" ternyata bergerak: pindahkan ke daftar tambahan
				berubah = true
				daftar = true
		_gambar.set_pixel(i, 1, Color(l.warna.r, l.warna.g, l.warna.b, k))
	for i in _bayangan.size():
		var b := _bayangan[i]
		if not (b.kotor or semua):
			continue
		b.kotor = false
		tulis = true
		var p := b.global_position
		var kuat := b.kuat if b.is_visible_in_tree() else 0.0
		if (kuat > 0.0) != (_kuat_bayangan[i] > 0.0):
			daftar = true
		_kuat_bayangan[i] = kuat
		_gambar.set_pixel(i, 3, Color(p.x, -p.z, 1.0 / maxf(b.rx, 0.01), 1.0 / maxf(b.rz, 0.01)))
		_gambar.set_pixel(i, 4, Color(kuat, 0, 0, 0))
		if pakai_grid and _diam_bayangan.has(b) and (_diam_bayangan[b] as Vector3).distance_squared_to(p) > 0.25:
			_diam_bayangan.erase(b)
			berubah = true
			daftar = true
	if daftar:
		# daftar tambahan: lampu/bayangan bergerak, atau semuanya bila grid mati
		_dinamis = 0
		for i in _lampu.size():
			if (not pakai_grid or not _diam_lampu.has(_lampu[i])) and _r_lampu[i] > 0.0 and not tanpa_lampu:
				_gambar.set_pixel(_dinamis, 2, Color(i, 0, 0, 0))
				_dinamis += 1
		# daftar untuk titik sudut bidang dunia (baris 6): lampu tambahan yang tidak dipanggang, lalu lampu koreksi
		# (energi negatif) yang menghapus cahaya panggang dari lampu yang sudah berubah
		_titik = 0
		var koreksi := KOREKSI
		for i in _lampu.size():
			if tanpa_lampu:
				break
			var l := _lampu[i]
			if _utuh[i] == 0 and (not pakai_grid or not _diam_lampu.has(l)) and _r_lampu[i] > 0.0:
				_gambar.set_pixel(_titik, 6, Color(i, 0, 0, 0))
				_titik += 1
			if panggang and _utuh[i] == 0 and l.panggang.size() == 8:
				var a := l.panggang
				_gambar.set_pixel(koreksi, 0, Color(a[0], a[1], a[2], 1.0 / maxf(a[3], 0.01)))
				_gambar.set_pixel(koreksi, 1, Color(a[4], a[5], a[6], -a[7]))
				_gambar.set_pixel(_titik, 6, Color(koreksi, 0, 0, 0))
				_titik += 1
				koreksi += 1
		RenderingServer.global_shader_parameter_set("lampu_titik", _titik)
		RenderingServer.global_shader_parameter_set("cahaya_panggang", 1.0 if panggang and not tanpa_lampu else 0.0)
		_dinamis_b = 0
		for i in _bayangan.size():
			if (not pakai_grid or not _diam_bayangan.has(_bayangan[i])) and _kuat_bayangan[i] > 0.0 and not tanpa_lampu:
				_gambar.set_pixel(_dinamis_b, 5, Color(i, 0, 0, 0))
				_dinamis_b += 1
		RenderingServer.global_shader_parameter_set("grid_aktif", pakai_grid)
		RenderingServer.global_shader_parameter_set("lampu_dinamis", _dinamis)
		RenderingServer.global_shader_parameter_set("bayangan_dinamis", _dinamis_b)
	if berubah:
		_bangun_grid.call_deferred()
	if tulis:
		_tekstur.update(_gambar)

	lampu_total = _lampu.size()
	if pakai_grid:
		var n := _di_sel_kamera()
		lampu_aktif = n.x + _dinamis
		bayangan_aktif = n.y + _dinamis_b
	else:
		lampu_aktif = _dinamis
		bayangan_aktif = _dinamis_b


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
	_pos_lampu.resize(_lampu.size())
	_r_lampu.resize(_lampu.size())
	_utuh.resize(_lampu.size())
	_kuat_bayangan.resize(_bayangan.size())
	_tulis_semua = true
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
		total += 1 + (sel_l[c] as Array).size() + (sel_b[c] as Array).size()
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
		# isi sel: [jumlah lampu untuk titik sudut, lampu yang tidak dipanggang, lampu panggang, bayangan]
		var depan: Array = a.filter(func(v: int) -> bool: return not (panggang and _lampu[v].panggang_utuh()))
		var belakang: Array = a.filter(func(v: int) -> bool: return panggang and _lampu[v].panggang_utuh())
		indeks.set_pixel(o % LEBAR_INDEKS, o / LEBAR_INDEKS, Color8(depan.size(), 0, 0))
		o += 1
		for v in depan + belakang:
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
	_tulis_semua = true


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
