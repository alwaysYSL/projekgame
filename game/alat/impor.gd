## Membangun adegan Godot dari data/adegan.json (hasil buat_v3.py).
## Jalankan dari folder game/:
##   godot --headless --import
##   godot --headless --script res://alat/impor.gd            # buat ulang adegan/dunia.tscn
##   godot --headless --script res://alat/impor.gd -- --utama # juga buat ulang adegan/utama.tscn
## dunia.tscn selalu ditimpa (isinya dari Python). utama.tscn hanya dibuat jika belum ada
## atau diminta dengan --utama, supaya suntingan Anda di sana tidak hilang.
extends SceneTree

const DATA := "res://data/adegan.json"
const DUNIA := "res://adegan/dunia.tscn"
const UTAMA := "res://adegan/utama.tscn"

const LAPIS_DUNIA := 1
const LAPIS_LANTAI := 2
const LAPIS_EFEK := 16

const SHADER_DUNIA := "res://shader/dunia.gdshader"
const SHADER_KABEL := "res://shader/kabel.gdshader"
const SHADER_RIAK := "res://shader/riak.gdshader"

var _bahan := {}


func _init() -> void:
	var d = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	if not d is Dictionary:
		push_error("Tidak bisa membaca " + DATA)
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute("res://adegan")
	_simpan(_bangun_dunia(d), DUNIA)
	if "--utama" in OS.get_cmdline_user_args() or not FileAccess.file_exists(UTAMA):
		_simpan(_bangun_utama(d), UTAMA)
	quit()


# ------------------------------------------------------------------ bantu
static func g(v: Array) -> Vector3:
	return Vector3(v[0], v[1], -v[2])


func _simpan(root: Node, path: String) -> void:
	_milik(root, root)
	var ps := PackedScene.new()
	var err := ps.pack(root)
	if err == OK:
		err = ResourceSaver.save(ps, path)
	print("%s: %s" % [path, "tersimpan" if err == OK else "GAGAL %d" % err])
	root.free()


func _milik(n: Node, root: Node) -> void:
	for c in n.get_children():
		c.owner = root
		if c.scene_file_path.is_empty():
			_milik(c, root)


func _node(nama: String, induk: Node, kelas := "Node3D", skrip := "") -> Node:
	var n: Node = ClassDB.instantiate(kelas)
	if skrip != "":
		n.set_script(load(skrip))
	n.name = nama
	induk.add_child(n)
	return n


func _bahan_untuk(q: Dictionary) -> ShaderMaterial:
	var kunci := "%s|%s|%s|%s" % [q.tekstur, q.jenis, q.basah, q.dua_sisi]
	if _bahan.has(kunci):
		return _bahan[kunci]
	var m := ShaderMaterial.new()
	m.shader = load(SHADER_DUNIA)
	m.set_shader_parameter("tekstur", load("res://data/tekstur/" + q.tekstur))
	if q.emisi:
		m.set_shader_parameter("emisi", load("res://data/tekstur/" + q.tekstur.replace(".png", "_emisi.png")))
	m.set_shader_parameter("jenis", {"permukaan": 1, "billboard": 2, "lantai": 3}[q.jenis])
	m.set_shader_parameter("basah", q.basah)
	m.set_shader_parameter("dua_sisi", q.dua_sisi)
	_bahan[kunci] = m
	return m


func _quad_mesh(q: Dictionary) -> Array:
	var p0 := g(q.p0)
	var eu := g(q.eu)
	var ev := g(q.ev)
	var n := -eu.cross(ev).normalized()     # normal versi Python (eu x ev) setelah sumbu z dibalik
	var tengah := p0 + eu * 0.5 + ev * 0.5
	var c := [p0 - tengah, p0 + eu - tengah, p0 + eu + ev - tengah, p0 + ev - tengah]
	var uv := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	var urut := [0, 1, 2, 0, 2, 3]
	# Godot: sisi depan = searah jarum jam dilihat dari depan
	if (c[1] - c[0]).cross(c[2] - c[0]).dot(n) > 0.0:
		urut = [0, 2, 1, 0, 3, 2]
	var v := PackedVector3Array()
	var nn := PackedVector3Array()
	var t := PackedVector2Array()
	for i in urut:
		v.append(c[i])
		nn.append(n)
		t.append(uv[i])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nn
	arr[Mesh.ARRAY_TEX_UV] = t
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return [mesh, tengah]


