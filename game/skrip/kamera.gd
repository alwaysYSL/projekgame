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
const LAPIS_PANTUL := 32          # bidang dunia versi pantulan (kisi lebih jarang), hanya kamera pantulan
const LAPIS_BIDANG := 64          # bidang dunia (dinding, papan), hanya kamera utama
const BIDANG_PANTUL := "res://adegan/bidang_pantul.scn"

@export var target: Node3D
@export var jarak := 360.0
@export var tinggi := 108.0
@export var horizon_px := 120.0
## Ukuran layar dasar rancangan. Ukuran sebenarnya bisa lebih lebar/tinggi (stretch aspect "expand", skala bulat),
## misalnya 800x360 di HP 20:9. 1 texel di bidang z = 0 tetap = 1 piksel layar dasar.
@export var layar_dasar := Vector2(640, 360)
## Kedalaman tepi kiri/kanan yang harus tetap di dalam level saat layar lebih lebar dari layar dasar.
@export var z_tepi := 100.0
## Kamera berada sedikit di depan pemain, lalu menyusul dengan halus.
@export var depan := 50.0
@export_range(0.01, 1.0) var kehalusan := 0.18
@export var batas_kiri := 300.0
@export var batas_kanan := 1750.0
@export var langit: Texture2D = preload("res://data/langit.png")
@export var pantulan := true
## Pantulan dirender setengah resolusi (biaya GPU pantulan sekitar 1/4, pantulan sedikit lebih kasar).
@export var pantulan_setengah := false
## Pantulan diperbarui setiap 2 frame (30 kali per detik pada 60 FPS): biaya pantulan sekitar separuh.
@export var pantulan_30hz := false
## Di HP: pantulan setengah resolusi sebagai bawaan.
@export var hemat_di_hp := true

var x := 0.0
var layar := Vector2(640, 360)            # ukuran viewport sebenarnya (piksel dasar)
var _langit: Array[MeshInstance3D] = []
var kamera: Camera3D
var kamera_pantul: Camera3D
var viewport_pantul: SubViewport
## Garis cahaya memanjang di genangan, dihitung sekali per texel pantulan (shader/coret.gdshader).
var viewport_coret: SubViewport
var _bahan_coret: ShaderMaterial
var _frame_pantul := 0
var _waktu := 0.0                        # detik sejak mulai (jumlah delta), sejalan dengan TIME di shader


func _ready() -> void:
	if hemat_di_hp and OS.has_feature("mobile"):
		pantulan_setengah = true
	layar = _ukuran_viewport()
	kamera = Camera3D.new()
	kamera.name = "Kamera"
	add_child(kamera)
	_atur(kamera, false)
	kamera.cull_mask = LAPIS_DUNIA | LAPIS_BIDANG | LAPIS_LANTAI | LAPIS_LANGIT | LAPIS_EFEK
	kamera.current = true
	_pasang_langit(kamera, false)

	viewport_pantul = SubViewport.new()
	viewport_pantul.name = "Pantulan"
	viewport_pantul.size = _ukuran_pantul()
	viewport_pantul.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(viewport_pantul)
	kamera_pantul = Camera3D.new()
	kamera_pantul.name = "KameraPantul"
	viewport_pantul.add_child(kamera_pantul)
	_atur(kamera_pantul, true)
	kamera_pantul.cull_mask = LAPIS_DUNIA | LAPIS_PANTUL | LAPIS_LANGIT_PANTUL
	# kamera pantulan menggambar bidang dunia dari mesh sendiri yang segitiganya jauh lebih sedikit
	# (alat/impor.gd, KISI_PANTUL); tokoh dan kendaraan (lapis dunia) dipakai kedua kamera
	if ResourceLoader.exists(BIDANG_PANTUL):
		var bp := (load(BIDANG_PANTUL) as PackedScene).instantiate() as Node3D
		bp.name = "BidangPantul"
		add_child(bp)
		bp.top_level = true
		bp.global_transform = Transform3D.IDENTITY
	else:
		push_warning("Kamera: %s tidak ada, pantulan tanpa bangunan. Jalankan alat/impor.gd." % BIDANG_PANTUL)
	var env := Environment.new()            # pantulan tanpa glow, seperti pratinjau Python
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	kamera_pantul.environment = env
	kamera_pantul.current = true
	_pasang_langit(kamera_pantul, true)
	RenderingServer.global_shader_parameter_set("refleksi", viewport_pantul.get_texture())

	viewport_coret = SubViewport.new()
	viewport_coret.name = "PantulanCoret"
	viewport_coret.disable_3d = true
	viewport_coret.size = viewport_pantul.size
	add_child(viewport_coret)
	var kotak := ColorRect.new()
	kotak.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bahan_coret = ShaderMaterial.new()
	_bahan_coret.shader = preload("res://shader/coret.gdshader")
	_bahan_coret.set_shader_parameter("refleksi", viewport_pantul.get_texture())
	kotak.material = _bahan_coret
	viewport_coret.add_child(kotak)
	RenderingServer.global_shader_parameter_set("refleksi_coret", viewport_coret.get_texture())
	_ukuran_coret()
	_mode_pantul()
	RenderingServer.global_shader_parameter_set("refleksi_aktif", pantulan)
	get_viewport().size_changed.connect(_ukuran_berubah)

	x = _sasaran()
	_tempatkan()


