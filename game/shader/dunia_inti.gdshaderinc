// Isi bersama dunia.gdshader dan lantai.gdshader. LANTAI = bidang lantai yang membaca tekstur pantulan.
// OPAK = bidang yang teksturnya tidak punya piksel transparan: tanpa discard (sisi belakang dibuang lewat cull_back),
// supaya GPU HP bisa membuang piksel yang tertutup sebelum shader berjalan (discard mematikan kemampuan itu di Mali).
// Tekstur pantulan hanya diikat di shader lantai: di renderer Mobile, tekstur yang sedang menjadi target
// render tidak boleh sekaligus dibaca oleh bahan yang digambar ke target itu.

#include "res://shader/cahaya.gdshaderinc"

#ifdef LANTAI
global uniform sampler2D refleksi : filter_nearest;
#endif
global uniform bool refleksi_aktif;
global uniform int mode_uji;           // diagnosa panel debug: 1 = hanya tekstur (tanpa cahaya, kabut, lantai basah), 2 = tanpa lantai basah
global uniform sampler2D genangan : filter_nearest, repeat_enable;

uniform sampler2D tekstur : filter_nearest, repeat_disable;
uniform sampler2D emisi : filter_nearest, repeat_disable, hint_default_black;
uniform int jenis = 1;                 // 1 = permukaan, 2 = billboard/sprite, 3 = lantai
uniform float basah = 0.0;             // kebasahan dasar lantai (ditambah peta genangan)
uniform bool dua_sisi = false;
uniform bool emisi_layar_hp = false;   // sprite: piksel (196, 232, 255) menyala
uniform int jumlah_frame = 1;          // sprite sheet horizontal
uniform int frame_ke = 0;
uniform bool balik = false;            // cermin horizontal
uniform float goyang = 0.0;            // > 0: bagian bawah bidang bergoyang tertiup angin (jemuran)
uniform float sorot = 0.0;             // > 0: cahaya tepi (rim light) supaya tokoh menonjol dari latar
uniform vec3 warna_sorot = vec3(0.62, 0.74, 1.0);

varying vec3 pos_dunia;
varying vec3 nrm_dunia;

