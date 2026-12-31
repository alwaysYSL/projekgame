// Riak di genangan: dua lingkaran yang membesar lalu pudar. INSTANCE_CUSTOM.x = umur (0..1).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

#include "res://shader/cahaya.gdshaderinc"

varying vec3 pos_py;
varying vec2 lokal;
varying float umur;

void vertex() {
	lokal = VERTEX.xz;
	umur = INSTANCE_CUSTOM.x;
	pos_py = ke_py((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	float lebar = (JARAK_KAMERA + pos_py.z) / JARAK_KAMERA * 0.5;
	float r = length(lokal);
	float r1 = 1.5 + umur * 13.0;
	float r2 = max(0.0, umur - 0.3) * 9.0;
	float cincin = step(abs(r - r1), lebar) * (1.0 - umur) + step(abs(r - r2), lebar) * (1.0 - umur) * 0.6 * step(0.3, umur);
	float a = (140.0 / 255.0) * cincin;
	vec3 L = cahaya(pos_py, vec3(0.0, 1.0, 0.0), false, TIME * 10.0);
	ALBEDO = ke_linear(a * (0.12 + clamp(L, vec3(0.0), vec3(2.0)) * 0.4) * vec3(0.8, 0.9, 1.05));
}
