// Cipratan tetes hujan: beberapa butir air memantul ke atas lalu jatuh, lalu hilang.
// Quad tegak menghadap kamera; INSTANCE_CUSTOM.x = geseran umur (umur = pecahan dari fase + geseran), .y = benih acak.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

#include "res://shader/cahaya.gdshaderinc"

uniform float fase = 0.0;         // 0..1, maju satu putaran per umur butir (dari percikan.gd)

varying vec3 pos_py;
varying vec3 terang;              // cahaya di titik sudut (petak cipratan hanya 16 x 12 unit)
varying vec2 lokal;
varying float umur;
varying float benih;

void vertex() {
	lokal = VERTEX.xy;                    // 0 di dasar, satuan dunia
	umur = fract(fase + INSTANCE_CUSTOM.x);
	benih = INSTANCE_CUSTOM.y;
	pos_py = ke_py((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	terang = cahaya(pos_py, vec3(0.0, 0.0, -1.0), true, 0.0);
}

void fragment() {
	float px = (JARAK_KAMERA + pos_py.z) / JARAK_KAMERA;      // 1 piksel layar dalam satuan dunia
	float a = 0.0;
	float t = umur * 0.32;                                    // detik
	for (int i = 0; i < 5; i++) {
		float fi = float(i);
		float sudut = (fi - 2.0) * 0.42 + (fract(benih * 7.3 + fi * 0.37) - 0.5) * 0.3;
		float laju = 26.0 + 14.0 * fract(benih * 3.1 + fi * 0.71);
		vec2 p = vec2(sin(sudut) * laju * t, cos(sudut) * laju * t - 160.0 * t * t);
		if (p.y < 0.0) {
			continue;
		}
		vec2 d = abs(lokal - p);
		a += step(d.x, px * 0.6) * step(d.y, px * 0.9);
	}
	float mahkota = step(umur, 0.25) * step(abs(lokal.y - px * 0.5), px * 0.6) * step(abs(lokal.x), px * (1.0 + umur * 10.0));
	a = min(1.0, a + mahkota * 0.7) * (1.0 - umur * 0.6);
	if (a <= 0.0) {
		discard;                          // piksel kosong: lewati hitungan lampu
	}
	vec3 L = terang;
	ALBEDO = ke_linear(a * (0.16 + clamp(L, vec3(0.0), vec3(2.0)) * 0.45) * vec3(0.82, 0.9, 1.05));
}
