## Sprite karakter/kendaraan berukuran dunia tetap (1 piksel = skala unit), memakai shader dunia
## supaya terkena lampu, kabut, dan pantulan yang sama dengan bangunan.
## Animasi dibaca dari karakter/animasi.json (lembar horizontal, frame 48x92, telapak di y 89).
@tool
class_name SpriteAnim
extends MeshInstance3D

const SHADER := preload("res://shader/tokoh.gdshader")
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
## >= 0: tampilkan frame ini saja (misalnya roda motor yang diputar menurut jarak tempuh).
@export var frame_paksa := -1
## Cahaya tepi (rim light) untuk tokoh utama. 0 = mati.
@export_range(0.0, 2.0) var sorot := 0.0:
	set(v):
		sorot = v
		if _bahan:
			_bahan.set_shader_parameter("sorot", v)

static var _meta_cache: Dictionary = {}
## Tekstur yang pernah dipakai ditahan di sini. Tanpa ini, sprite yang berganti animasi (motor berbelok) melepas
## tekstur lamanya lalu memuatnya lagi dari berkas saat dipakai kembali, dan frame itu tersendat.
static var _tekstur_cache: Dictionary = {}

var _bahan: ShaderMaterial
var _emisi: Texture2D
var _jumlah := 1
var _fps_meta := 0.0
var _waktu := 0.0
var _siap := false
var _frame_tampil := -1


func _ready() -> void:
	_siap = true
	_siapkan()


static func _meta() -> Dictionary:
	if _meta_cache.is_empty():
		var hasil = JSON.parse_string(FileAccess.get_file_as_string(META))
		if hasil is Dictionary:
			_meta_cache = hasil
	return _meta_cache


## Muat tekstur sekali lalu simpan (null bila berkasnya tidak ada).
static func _muat(jalur: String) -> Texture2D:
	if not _tekstur_cache.has(jalur):
		_tekstur_cache[jalur] = load(jalur) if ResourceLoader.exists(jalur) else null
	return _tekstur_cache[jalur]


## Muat tekstur sebuah animasi lebih dulu, supaya pergantian ke animasi itu nanti tidak tersendat.
static func siapkan_tekstur(nama: String) -> void:
	var m: Dictionary = _meta().get(nama, {})
	if m.is_empty():
		return
	_muat("res://karakter/" + m.file)
	_muat("res://karakter/" + String(m.file).replace(".png", "_emisi.png"))


func _siapkan() -> void:
	if not _siap:
		return
	var tex: Texture2D = lembar
	_emisi = null
	_jumlah = 1
	_fps_meta = 0.0
	if tex == null:
		var m: Dictionary = _meta().get(animasi, {})
		if m.is_empty():
			push_warning("Animasi '%s' tidak ada di %s" % [animasi, META])
			return
		tex = _muat("res://karakter/" + m.file)
		_jumlah = int(m.frames)
		_fps_meta = float(m.fps)
		var jalur_emisi := "res://karakter/" + String(m.file).replace(".png", "_emisi.png")
		_emisi = _muat(jalur_emisi)
	var ukuran := Vector2(tex.get_width() / _jumlah, tex.get_height()) * skala
	var q := QuadMesh.new()
	q.size = ukuran
	q.center_offset = Vector3(0, ukuran.y / 2.0, 0)     # titik asal node = tengah bawah sprite
	mesh = q
	if _bahan == null:
		_bahan = ShaderMaterial.new()
		_bahan.shader = SHADER
	_bahan.set_shader_parameter("tekstur", tex)
	_bahan.set_shader_parameter("emisi", _emisi)
	_bahan.set_shader_parameter("sorot", sorot)
	_bahan.set_shader_parameter("emisi_layar_hp", true)
	_bahan.set_shader_parameter("jumlah_frame", _jumlah)
	_bahan.set_shader_parameter("balik", balik)
	material_override = _bahan
	_frame_tampil = -1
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
	if frame_paksa >= 0:
		i = frame_paksa % maxi(_jumlah, 1)
	if i != _frame_tampil:               # hanya kirim ke GPU bila frame berganti
		_frame_tampil = i
		_bahan.set_shader_parameter("frame_ke", i)


## Indeks frame yang sedang tampil.
func frame_sekarang() -> int:
	if frame_paksa >= 0:
		return frame_paksa % maxi(_jumlah, 1)
	var f := fps if fps > 0.0 else _fps_meta
	return (int(_waktu * f) + frame_mulai) % maxi(_jumlah, 1)


## Jumlah frame animasi yang sedang dipakai.
func jumlah_frame() -> int:
	return _jumlah


## Mulai ulang animasi dari frame pertama.
func ulang() -> void:
	_waktu = 0.0
