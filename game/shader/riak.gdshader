// Riak di genangan: dua lingkaran yang membesar lalu pudar. INSTANCE_CUSTOM.x = geseran umur (umur = pecahan dari fase + geseran).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

#include "res://shader/cahaya.gdshaderinc"

uniform float fase = 0.0;         // 0..1, maju satu putaran per umur butir (dari percikan.gd)

varying vec3 pos_py;
varying vec3 terang;              // cahaya di titik sudut (petak riak 34 x 34 unit)
varying vec2 lokal;
varying float umur;

void vertex() {
	lokal = VERTEX.xz;
	umur = fract(fase + INSTANCE_CUSTOM.x);
	pos_py = ke_py((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	terang = cahaya(pos_py, vec3(0.0, 1.0, 0.0), false, 0.0);
}

void fragment() {
	float lebar = (JARAK_KAMERA + pos_py.z) / JARAK_KAMERA * 0.5;
	float r = length(lokal);
	float r1 = 1.5 + umur * 13.0;
	float r2 = max(0.0, umur - 0.3) * 9.0;
	float cincin = step(abs(r - r1), lebar) * (1.0 - umur) + step(abs(r - r2), lebar) * (1.0 - umur) * 0.6 * step(0.3, umur);
	if (cincin <= 0.0) {
		discard;                          // di luar cincin: tidak menambah apa pun, lewati hitungan lampu
	}
	float a = (140.0 / 255.0) * cincin;
	vec3 L = terang;
	ALBEDO = ke_linear(a * (0.12 + clamp(L, vec3(0.0), vec3(2.0)) * 0.4) * vec3(0.8, 0.9, 1.05));
}
