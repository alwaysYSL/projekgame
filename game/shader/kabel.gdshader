// Kabel listrik: garis gelap tipis yang sedikit terkena cahaya lampu.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;

#include "res://shader/cahaya.gdshaderinc"

varying vec3 terang;              // cahaya di titik sudut ruas kabel

void vertex() {
	terang = cahaya(ke_py((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz), vec3(0.0, 0.0, -1.0), true, 0.0);
}

void fragment() {
	vec3 L = terang;
	ALBEDO = ke_linear(vec3(0.03, 0.03, 0.05) + clamp(L, vec3(0.0), vec3(2.0)) * 0.05);
	ALPHA = 0.92;
}
