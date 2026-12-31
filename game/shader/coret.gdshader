// Garis cahaya memanjang di genangan: bagian terang pantulan dioles 24 piksel layar ke atas.
// Dihitung sekali per texel pantulan (di sini), bukan per piksel lantai, lalu dibaca shader lantai (refleksi_coret).
// Hasil dibagi 16 supaya muat di tekstur 8 bit.
shader_type canvas_item;

uniform sampler2D refleksi : filter_nearest;
uniform int langkah = 1;               // 2 = pantulan setengah resolusi: 12 sampel, tiap sampel mewakili 2 piksel

void fragment() {
	vec2 px = 1.0 / vec2(textureSize(refleksi, 0));
	float susut = langkah == 2 ? 0.912 * 0.912 : 0.912;
	float w = langkah == 2 ? 1.955 * 1.912 : 1.955;
	vec3 coret = vec3(0.0);
	for (int i = 0; i < 24 / langkah; i++) {
		vec3 r2 = texture(refleksi, UV + vec2(0.0, float(i) * px.y)).rgb;
		coret += max(r2 - 0.42, vec3(0.0)) * w;
		w *= susut;
	}
	COLOR = vec4(coret / 16.0, 1.0);
}
