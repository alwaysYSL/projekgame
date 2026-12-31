## Mengurutkan gambar bidang dunia dari depan ke belakang.
##
## Renderer Mobile Godot mengurutkan objek tak tembus pandang menurut (shader, nomor material), bukan menurut jarak
## (lihat RenderForwardMobile: sort_key2 = shader_id | material_id). Nomor material = urutan material dibuat,
## jadi bangunan di belakang bisa digambar lebih dulu lalu ditimpa bangunan di depan: setiap lapisan dihitung penuh.
## Skrip ini membuat ulang material bidang dunia lalu memberikan nomor terkecil ke bidang terdekat kamera,
## sehingga bidang depan digambar duluan dan piksel di belakangnya ditolak uji kedalaman sebelum dihitung.
## Tampilan tidak berubah: urutan gambar hanya memengaruhi berapa banyak piksel yang dihitung.
##
## Skrip ini juga memecah setiap bidang menjadi kisi titik sudut berjarak sekitar JARAK_TITIK unit dunia, karena cahaya
## lampu dinding dan lantai dihitung per titik sudut (lihat dunia_inti.gdshaderinc). Bidang panjang dipotong menjadi
## beberapa potongan (paling panjang POTONGAN unit) supaya potongan di luar layar tidak ikut dihitung.
class_name UrutGambar
extends Node

const SHADER_DUNIA := preload("res://shader/dunia.gdshader")
const SHADER_LANTAI := preload("res://shader/lantai.gdshader")
const JARAK_LAYAR := 360.0            # jarak kamera ke bidang z = 0 (1 unit = 1 piksel layar dasar)

## Akar yang bidangnya diurutkan.
@export var akar: Node
## Posisi z kamera (dunia Godot). Kamera menghadap -z, jadi z yang lebih besar = lebih dekat.
@export var z_kamera := 360.0
## Jarak titik sudut kisi (unit dunia). Cahaya lampu meredup sepanjang 60-330 unit, jadi 12 unit sudah halus.
@export var jarak_titik := 12.0
## Panjang potongan paling besar (unit dunia).
@export var potongan := 640.0

var titik := 0                        # jumlah titik sudut setelah dipecah
var waktu_ms := 0.0
var jumlah := 0
var _lama: Array = []                 # material lama ditahan sampai selesai supaya nomornya tidak dipakai ulang


func _ready() -> void:
	if Engine.is_editor_hint():
		return
	_urutkan.call_deferred()


func _urutkan() -> void:
	var calon: Array = []
	for n in (akar if akar else get_parent()).find_children("*", "GeometryInstance3D", true, false):
		var gi := n as GeometryInstance3D
		var m := gi.material_override as ShaderMaterial
		if m == null or not (m.shader == SHADER_DUNIA or m.shader == SHADER_LANTAI):
			continue
		if gi.get_script() != null:      # sprite beranimasi menyimpan materialnya sendiri dan bergerak; biarkan
			continue
		var kotak := gi.global_transform * gi.get_aabb()
		calon.append([z_kamera - kotak.end.z, gi, m])   # jarak ke titik terdekat kotak
	if calon.is_empty():
		return
	calon.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])

	# buat semua material baru dulu, lalu urutkan menurut nomor yang diberikan mesin (nomor bekas bisa dipakai ulang,
	# jadi urutan pembuatan belum tentu urutan nomor)
	var baru: Array = []
	for c in calon:
		var m: ShaderMaterial = c[2]
		var d := ShaderMaterial.new()
		d.shader = m.shader
		baru.append([d.get_rid().get_id() & 0xFFFFFFFF, d])   # 32 bit bawah RID = nomor yang dipakai pengurutan
		_lama.append(m)
	baru.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])

	var nama_param: Array = []
	for shader in [SHADER_DUNIA, SHADER_LANTAI]:
		nama_param.append(shader.get_shader_uniform_list().map(func(u: Dictionary) -> String: return u.name))
	for i in calon.size():
		var gi: GeometryInstance3D = calon[i][1]
		var m: ShaderMaterial = calon[i][2]
		var d: ShaderMaterial = baru[i][1]
		d.shader = m.shader
		d.render_priority = m.render_priority
		for p in nama_param[0 if m.shader == SHADER_DUNIA else 1]:
			d.set_shader_parameter(p, m.get_shader_parameter(p))
		gi.material_override = d
	jumlah = calon.size()
	_lama.clear()
	var t0 := Time.get_ticks_usec()
	for c in calon:
		# bidang jauh tampak kecil di layar: titik sudutnya boleh lebih jarang (sampai 4x pada kedalaman 4x)
		var skala := clampf(float(c[0]) / JARAK_LAYAR, 1.0, 4.0)
		_pecah(c[1] as MeshInstance3D, jarak_titik * skala)
	waktu_ms = (Time.get_ticks_usec() - t0) / 1000.0