void vertex() {
	if (goyang > 0.0) {
		vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		float hembus = 0.6 + 0.4 * sin(TIME * 0.7 + w.x * 0.01);
		float gerak = sin(TIME * 2.3 + w.x * 0.09) + 0.35 * sin(TIME * 5.1 + w.x * 0.21);
		VERTEX.x += gerak * goyang * hembus * UV.y;
		VERTEX.z += 0.4 * gerak * goyang * UV.y;
	}
	pos_dunia = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	nrm_dunia = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

// Texel (floor(x), floor(2z)) dengan pengulangan dari sampler (repeat), bukan modulo bilangan bulat
// (modulo bilangan bulat di GPU HP diemulasi dengan banyak instruksi).
float peta_genangan(vec3 P) {
	vec2 ij = floor(vec2(P.x, P.z * 2.0)) + 0.5;
	return texture(genangan, ij * vec2(1.0 / 1800.0, 1.0 / 800.0)).r * 0.85;
}

void fragment() {
#ifndef OPAK
	if (!dua_sisi && !FRONT_FACING) {
		discard;
	}
#endif
	vec2 uv = UV;
	if (balik) {
		uv.x = 1.0 - uv.x;
	}
	uv.x = (clamp(uv.x, 0.0, 0.9999) + float(frame_ke)) / float(jumlah_frame);
	vec4 tx = texture(tekstur, uv);
#ifndef OPAK
	if (tx.a * 255.0 <= 110.0) {
		discard;
	}
#endif
	if (mode_uji == 1) {
		ALBEDO = tx.rgb * tx.rgb;
	} else {
	float e = texture(emisi, uv).r;
	if (emisi_layar_hp && all(lessThan(abs(tx.rgb * 255.0 - vec3(196.0, 232.0, 255.0)), vec3(0.6)))) {
		e = 1.0;
	}
	float t = TIME * 10.0;               // pratinjau Python berjalan 10 fps
	vec3 P = ke_py(pos_dunia);
	vec3 N = jenis == 2 ? vec3(0.0, 0.0, -1.0) : ke_py(nrm_dunia);
	float kilau = 0.0;
	vec3 L;
	bool lantai_basah = jenis == 3 && mode_uji != 2;
	if (lantai_basah) {
		L = cahaya_lantai(P, N, ke_py(CAMERA_POSITION_WORLD), kilau) * bayangan_lantai(P);
	} else {
		L = cahaya(P, N, jenis == 2, t);
	}
	vec3 c = tx.rgb * (L * (1.0 - e) + e * 1.25);
	if (sorot > 0.0) {
		// cahaya tepi lembut: hanya tepi atas dan samping yang tersentuh cahaya sekitar, memudar 2 texel ke dalam,
		// warnanya mengikuti cahaya di tempat itu (bukan garis outline yang seragam)
		vec2 px = 1.0 / vec2(textureSize(tekstur, 0));
		float fw = 1.0 / float(jumlah_frame);
		float f0 = float(frame_ke) * fw;
		float tepi = 0.0;
		vec2 arah[3] = vec2[](vec2(0.0, -1.0), vec2(-1.0, 0.0), vec2(1.0, 0.0));
		float bobot[3] = float[](1.0, 0.55, 0.55);
		for (int i = 0; i < 3; i++) {
			for (int j = 1; j <= 2; j++) {
				vec2 q = uv + arah[i] * px * float(j);
				bool luar = q.x < f0 || q.x > f0 + fw || q.y < 0.0 || q.y > 1.0;
				if (luar || texture(tekstur, q).a * 255.0 <= 110.0) {
					tepi = max(tepi, bobot[i] * (j == 1 ? 1.0 : 0.4));
				}
			}
		}
		float terang = clamp(dot(L, vec3(0.33)), 0.0, 1.5);
		vec3 warna = mix(warna_sorot, L / max(max(L.r, max(L.g, L.b)), 0.05), 0.6);
		c += tepi * sorot * warna * (0.18 + 0.5 * tx.rgb) * (0.5 + 1.1 * terang);
		c += tx.rgb * 0.06 * sorot;          // angkat sedikit bayangan gelap supaya siluet tetap terbaca
	}
	c = mix(c, WARNA_KABUT, kabut(P.z));

	if (lantai_basah) {
		vec3 C = ke_py(CAMERA_POSITION_WORLD);
		float wet = clamp(basah + peta_genangan(P), 0.0, 1.0);
		vec3 V = C - P;
		float cosv = abs(V.y) * inversesqrt(dot(V, V) + 1e-6);
		float fres = clamp(0.42 + 0.58 * (1.0 - cosv) * (1.0 - cosv), 0.0, 1.0);
		float k = wet * fres;
#ifdef LANTAI
		if (refleksi_aktif) {
			// riak air menggeser pantulan ke samping
			float amp = 1.2 + clamp((P.z + 250.0) / 300.0, 0.0, 3.0);
			float ox = trunc(sin(P.z * 0.55 + t * 2.6) * amp + sin(P.x * 0.21 - t * 1.7) * 0.8) * 0.5;
			vec2 px = 1.0 / vec2(textureSize(refleksi, 0));
			vec2 ruv = vec2(SCREEN_UV.x + ox * px.x, 1.0 - SCREEN_UV.y);
			vec3 refl = texture(refleksi, ruv).rgb;
			c = c * (1.0 - k * 0.8) + refl * k * vec3(1.0, 1.04, 1.16);
			// garis cahaya memanjang: bagian terang pantulan dioles ke arah kamera
			// 24 piksel layar ke atas. Pantulan setengah resolusi: 12 sampel, tiap sampel mewakili 2 piksel.
			int langkah = textureSize(refleksi, 0).y * 3 / 2 < int(VIEWPORT_SIZE.y) ? 2 : 1;
			float susut = langkah == 2 ? 0.912 * 0.912 : 0.912;
			vec3 coret = vec3(0.0);
			float w = langkah == 2 ? 1.955 * 1.912 : 1.955;
			for (int i = 0; i < 24 / langkah; i++) {
				vec3 r2 = texture(refleksi, ruv + vec2(0.0, float(i) * px.y)).rgb;
				coret += max(r2 - 0.42, vec3(0.0)) * w;
				w *= susut;
			}
			float bawah = clamp((SCREEN_UV.y - 0.78) / 0.22, 0.0, 1.0);
			c += coret * k * (0.05 + 0.05 * bawah) * vec3(1.0, 0.95, 0.9);
		}
#endif
		c += kilau * wet * vec3(1.0, 0.86, 0.64);
	}
	ALBEDO = ke_linear(c);
	}
}
