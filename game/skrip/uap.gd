## Uap tipis yang naik dari panci kuah gerobak bakso.
extends CPUParticles3D

@export var warna := Color(0.85, 0.88, 0.95, 0.30)


func _ready() -> void:
	amount = 26
	lifetime = 2.6
	preprocess = 3.0
	emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	emission_box_extents = Vector3(7, 1, 3)
	direction = Vector3(0.15, 1, 0)
	spread = 18.0
	initial_velocity_min = 8.0
	initial_velocity_max = 14.0
	gravity = Vector3(2.5, 3.0, 0)          # naik pelan dan terbawa angin ke kanan
	damping_min = 1.0
	damping_max = 2.0
	angular_velocity_min = -40.0
	angular_velocity_max = 40.0
	scale_amount_min = 0.6
	scale_amount_max = 1.0
	var kurva := Curve.new()
	kurva.add_point(Vector2(0, 0.4))
	kurva.add_point(Vector2(1, 1.8))
	scale_amount_curve = kurva
	var g := Gradient.new()
	g.set_color(0, Color(warna.r, warna.g, warna.b, 0.0))
	g.set_color(1, Color(warna.r, warna.g, warna.b, 0.0))
	g.add_point(0.15, warna)
	g.add_point(0.6, Color(warna.r, warna.g, warna.b, warna.a * 0.5))
	color_ramp = g
	var q := QuadMesh.new()
	q.size = Vector2(9, 9)
	var bahan := StandardMaterial3D.new()
	bahan.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bahan.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bahan.vertex_color_use_as_albedo = true
	bahan.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	bahan.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	var tex := GradientTexture2D.new()
	tex.width = 8
	tex.height = 8
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	var gg := Gradient.new()
	gg.set_color(0, Color(1, 1, 1, 1))
	gg.set_color(1, Color(1, 1, 1, 0))
	tex.gradient = gg
	bahan.albedo_texture = tex
	bahan.disable_receive_shadows = true
	q.material = bahan
	mesh = q
	emitting = true