# ------------------------------------------------------------------ dunia (statis, dari Python)
func _bangun_dunia(d: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = "Dunia"
	_node("Pencahayaan", root, "Node", "res://skrip/pencahayaan.gd")

	var bidang := _node("Bidang", root)
	for i in d.quads.size():
		var q: Dictionary = d.quads[i]
		var hasil := _quad_mesh(q)
		var mi := _node("%03d_%s" % [i, q.jenis], bidang, "MeshInstance3D") as MeshInstance3D
		mi.mesh = hasil[0]
		mi.position = hasil[1]
		mi.material_override = _bahan_untuk(q)
		mi.layers = LAPIS_LANTAI if q.jenis == "lantai" else LAPIS_DUNIA
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var lampu := _node("Lampu", root)
	for i in d.lampu.size():
		var l: Dictionary = d.lampu[i]
		var n := _node("lampu_%02d" % i, lampu, "Node3D", "res://skrip/lampu.gd")
		n.position = g(l.pos)
		n.set("warna", Color(l.warna[0], l.warna[1], l.warna[2]))
		n.set("jangkauan", l.jangkauan)
		n.set("energi", l.energi)
		n.set("kedip", l.kedip)

	var bayang := _node("Bayangan", root)
	for i in d.bayangan.size():
		var b: Dictionary = d.bayangan[i]
		var n := _node("bayangan_%02d" % i, bayang, "Node3D", "res://skrip/bayangan.gd")
		n.position = Vector3(b.x, 0, -b.z)
		n.set("rx", b.rx)
		n.set("rz", b.rz)
		n.set("kuat", b.kuat)

	_kabel(d, root)
	_warga(d, root)
	_riak(d, root)
	return root


func _kabel(d: Dictionary, root: Node) -> void:
	var v := PackedVector3Array()
	for k in d.kabel:
		var titik: Array = k.titik
		for i in titik.size() - 1:
			v.append(g(titik[i]))
			v.append(g(titik[i + 1]))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arr)
	var mi := _node("Kabel", root, "MeshInstance3D") as MeshInstance3D
	mi.mesh = mesh
	var m := ShaderMaterial.new()
	m.shader = load(SHADER_KABEL)
	mi.material_override = m
	mi.layers = LAPIS_EFEK
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _warga(d: Dictionary, root: Node) -> void:
	var induk := _node("Warga", root)
	for i in d.warga.size():
		var w: Dictionary = d.warga[i]
		var s := _node("%02d_%s" % [i, w.animasi], induk, "MeshInstance3D", "res://skrip/sprite_anim.gd")
		s.position = Vector3(w.x, w.y, -w.z)
		s.set("animasi", w.animasi)
		s.set("fps", w.fps)
		s.set("frame_mulai", w.mulai)
		s.set("balik", w.balik)
		if w.bayangan > 0:
			var b := _node("Bayangan", s, "Node3D", "res://skrip/bayangan.gd")
			b.position = Vector3(0, 0, -1)
			b.set("kuat", w.bayangan)


func _riak(d: Dictionary, root: Node) -> void:
	var lantai := []
	var total := 0.0
	for q in d.quads:
		if q.jenis == "lantai":
			var luas := g(q.eu).cross(g(q.ev)).length()
			lantai.append([q, luas])
			total += luas
	var rng := RandomNumberGenerator.new()
	rng.seed = 1000
	var titik := []
	var coba := 0
	while titik.size() < 160 and coba < 200000:
		coba += 1
		var r := rng.randf() * total
		var q: Dictionary = lantai[-1][0]
		for e in lantai:
			r -= e[1]
			if r <= 0.0:
				q = e[0]
				break
		var p := g(q.p0) + g(q.eu) * rng.randf() + g(q.ev) * rng.randf()
		var z := -p.z
		if p.x < -300.0 or p.x > 2400.0 or z > 900.0 or z < -220.0:
			continue
		if rng.randf() > pow(360.0 / (360.0 + z), 2.0):     # lebih rapat di dekat kamera
			continue
		titik.append(p)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var pm := PlaneMesh.new()
	pm.size = Vector2(48, 48)
	mm.mesh = pm
	mm.instance_count = titik.size()
	for i in titik.size():
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, titik[i] + Vector3(0, 0.3, 0)))
		mm.set_instance_custom_data(i, Color(rng.randf() * 14.0, 0, 0, 0))
	var mmi := _node("Riak", root, "MultiMeshInstance3D") as MultiMeshInstance3D
	mmi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load(SHADER_RIAK)
	mmi.material_override = m
	mmi.layers = LAPIS_EFEK
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


# ------------------------------------------------------------------ utama (gameplay)
func _sprite(nama: String, induk: Node, animasi := "", lembar := "", skala := 1.0) -> Node:
	var s := _node(nama, induk, "MeshInstance3D", "res://skrip/sprite_anim.gd")
	if lembar != "":
		s.set("lembar", load(lembar))
	else:
		s.set("animasi", animasi)
	s.set("skala", skala)
	return s


