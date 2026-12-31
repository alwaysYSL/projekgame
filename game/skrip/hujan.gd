## Hujan sebagai MultiMesh: garis air digerakkan seluruhnya oleh shader (tanpa biaya CPU per tetes).
extends MultiMeshInstance3D

@export var jumlah := 900
@export var benih := 9
@export_range(0.0, 1.0) var intensitas := 1.0:
	set(v):
		intensitas = v
		if material_override:
			material_override.set_shader_parameter("intensitas", v)


func _ready() -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	mm.mesh = q
	mm.instance_count = jumlah
	var rng := RandomNumberGenerator.new()
	rng.seed = benih
	for i in jumlah:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		mm.set_instance_custom_data(i, Color(rng.randf_range(-700, 700), rng.randf_range(0, 420), rng.randf_range(-230, 900), 0))
	mm.custom_aabb = AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5))
	multimesh = mm
	var bahan := ShaderMaterial.new()
	bahan.shader = preload("res://shader/hujan.gdshader")
	bahan.set_shader_parameter("intensitas", intensitas)
	material_override = bahan
