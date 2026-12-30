// Riak air hujan di lantai: lingkaran yang membesar lalu pudar. INSTANCE_CUSTOM.x = geser fase.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

#include "res://shader/cahaya.gdshaderinc"

varying vec3 pos_py;
varying vec2 lokal;
varying float fase;

void vertex() {
	lokal = VERTEX.xz;
	fase = mod(TIME * 10.0 + INSTANCE_CUSTOM.x, 14.0);
	pos_py = ke_py((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	float rad = 2.0 + fase * 1.5;
	float lebar = (JARAK_KAMERA + pos_py.z) / JARAK_KAMERA * 0.5;
	float cincin = step(abs(length(lokal) - rad), lebar);
	float percik = step(fase, 1.5) * step(length(lokal), lebar * 1.5);
	float a = (120.0 / 255.0) * (1.0 - fase / 14.0) * cincin + 0.6 * percik;
	vec3 L = cahaya(pos_py, vec3(0.0, 1.0, 0.0), false, TIME * 10.0);
	ALBEDO = ke_linear(a * (0.12 + clamp(L, vec3(0.0), vec3(2.0)) * 0.35) * vec3(0.8, 0.9, 1.05));
}
