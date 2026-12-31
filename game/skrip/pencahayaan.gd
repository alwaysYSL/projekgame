## Mengumpulkan semua node Lampu dan Bayangan ke tekstur data global "lampu_data" setiap frame.
## Berjalan juga di editor (@tool), jadi adegan terlihat terang saat disunting.
@tool
class_name Pencahayaan
extends Node

const MAKS := 96

var _gambar: Image
var _tekstur: ImageTexture


func _ready() -> void:
	_gambar = Image.create(MAKS, 5, false, Image.FORMAT_RGBAF)
	_tekstur = ImageTexture.create_from_image(_gambar)
	RenderingServer.global_shader_parameter_set("lampu_data", _tekstur)


func _process(_delta: float) -> void:
	if _gambar == null:
		return
	var n := 0
	for node in get_tree().get_nodes_in_group("lampu"):
		var l := node as Lampu
		if l == null or not l.is_visible_in_tree() or n >= MAKS:
			continue
		var p := l.global_position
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
		_gambar.set_pixel(m, 3, Color(p.x, -p.z, b.rx, b.rz))
		_gambar.set_pixel(m, 4, Color(b.kuat, 0, 0, 0))
		m += 1
	_tekstur.update(_gambar)
	RenderingServer.global_shader_parameter_set("lampu_jumlah", n)
	RenderingServer.global_shader_parameter_set("bayangan_jumlah", m)
