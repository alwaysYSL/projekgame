## Kamera samping yang hanya bergeser di x, sama dengan kamera pratinjau Python:
## proyeksi frustum dengan garis horizon di y = horizon_px (120) piksel (bukan di tengah layar),
## ditambah kamera cermin di bawah lantai (y = -tinggi) untuk pantulan aspal basah.
class_name KameraJalan
extends Node3D

const LAPIS_DUNIA := 1
const LAPIS_LANTAI := 2
const LAPIS_LANGIT := 4
const LAPIS_LANGIT_PANTUL := 8
const LAPIS_EFEK := 16

@export var target: Node3D
@export var jarak := 360.0
@export var tinggi := 108.0
@export var horizon_px := 120.0
@export var layar := Vector2i(640, 360)
## Kamera berada sedikit di depan pemain, lalu menyusul dengan halus.
@export var depan := 50.0
@export_range(0.01, 1.0) var kehalusan := 0.18
@export var batas_kiri := 300.0
@export var batas_kanan := 1750.0
@export var langit: Texture2D = preload("res://data/langit.png")
@export var pantulan := true

var x := 0.0
var kamera: Camera3D
var kamera_pantul: Camera3D
var viewport_pantul: SubViewport


func _ready() -> void:
	kamera = Camera3D.new()
	kamera.name = "Kamera"
	add_child(kamera)
	_atur(kamera, false)
	kamera.cull_mask = LAPIS_DUNIA | LAPIS_LANTAI | LAPIS_LANGIT | LAPIS_EFEK
	kamera.current = true
	_pasang_langit(kamera, false)

	viewport_pantul = SubViewport.new()
	viewport_pantul.name = "Pantulan"
	viewport_pantul.size = layar
	viewport_pantul.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(viewport_pantul)
	kamera_pantul = Camera3D.new()
	kamera_pantul.name = "KameraPantul"
	viewport_pantul.add_child(kamera_pantul)
	_atur(kamera_pantul, true)
	kamera_pantul.cull_mask = LAPIS_DUNIA | LAPIS_LANGIT_PANTUL
	var env := Environment.new()            # pantulan tanpa glow, seperti pratinjau Python
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	kamera_pantul.environment = env
	kamera_pantul.current = true
	_pasang_langit(kamera_pantul, true)
	RenderingServer.global_shader_parameter_set("refleksi", viewport_pantul.get_texture())
	RenderingServer.global_shader_parameter_set("refleksi_aktif", pantulan)

	x = _sasaran()
	_tempatkan()


func _atur(c: Camera3D, cermin: bool) -> void:
	c.projection = Camera3D.PROJECTION_FRUSTUM
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.near = 10.0
	c.far = 8000.0
	c.size = c.near * layar.y / jarak
	var geser := (layar.y / 2.0 - horizon_px) / jarak * c.near
	c.frustum_offset = Vector2(0.0, geser if cermin else -geser)


func _pasang_langit(c: Camera3D, cermin: bool) -> void:
	var d := 6000.0
	var q := QuadMesh.new()
	q.size = Vector2(layar.x, layar.y) / jarak * d
	var mi := MeshInstance3D.new()
	mi.name = "Langit"
	mi.mesh = q
	var tengah := (layar.y / 2.0 - horizon_px) / jarak * d
	mi.position = Vector3(0.0, tengah if cermin else -tengah, -d)
	mi.layers = LAPIS_LANGIT_PANTUL if cermin else LAPIS_LANGIT
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var bahan := ShaderMaterial.new()
	bahan.shader = preload("res://shader/langit.gdshader")
	bahan.set_shader_parameter("langit", langit)
	bahan.set_shader_parameter("kali", 0.8 if cermin else 1.0)
	mi.material_override = bahan
	c.add_child(mi)


func _sasaran() -> float:
	var tx := (target.global_position.x if target else 0.0) + depan
	return clampf(tx, batas_kiri, batas_kanan)


func _process(delta: float) -> void:
	x += (_sasaran() - x) * (1.0 - pow(1.0 - kehalusan, delta * 10.0))
	_tempatkan()


func _tempatkan() -> void:
	kamera.position = Vector3(x, tinggi, jarak)
	kamera_pantul.global_position = Vector3(x, -tinggi, jarak)


## Pindahkan kamera langsung ke sasaran (tanpa menyusul), misalnya setelah pemain dipindah.
func lompat() -> void:
	x = _sasaran()
	_tempatkan()
