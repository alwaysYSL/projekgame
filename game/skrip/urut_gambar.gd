## Mengurutkan gambar bidang dunia dari depan ke belakang.
##
## Renderer Mobile Godot mengurutkan objek tak tembus pandang menurut (shader, nomor material), bukan menurut jarak
## (lihat RenderForwardMobile: sort_key2 = shader_id | material_id). Nomor material = urutan material dibuat,
## jadi bangunan di belakang bisa digambar lebih dulu lalu ditimpa bangunan di depan: setiap lapisan dihitung penuh.
## Skrip ini membuat ulang material bidang dunia lalu memberikan nomor terkecil ke bidang terdekat kamera,
## sehingga bidang depan digambar duluan dan piksel di belakangnya ditolak uji kedalaman sebelum dihitung.
## Tampilan tidak berubah: urutan gambar hanya memengaruhi berapa banyak piksel yang dihitung.
##
## Bidang yang teksturnya tidak punya piksel transparan ("opak" di adegan.json) sekaligus dipindah ke varian shader
## tanpa discard (#define OPAK di dunia_inti). Di GPU Mali, shader yang memakai discard tidak bisa dibuang lebih awal
## walau tertutup bidang lain, jadi setiap lapisan tetap dihitung penuh.
##
## Kelompok shader digambar menurut nomor RID shader (sort_key2 bagian atas = shader_id), jadi varian dibuat di sini
## dengan urutan yang diinginkan: bangunan opak, lantai opak (paling berat, setelah bangunan menutupi), lalu bidang
## berlubang yang memakai discard.
class_name UrutGambar
extends Node

const SHADER_DUNIA := preload("res://shader/dunia.gdshader")
const SHADER_LANTAI := preload("res://shader/lantai.gdshader")
## Urutan pembuatan = urutan gambar. [nama, cull, define]
const VARIAN := [
	["dunia_opak", "cull_back", "#define OPAK\n"],
	["dunia_opak_dua", "cull_disabled", "#define OPAK\n"],
	["lantai_opak", "cull_back", "#define LANTAI\n#define OPAK\n"],
	["lantai_opak_dua", "cull_disabled", "#define LANTAI\n#define OPAK\n"],
	["dunia", "cull_disabled", ""],
	["lantai", "cull_disabled", "#define LANTAI\n"],
]

## Akar yang bidangnya diurutkan.
@export var akar: Node
## Posisi z kamera (dunia Godot). Kamera menghadap -z, jadi z yang lebih besar = lebih dekat.
@export var z_kamera := 360.0

var jumlah := 0
var jumlah_opak := 0
## Pakai varian shader tanpa discard untuk bidang opak.
@export var pakai_opak := true
var _tukar: Array = []               # [material, shader opak, shader berlubang]
var _shader := {}                     # nama varian -> Shader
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

	# nomor RID bisa memakai slot bekas, jadi buat semua dulu lalu beri peran menurut nomor (kecil = digambar dulu)
	var kosong: Array[Shader] = []
	for v in VARIAN:
		var sh := Shader.new()
		sh.code = "shader_type spatial;\n"       # RID shader baru dibuat saat kode pertama diisi
		kosong.append(sh)
	kosong.sort_custom(func(x: Shader, y: Shader) -> bool:
		return (x.get_rid().get_id() & 0xFFFFFFFF) < (y.get_rid().get_id() & 0xFFFFFFFF))
	for i in VARIAN.size():
		var v: Array = VARIAN[i]
		kosong[i].code = "shader_type spatial;\nrender_mode unshaded, %s, shadows_disabled;\n%s#include \"res://shader/dunia_inti.gdshaderinc\"\n" % [v[1], v[2]]
		_shader[v[0]] = kosong[i]
	var opak := {}                    # nama file tekstur -> tanpa piksel transparan
	for q in DataJalan.adegan().get("quads", []):
		if q.get("opak", false):
			opak[String(q.tekstur)] = true
	var nama_param: Array = []
	for shader in [SHADER_DUNIA, SHADER_LANTAI]:
		nama_param.append(shader.get_shader_uniform_list().map(func(u: Dictionary) -> String: return u.name))
	for i in calon.size():
		var gi: GeometryInstance3D = calon[i][1]
		var m: ShaderMaterial = calon[i][2]
		var d: ShaderMaterial = baru[i][1]
		var jenis := "dunia" if m.shader == SHADER_DUNIA else "lantai"
		d.shader = _shader[jenis]
		d.render_priority = m.render_priority
		for p in nama_param[0 if m.shader == SHADER_DUNIA else 1]:
			d.set_shader_parameter(p, m.get_shader_parameter(p))
		var tex := m.get_shader_parameter("tekstur") as Texture2D
		if tex and opak.has(tex.resource_path.get_file()):
			var varian: Shader = _shader[jenis + "_opak" + ("_dua" if m.get_shader_parameter("dua_sisi") else "")]
			_tukar.append([d, varian, d.shader])
			if pakai_opak:
				d.shader = varian
			jumlah_opak += 1
		gi.material_override = d
	jumlah = calon.size()
	_lama.clear()


## Nyalakan/matikan varian tanpa discard (untuk membandingkan di panel debug). Urutan gambar tetap.
func atur_opak(nyala: bool) -> void:
	pakai_opak = nyala
	for t in _tukar:
		(t[0] as ShaderMaterial).shader = t[1] if nyala else t[2]
