## Mengumpulkan semua node Lampu dan Bayangan ke tekstur data global "lampu_data" setiap frame.
## Berjalan juga di editor (@tool), jadi adegan terlihat terang saat disunting.
## Saat main, lampu dan bayangan yang jangkauannya tidak menyentuh area terlihat kamera dilewati,
## sehingga shader hanya menghitung lampu yang berpengaruh (biaya per piksel turun).
@tool
class_name Pencahayaan
extends Node

const MAKS := 96
const JARAK_KAMERA := 360.0           # D: jarak kamera ke bidang z = 0 (sama dengan cahaya.gdshaderinc)

## Lewati lampu di luar area terlihat (hanya saat main, bukan di editor).
@export var pilah := true

var lampu_aktif := 0
var lampu_total := 0
var bayangan_aktif := 0
var _cam_x := 0.0
var _setengah := 320.0

var _gambar: Image
var _tekstur: ImageTexture


func _ready() -> void:
	_gambar = Image.create(MAKS, 5, false, Image.FORMAT_RGBAF)
	_tekstur = ImageTexture.create_from_image(_gambar)
	RenderingServer.global_shader_parameter_set("lampu_data", _tekstur)


func _process(_delta: float) -> void:
	if _gambar == null:
		return
	var pakai_pilah := pilah and not Engine.is_editor_hint()
	if pakai_pilah:
		var cam := get_viewport().get_camera_3d()
		if cam == null:
			pakai_pilah = false
		else:
			_cam_x = cam.global_position.x
			_setengah = get_viewport().get_visible_rect().size.x / 2.0
	var n := 0
	var total := 0
	for node in get_tree().get_nodes_in_group("lampu"):
		var l := node as Lampu
		if l == null or not l.is_visible_in_tree() or n >= MAKS:
			continue
		total += 1
		var p := l.global_position
		if pakai_pilah and not _terlihat(p.x, -p.z, l.jangkauan):
			continue
		_gambar.set_pixel(n, 0, Color(p.x, p.y, -p.z, l.jangkauan))
		_gambar.set_pixel(n, 1, Color(l.warna.r, l.warna.g, l.warna.b, l.energi))
		_gambar.set_pixel(n, 2, Color(l.kedip, 0, 0, 0))
		n += 1
	var m := 0
	for node in get_tree().get_nodes_in_group("bayangan"):
		var b := node as Bayangan
		if b == null or not b.is_visible_in_tree() or m >= MAKS:
			continue
		var p := b.global_position
		if pakai_pilah and not _terlihat(p.x, -p.z, maxf(b.rx, b.rz)):
			continue
		_gambar.set_pixel(m, 3, Color(p.x, -p.z, b.rx, b.rz))
		_gambar.set_pixel(m, 4, Color(b.kuat, 0, 0, 0))
		m += 1
	lampu_aktif = n
	lampu_total = total
	bayangan_aktif = m
	_tekstur.update(_gambar)
	RenderingServer.global_shader_parameter_set("lampu_jumlah", n)
	RenderingServer.global_shader_parameter_set("bayangan_jumlah", m)


## Apakah sesuatu di (x, z versi Python) dengan jangkauan r bisa menyentuh area yang terlihat kamera?
## Lebar terlihat di kedalaman z = lebar layar * (D + z) / D; dipakai kedalaman terjauh yang dijangkau (z + r).
func _terlihat(x: float, z: float, r: float) -> bool:
	var setengah := _setengah * maxf(JARAK_KAMERA + z + r, 1.0) / JARAK_KAMERA
	return absf(x - _cam_x) - r < setengah + 16.0
