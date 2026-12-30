// Kabel listrik: garis gelap tipis yang sedikit terkena cahaya lampu.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;

#include "res://shader/cahaya.gdshaderinc"

varying vec3 pos_py;

void vertex() {
	pos_py = ke_py((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec3 L = cahaya(pos_py, vec3(0.0, 0.0, -1.0), true, TIME * 10.0);
	ALBEDO = ke_linear(vec3(0.03, 0.03, 0.05) + clamp(L, vec3(0.0), vec3(2.0)) * 0.05);
	ALPHA = 0.92;
}
