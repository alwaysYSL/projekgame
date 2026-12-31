## Mengurutkan gambar bidang dunia dari depan ke belakang.
##
## Renderer Mobile Godot mengurutkan objek tak tembus pandang menurut (shader, nomor material), bukan menurut jarak
## (lihat RenderForwardMobile: sort_key2 = shader_id | material_id). Nomor material = urutan material dibuat,
## jadi bangunan di belakang bisa digambar lebih dulu lalu ditimpa bangunan di depan: setiap lapisan dihitung penuh.
## Skrip ini membuat ulang material bidang dunia lalu memberikan nomor terkecil ke bidang terdekat kamera,
## sehingga bidang depan digambar duluan dan piksel di belakangnya ditolak uji kedalaman sebelum dihitung.
## Tampilan tidak berubah: urutan gambar hanya memengaruhi berapa banyak piksel yang dihitung.
class_name UrutGambar
extends Node

const SHADER_DUNIA := preload("res://shader/dunia.gdshader")
const SHADER_LANTAI := preload("res://shader/lantai.gdshader")

## Akar yang bidangnya diurutkan.
@export var akar: Node
## Posisi z kamera (dunia Godot). Kamera menghadap -z, jadi z yang lebih besar = lebih dekat.
@export var z_kamera := 360.0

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