func _ukuran_viewport() -> Vector2:
	var v := get_viewport()
	return v.get_visible_rect().size if v else layar_dasar


func _ukuran_berubah() -> void:
	var baru := _ukuran_viewport()
	if baru == layar:
		return
	layar = baru
	viewport_pantul.size = _ukuran_pantul()
	_ukuran_coret()
	_atur(kamera, false)
	_atur(kamera_pantul, true)
	for i in _langit.size():
		_ukur_langit(_langit[i], i == 1)
	lompat()


func _ukuran_pantul() -> Vector2i:
	return Vector2i(layar / 2.0) if pantulan_setengah else Vector2i(layar)


func atur_pantulan_setengah(nyala: bool) -> void:
	pantulan_setengah = nyala
	viewport_pantul.size = _ukuran_pantul()
	_ukuran_coret()


func _ukuran_coret() -> void:
	if viewport_coret == null:
		return
	viewport_coret.size = viewport_pantul.size
	_bahan_coret.set_shader_parameter("langkah", 2 if pantulan_setengah else 1)


## Nyalakan/matikan pantulan aspal basah (viewport cermin ikut berhenti merender saat mati).
func atur_pantulan(nyala: bool) -> void:
	pantulan = nyala
	_mode_pantul()
	RenderingServer.global_shader_parameter_set("refleksi_aktif", nyala)


func atur_pantulan_30hz(nyala: bool) -> void:
	pantulan_30hz = nyala
	_mode_pantul()


func _mode_pantul() -> void:
	var mode := SubViewport.UPDATE_ALWAYS
	if not pantulan:
		mode = SubViewport.UPDATE_DISABLED
	elif pantulan_30hz:
		mode = SubViewport.UPDATE_ONCE
	viewport_pantul.render_target_update_mode = mode
	if viewport_coret:
		viewport_coret.render_target_update_mode = mode


func _atur(c: Camera3D, cermin: bool) -> void:
	c.projection = Camera3D.PROJECTION_FRUSTUM
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.near = 10.0
	c.far = 8000.0
	c.size = c.near * layar.y / jarak
	var geser := (layar.y / 2.0 - horizon_px) / jarak * c.near
	c.frustum_offset = Vector2(0.0, geser if cermin else -geser)


func _pasang_langit(c: Camera3D, cermin: bool) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "Langit"
	mi.mesh = QuadMesh.new()
	_ukur_langit(mi, cermin)
	mi.layers = LAPIS_LANGIT_PANTUL if cermin else LAPIS_LANGIT
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var bahan := ShaderMaterial.new()
	bahan.shader = preload("res://shader/langit.gdshader")
	bahan.set_shader_parameter("langit", langit)
	bahan.set_shader_parameter("kali", 0.8 if cermin else 1.0)
	mi.material_override = bahan
	c.add_child(mi)
	_langit.append(mi)


func _ukur_langit(mi: MeshInstance3D, cermin: bool) -> void:
	var d := 6000.0
	(mi.mesh as QuadMesh).size = layar / jarak * d
	var tengah := (layar.y / 2.0 - horizon_px) / jarak * d
	mi.position = Vector3(0.0, tengah if cermin else -tengah, -d)


func _sasaran() -> float:
	var tx := (target.global_position.x if target else 0.0) + depan
	# layar lebih lebar = tepi kiri/kanan lebih jauh dari pusat: persempit batas supaya ujung level tidak terlihat
	var lebih := maxf(0.0, layar.x - layar_dasar.x) / 2.0 * (jarak + z_tepi) / jarak
	var kiri := batas_kiri + lebih
	var kanan := batas_kanan - lebih
	if kiri > kanan:
		return (batas_kiri + batas_kanan) / 2.0
	return clampf(tx, kiri, kanan)


func _process(delta: float) -> void:
	x += (_sasaran() - x) * (1.0 - pow(1.0 - kehalusan, delta * 10.0))
	_tempatkan()
	# fase riak genangan (dulu sin(TIME * 10 * 2.6) di shader): dihitung di sini dan dibatasi 0..2pi supaya
	# shader lantai cukup memakai satu penjumlahan dan presisinya tidak turun setelah game lama berjalan
	_waktu += delta
	var t := _waktu * 10.0
	RenderingServer.global_shader_parameter_set("riak", Vector4(fmod(t * 2.6, TAU), fmod(t * 1.7, TAU),
			1.0 / maxf(viewport_pantul.size.x, 1.0), 0.0))
	if pantulan and pantulan_30hz:
		_frame_pantul += 1
		if _frame_pantul % 2 == 0:
			viewport_pantul.render_target_update_mode = SubViewport.UPDATE_ONCE
			viewport_coret.render_target_update_mode = SubViewport.UPDATE_ONCE


func _tempatkan() -> void:
	kamera.position = Vector3(x, tinggi, jarak)
	kamera_pantul.global_position = Vector3(x, -tinggi, jarak)


## Pindahkan kamera langsung ke sasaran (tanpa menyusul), misalnya setelah pemain dipindah.
func lompat() -> void:
	x = _sasaran()
	_tempatkan()
