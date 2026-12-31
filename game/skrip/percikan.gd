## Cipratan hujan di trotoar/aspal dan riak di genangan.
## Setiap butir hidup sebentar lalu dipindah ke titik acak baru di lantai yang terbuka ke langit.
## Umur butir dihitung shader dari satu angka per frame (`fase`) ditambah geseran tetap tiap butir
## (INSTANCE_CUSTOM.x), jadi CPU hanya mengirim data butir yang baru saja dipindah (sekitar 10 per frame),
## bukan semua butir setiap frame.
## Mencari titik acak yang sah (di lantai terbuka, atau di genangan untuk riak) mahal untuk CPU HP, jadi titik
## disiapkan sedikit demi sedikit ke kumpulan (`kumpulan` titik per jenis), lalu butir yang dipindah mengambil
## satu titik acak dari kumpulan itu.
extends Node3D

const LAPIS_EFEK := 16

@export var jumlah_cipratan := 150
@export var umur_cipratan := 0.32
@export var jumlah_riak := 110
@export var umur_riak := 1.1
## Area terbuka (koordinat Python): [x0, x1, z0, z1, bobot]. Diisi otomatis dari data jika kosong.
@export var area: Array = []
## Banyak titik siap pakai per jenis (cipratan, riak).
@export var kumpulan := 2048
## Titik baru yang dicari per frame sampai kumpulan penuh.
@export var isi_per_frame := 8

var _lantai: Array = []           # [x0, x1, z0, z1, y, basah]
var _bobot: Array[float] = []
var _bobot_total := 0.0
var _genangan: Image
var _rng := RandomNumberGenerator.new()
var _cip: MultiMesh
var _riak: MultiMesh
var _umur_cip := PackedFloat64Array()      # umur 0..1 pada frame terakhir
var _umur_riak := PackedFloat64Array()
var _geser_cip := PackedFloat32Array()     # geseran fase tetap tiap butir (= umur awalnya)
var _geser_riak := PackedFloat32Array()
var _fase_cip := 0.0
var _fase_riak := 0.0
var _titik: Array[PackedVector3Array] = [PackedVector3Array(), PackedVector3Array()]   # [cipratan, riak]
var _bahan := {}                           # MultiMesh -> ShaderMaterial


func _ready() -> void:
	_rng.seed = 77
	_baca_lantai()
	var tex: Texture2D = load("res://data/genangan.png")
	_genangan = tex.get_image()
	if _genangan.is_compressed():
		_genangan.decompress()
	if area.is_empty() and DataJalan.info().has("area_percikan"):
		area = DataJalan.info().area_percikan
	if area.is_empty():
		var info := DataJalan.info()
		var s: Array = info.get("simpang", [850.0, 1090.0])
		var g: Array = info.get("gang", [360.0, 440.0])
		area = [[-400.0, 2600.0, -300.0, -50.0, 3.0], [-400.0, 2600.0, -58.0, 24.0, 1.6],
				[s[0], s[1], -50.0, 1300.0, 1.4], [g[0], g[1], 60.0, 900.0, 0.5]]
	for a in area:
		var w: float = (a[1] - a[0]) * (a[3] - a[2]) * a[4]
		_bobot.append(w)
		_bobot_total += w
	_cip = _buat(jumlah_cipratan, _quad_tegak(), "res://shader/percik.gdshader", "Cipratan")
	_riak = _buat(jumlah_riak, _quad_datar(), "res://shader/riak.gdshader", "Riak")
	# kumpulan awal: cukup untuk semua butir, sisanya menyusul per frame
	for i in jumlah_cipratan:
		_titik[0].append(_acak_titik(false))
	for i in jumlah_riak:
		_titik[1].append(_acak_titik(true))
	_umur_cip.resize(jumlah_cipratan)
	_umur_riak.resize(jumlah_riak)
	_geser_cip.resize(jumlah_cipratan)
	_geser_riak.resize(jumlah_riak)
	for i in jumlah_cipratan:
		_geser_cip[i] = _rng.randf()
		_umur_cip[i] = _geser_cip[i]
		_pindah(_cip, i, false, _geser_cip[i])
	for i in jumlah_riak:
		_geser_riak[i] = _rng.randf()
		_umur_riak[i] = _geser_riak[i]
		_pindah(_riak, i, true, _geser_riak[i])


