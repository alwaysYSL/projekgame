## Sprite karakter/kendaraan berukuran dunia tetap (1 piksel = skala unit), memakai shader dunia
## supaya terkena lampu, kabut, dan pantulan yang sama dengan bangunan.
## Animasi dibaca dari karakter/animasi.json (lembar horizontal, frame 48x92, telapak di y 89).
@tool
class_name SpriteAnim
extends MeshInstance3D

const SHADER := preload("res://shader/dunia.gdshader")
const META := "res://karakter/animasi.json"

## Nama animasi di animasi.json (contoh: mc_jalan, bu_sari_melayani).
@export var animasi := "mc_diam_34":
	set(v):
		if v != animasi:
			animasi = v
			_siapkan()
## Gambar tunggal pengganti animasi (misalnya motor). Kosongkan untuk memakai animasi.
@export var lembar: Texture2D:
	set(v):
		lembar = v
		_siapkan()
## Frame per detik. 0 = pakai nilai dari animasi.json.
@export var fps := 0.0
@export var frame_mulai := 0
@export var balik := false:
	set(v):
		balik = v
		if _bahan:
			_bahan.set_shader_parameter("balik", v)
@export var skala := 1.0:
	set(v):
		skala = v
		_siapkan()
@export var putar := true

static var _meta_cache: Dictionary = {}

var _bahan: ShaderMaterial
var _jumlah := 1
var _fps_meta := 0.0
var _waktu := 0.0
var _siap := false


func _ready() -> void:
	_siap = true
	_siapkan()


static func _meta() -> Dictionary:
	if _meta_cache.is_empty():
		var hasil = JSON.parse_string(FileAccess.get_file_as_string(META))
		if hasil is Dictionary:
			_meta_cache = hasil
	return _meta_cache


func _siapkan() -> void:
	if not _siap:
		return
	var tex: Texture2D = lembar
	_jumlah = 1
	_fps_meta = 0.0
	if tex == null:
		var m: Dictionary = _meta().get(animasi, {})
		if m.is_empty():
			push_warning("Animasi '%s' tidak ada di %s" % [animasi, META])
			return
		tex = load("res://karakter/" + m.file)
		_jumlah = int(m.frames)
		_fps_meta = float(m.fps)
	var ukuran := Vector2(tex.get_width() / _jumlah, tex.get_height()) * skala
	var q := QuadMesh.new()
	q.size = ukuran
	q.center_offset = Vector3(0, ukuran.y / 2.0, 0)     # titik asal node = tengah bawah sprite
	mesh = q
	if _bahan == null:
		_bahan = ShaderMaterial.new()
		_bahan.shader = SHADER
	_bahan.set_shader_parameter("tekstur", tex)
	_bahan.set_shader_parameter("jenis", 2)
	_bahan.set_shader_parameter("dua_sisi", true)
	_bahan.set_shader_parameter("emisi_layar_hp", true)
	_bahan.set_shader_parameter("jumlah_frame", _jumlah)
	_bahan.set_shader_parameter("balik", balik)
	material_override = _bahan
	_atur_frame()


func _process(delta: float) -> void:
	if putar:
		_waktu += delta
	_atur_frame()


func _atur_frame() -> void:
	if _bahan == null:
		return
	var f := fps if fps > 0.0 else _fps_meta
	var i := (int(_waktu * f) + frame_mulai) % maxi(_jumlah, 1)
	_bahan.set_shader_parameter("frame_ke", i)


## Mulai ulang animasi dari frame pertama.
func ulang() -> void:
	_waktu = 0.0