## Ganti bidang 4 sudut (mesh dari alat/impor.gd: 6 titik, UV 0..1) dengan kisi titik sudut, dipotong-potong.
func _pecah(mi: MeshInstance3D, jarak: float) -> void:
	var mesh := mi.mesh as ArrayMesh
	if mesh == null or mesh.get_surface_count() != 1:
		return
	var arr := mesh.surface_get_arrays(0)
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
	var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	if v.size() != 6 or uv.size() != 6:
		return
	var sudut := {}
	for k in 6:
		sudut[Vector2i(roundi(uv[k].x), roundi(uv[k].y))] = v[k]
	if sudut.size() != 4:
		return
	var p00: Vector3 = sudut[Vector2i(0, 0)]
	var eu: Vector3 = sudut[Vector2i(1, 0)] - p00
	var ev: Vector3 = sudut[Vector2i(0, 1)] - p00
	# arah putaran segitiga asli (di ruang UV) dipertahankan supaya sisi depan tetap sama
	var balik := (uv[1] - uv[0]).cross(uv[2] - uv[0]) < 0.0
	var nu := maxi(1, ceili(eu.length() / jarak))
	var nv := maxi(1, ceili(ev.length() / jarak))
	if nu == 1 and nv == 1:
		titik += 4
		return
	var ku := maxi(1, ceili(potongan / jarak))         # sel per potongan
	var n := nrm[0]
	var pertama := true
	for u0 in range(0, nu, ku):
		for v0 in range(0, nv, ku):
			var u1 := mini(u0 + ku, nu)
			var v1 := mini(v0 + ku, nv)
			var m := _kisi(p00, eu, ev, n, nu, nv, u0, u1, v0, v1, balik)
			if pertama:
				mi.mesh = m
				pertama = false
			else:
				var anak := MeshInstance3D.new()
				anak.mesh = m
				anak.material_override = mi.material_override
				anak.cast_shadow = mi.cast_shadow
				anak.layers = mi.layers
				mi.add_child(anak)
			titik += (u1 - u0 + 1) * (v1 - v0 + 1)


func _kisi(p00: Vector3, eu: Vector3, ev: Vector3, n: Vector3, nu: int, nv: int,
		u0: int, u1: int, v0: int, v1: int, balik: bool) -> ArrayMesh:
	var lu := u1 - u0 + 1
	var lv := v1 - v0 + 1
	var pos := PackedVector3Array()
	var tex := PackedVector2Array()
	var nn := PackedVector3Array()
	pos.resize(lu * lv)
	tex.resize(lu * lv)
	nn.resize(lu * lv)
	var k := 0
	for j in range(v0, v1 + 1):
		var fv := float(j) / nv
		for i in range(u0, u1 + 1):
			var fu := float(i) / nu
			pos[k] = p00 + eu * fu + ev * fv
			tex[k] = Vector2(fu, fv)
			nn[k] = n
			k += 1
	var idx := PackedInt32Array()
	idx.resize((lu - 1) * (lv - 1) * 6)
	k = 0
	for j in lv - 1:
		for i in lu - 1:
			var a := j * lu + i
			var b := a + 1
			var c := a + lu
			var d := c + 1
			# segitiga (a, b, d) dan (a, d, c) searah dengan (uv00, uv10, uv11), seperti urutan asli [0, 1, 2, 0, 2, 3]
			if balik:
				idx[k] = a; idx[k + 1] = d; idx[k + 2] = b
				idx[k + 3] = a; idx[k + 4] = c; idx[k + 5] = d
			else:
				idx[k] = a; idx[k + 1] = b; idx[k + 2] = d
				idx[k + 3] = a; idx[k + 4] = d; idx[k + 5] = c
			k += 6
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_NORMAL] = nn
	arr[Mesh.ARRAY_TEX_UV] = tex
	arr[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m