func _lampu(nama: String, induk: Node, pos: Vector3, warna: Color, jangkauan: float, energi: float) -> void:
	var l := _node(nama, induk, "Node3D", "res://skrip/lampu.gd")
	l.position = pos
	l.set("warna", warna)
	l.set("jangkauan", jangkauan)
	l.set("energi", energi)


func _bayangan(induk: Node, pos: Vector3, rx: float, rz: float, kuat: float) -> void:
	var b := _node("Bayangan", induk, "Node3D", "res://skrip/bayangan.gd")
	b.position = pos
	b.set("rx", rx)
	b.set("rz", rz)
	b.set("kuat", kuat)


func _bangun_utama(d: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = "Utama"
	root.set_script(load("res://skrip/utama.gd"))
	var aspal: float = d.jalan.aspal_y
	var simpang: Array = d.info.simpang
	var kend: Dictionary = d.kendaraan

	var dunia := (ResourceLoader.load(DUNIA, "", ResourceLoader.CACHE_MODE_REPLACE) as PackedScene).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	root.add_child(dunia)

	var we := _node("Lingkungan", root, "WorldEnvironment") as WorldEnvironment
	we.environment = _lingkungan()

	var pemain := _node("Pemain", root, "Node3D", "res://skrip/pemain.gd")
	_sprite("Sprite", pemain, "mc_diam_34")
	_bayangan(pemain, Vector3(0, 0, -1), 15, 6, 0.55)

	var ibu := _node("IbuPayung", root, "Node3D", "res://skrip/pejalan.gd")
	ibu.position = Vector3(1320, 0, -34)
	var s := _sprite("Sprite", ibu, "ibu_payung_jalan")
	s.set("balik", true)
	s.set("fps", 10.0)
	_bayangan(ibu, Vector3(0, 0, -1), 15, 6, 0.55)

	var m1 := _node("MotorSimpang", root, "Node3D", "res://skrip/kendaraan.gd")
	m1.set("mode", 0)
	m1.set("kecepatan", 110.0)
	m1.set("jeda", 1.3)
	m1.set("x_jalur", simpang[0] + 80.0)
	_sprite("Sprite", m1, "", "res://data/" + kend.motor_depan, kend.skala_motor_depan)
	_lampu("LampuDepan", m1, Vector3(0, 30.0 - aspal, 14), Color(1.0, 0.95, 0.82), 260, 1.8)

	var m2 := _node("MotorJalan", root, "Node3D", "res://skrip/kendaraan.gd")
	m2.set("mode", 1)
	m2.set("kecepatan", 160.0)
	m2.set("tunda", 6.0)
	m2.set("jeda", 4.0)
	var mt := _sprite("Motor", m2, "", "res://data/" + kend.motor_samping, kend.skala_motor_samping)
	mt.set("balik", true)
	var pg := _sprite("Pengendara", m2, kend.pengendara.get_basename().rsplit("_", true, 1)[0])
	pg.position = Vector3(6, 20, -1)
	pg.set("balik", true)
	_lampu("LampuDepan", m2, Vector3(-60, 30.0 - aspal, 10), Color(1.0, 0.95, 0.85), 240, 1.6)
	_bayangan(m2, Vector3(0, 0, -2), 40, 8, 0.5)

	var hujan := _node("Hujan", root, "MultiMeshInstance3D", "res://skrip/hujan.gd") as MultiMeshInstance3D
	hujan.layers = LAPIS_EFEK
	hujan.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var kam := _node("Kamera", root, "Node3D", "res://skrip/kamera.gd")
	kam.set("target", pemain)
	var akhir_x: float = d.info.end
	kam.set("batas_kanan", akhir_x - 410.0)    # tepi kanan layar (di z 100) tetap di dalam bangunan terakhir
	pemain.set("batas_kanan", akhir_x - 130.0)

	var akhir := _node("Akhir", root, "CanvasLayer") as CanvasLayer
	var layar := _node("Layar", akhir, "ColorRect") as ColorRect
	layar.set_anchors_preset(Control.PRESET_FULL_RECT)
	layar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bahan := ShaderMaterial.new()
	bahan.shader = load("res://shader/akhir.gdshader")
	layar.material = bahan
	return root


func _lingkungan() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.BLACK
	e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	e.glow_enabled = true
	# level 2-6 (indeks 1-5) mendekati blur 2, 7, dan 20 piksel di mesin.py
	var level := [0.0, 0.5, 0.5, 0.55, 0.55, 0.45, 0.0]
	for i in level.size():
		e.set_glow_level(i, level[i])
	e.glow_normalized = false
	e.glow_intensity = 1.0
	e.glow_strength = 1.0
	e.glow_bloom = 0.0
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	e.glow_hdr_threshold = 0.35       # piksel mulai bersinar (linear)
	e.glow_hdr_scale = 0.5            # lebar transisi di atas ambang
	return e