func _baca_lantai() -> void:
	for q in DataJalan.adegan().get("quads", []):
		if q.jenis != "lantai":
			continue
		var p0: Array = q.p0
		var eu: Array = q.eu
		var ev: Array = q.ev
		var xs := [p0[0], p0[0] + eu[0] + ev[0]]
		var zs := [p0[2], p0[2] + eu[2] + ev[2]]
		_lantai.append([xs.min(), xs.max(), zs.min(), zs.max(), p0[1], q.basah])


func _quad_tegak() -> Mesh:
	var q := QuadMesh.new()
	q.size = Vector2(16, 12)
	q.center_offset = Vector3(0, 6, 0)
	return q


func _quad_datar() -> Mesh:
	var p := PlaneMesh.new()
	p.size = Vector2(34, 34)
	return p


func _buat(n: int, mesh: Mesh, shader: String, nama: String) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	mm.custom_aabb = AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5))
	var mmi := MultiMeshInstance3D.new()
	mmi.name = nama
	mmi.multimesh = mm
	var bahan := ShaderMaterial.new()
	bahan.shader = load(shader)
	mmi.material_override = bahan
	_bahan[mm] = bahan
	mmi.layers = LAPIS_EFEK
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)
	return mm


## Lantai tertinggi di (x, z) versi Python. Mengembalikan [y, basah] atau [] jika tidak ada lantai.
func _lantai_di(x: float, z: float) -> Array:
	var hasil := []
	for l in _lantai:
		if x >= l[0] and x <= l[1] and z >= l[2] and z <= l[3] and l[4] <= 1.0:
			if hasil.is_empty() or l[4] > hasil[0]:
				hasil = [l[4], l[5]]
	return hasil


func _genang(x: float, z: float) -> float:
	var w := _genangan.get_width()
	var h := _genangan.get_height()
	var i := posmod(int(floor(x)), w)
	var j := posmod(int(floor(z * 2.0)), h)
	return _genangan.get_pixel(i, j).r * 0.85


func _acak_titik(harus_genangan: bool) -> Vector3:
	for _coba in 40:
		var r := _rng.randf() * _bobot_total
		var a: Array = area[-1]
		for k in area.size():
			r -= _bobot[k]
			if r <= 0.0:
				a = area[k]
				break
		var x := _rng.randf_range(a[0], a[1])
		var z := _rng.randf_range(a[2], a[3])
		var l := _lantai_di(x, z)
		if l.is_empty():
			continue
		if harus_genangan and l[1] + _genang(x, z) < 0.45:
			continue
		return Vector3(x, l[0], -z)
	return Vector3(0, -1e4, 0)


func _pindah(mm: MultiMesh, i: int, datar: bool, geser: float) -> void:
	var kumpul := _titik[1 if datar else 0]
	var p := kumpul[_rng.randi() % kumpul.size()]
	mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, p + Vector3(0, 0.3, 0)))
	mm.set_instance_custom_data(i, Color(geser, _rng.randf(), 0, 0))


func _process(delta: float) -> void:
	for jenis in 2:
		if _titik[jenis].size() < kumpulan:
			for i in isi_per_frame:
				_titik[jenis].append(_acak_titik(jenis == 1))
	_fase_cip = fposmod(_fase_cip + delta / umur_cipratan, 1.0)
	_fase_riak = fposmod(_fase_riak + delta / umur_riak, 1.0)
	_jalankan(_cip, _umur_cip, _geser_cip, _fase_cip, false)
	_jalankan(_riak, _umur_riak, _geser_riak, _fase_riak, true)


## Umur butir = pecahan (fase + geseran), sama dengan hitungan di shader. Butir yang umurnya baru saja kembali
## ke awal dipindah ke titik baru.
func _jalankan(mm: MultiMesh, umur: PackedFloat64Array, geser: PackedFloat32Array, fase: float, datar: bool) -> void:
	(_bahan[mm] as ShaderMaterial).set_shader_parameter("fase", fase)
	for i in umur.size():
		var u := fase + geser[i]
		if u >= 1.0:
			u -= 1.0
		if u < umur[i]:
			_pindah(mm, i, datar, geser[i])
		umur[i] = u


## Banyak cipratan dan riak yang tampil (0..1), mengikuti derasnya hujan. Butir yang disembunyikan tetap dihitung
## (murah), jadi saat hujan deras lagi semuanya langsung muncul di tempat acak.
func atur_kepadatan(k: float) -> void:
	if _cip == null:
		return
	k = clampf(k, 0.0, 1.0)
	_cip.visible_instance_count = int(round(_cip.instance_count * k))
	_riak.visible_instance_count = int(round(_riak.instance_count * clampf(k * 1.3, 0.0, 1.0)))
