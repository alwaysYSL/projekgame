// Isi bersama shader dunia. Tiga varian, masing-masing hanya membawa kode yang ia pakai:
//   dunia.gdshader  = dinding, atap, papan diam (jenis 1 dan 2)
//   lantai.gdshader = #define LANTAI: lantai datar basah (kilau lampu, genangan, pantulan, bayangan kontak)
//   tokoh.gdshader  = #define TOKOH: sprite beranimasi (lembar frame, cermin, layar HP menyala, cahaya tepi)
//
// Cahaya lampu dinding dan lantai dihitung per titik sudut (vertex) lalu diratakan ke piksel. urut_gambar.gd memecah
// setiap bidang menjadi kotak kecil sekitar 8 piksel layar saat main, dan cahaya lampu meredup halus, jadi hasilnya
// hampir sama dengan per piksel. GPU HP tidak lagi menghitung semua lampu untuk setiap piksel setiap lapisan
// (di Mali-G52 sekitar 13 ms per frame), dan shader piksel jadi cukup kecil untuk 32 register.
// Kilau lantai basah (pangkat 70, tajam) dan bayangan kontak tetap per piksel. Tokoh tetap per piksel (luasnya kecil).
// Di editor bidang belum dipecah, jadi cahaya lampu di sana kasar (hanya 4 sudut per bidang).
//
// Tekstur pantulan hanya diikat di shader lantai: di renderer Mobile, tekstur yang sedang menjadi target
// render tidak boleh sekaligus dibaca oleh bahan yang digambar ke target itu.

#include "res://shader/cahaya.gdshaderinc"

global uniform int mode_uji;           // diagnosa panel debug: 1 = hanya tekstur, 2 = lantai tanpa basah

uniform sampler2D tekstur : filter_nearest, repeat_disable;
uniform sampler2D emisi : filter_nearest, repeat_disable, hint_default_black;
uniform int jenis = 1;                 // 1 = permukaan, 2 = billboard/sprite, 3 = lantai
uniform bool dua_sisi = false;
uniform float goyang = 0.0;            // > 0: bagian bawah bidang bergoyang tertiup angin (jemuran)

#ifndef TOKOH
varying vec3 cahaya_v;         // cahaya lampu di titik sudut (tanpa cahaya sekitar)
#endif

#ifdef LANTAI
global uniform sampler2D refleksi : filter_nearest;
global uniform sampler2D refleksi_coret : filter_nearest;   // garis cahaya memanjang, dihitung kamera.gd (/16)
global uniform bool refleksi_aktif;
global uniform vec4 riak;
global uniform sampler2D genangan : filter_nearest, repeat_enable;
uniform float basah = 0.0;             // kebasahan dasar lantai (ditambah peta genangan)
#endif

#ifdef TOKOH
uniform bool emisi_layar_hp = false;   // piksel (196, 232, 255) menyala
uniform int jumlah_frame = 1;          // lembar frame horizontal
uniform int frame_ke = 0;
uniform bool balik = false;            // cermin horizontal
uniform float sorot = 0.0;             // > 0: cahaya tepi (rim light) supaya tokoh menonjol dari latar
uniform vec3 warna_sorot = vec3(0.62, 0.74, 1.0);
#endif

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
#ifndef TOKOH
#ifdef LANTAI
	cahaya_v = cahaya_lampu(ke_py(pos_dunia), vec3(0.0, 1.0, 0.0), false);
#else
	cahaya_v = cahaya_lampu(ke_py(pos_dunia), jenis == 2 ? vec3(0.0, 0.0, -1.0) : ke_py(nrm_dunia), jenis == 2);
#endif
#endif
}

void fragment() {
	if (!dua_sisi && !FRONT_FACING) {
		discard;
	}
	vec2 uv = UV;
#ifdef TOKOH
	if (balik) {
		uv.x = 1.0 - uv.x;
	}
	uv.x = (clamp(uv.x, 0.0, 0.9999) + float(frame_ke)) / float(jumlah_frame);
#endif
	if (texture(tekstur, uv).a * 255.0 <= 110.0) {
		discard;
	}
	vec3 P = ke_py(pos_dunia);
	vec3 c;
	if (mode_uji == 1) {
		vec3 t1 = texture(tekstur, uv).rgb;
		c = t1 * t1;
		ALBEDO = c;
	} else {
#ifdef LANTAI
		// lantai datar: N = (0, 1, 0)
		vec3 V = ke_py(CAMERA_POSITION_WORLD) - P;
		vec3 v = V * inversesqrt(dot(V, V));
		bool kering = mode_uji == 2;
		ivec4 g = sel_grid(P);
		vec3 L = (cahaya_v + AMBIEN) * bayangan_lantai(P, g);
#else
		vec3 N = jenis == 2 ? vec3(0.0, 0.0, -1.0) : ke_py(nrm_dunia);
#ifdef TOKOH
		vec3 L = cahaya_lampu(P, N, jenis == 2) + cahaya_sekitar(N);
#else
		vec3 L = cahaya_v + cahaya_sekitar(N);
#endif
#endif
		vec4 tx = texture(tekstur, uv);
		float e = texture(emisi, uv).r;
#ifdef TOKOH
		if (emisi_layar_hp && all(lessThan(abs(tx.rgb * 255.0 - vec3(196.0, 232.0, 255.0)), vec3(0.6)))) {
			e = 1.0;
		}
#endif
		c = tx.rgb * (L * (1.0 - e) + e * 1.25);
#ifdef TOKOH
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
#endif
		c = mix(c, WARNA_KABUT, kabut(P.z));
#ifdef LANTAI
		if (!kering) {
			float wet = clamp(basah + texture(genangan, (floor(vec2(P.x, P.z * 2.0)) + 0.5)
					* vec2(1.0 / 1800.0, 1.0 / 800.0)).r * 0.85, 0.0, 1.0);
			float cosv = abs(v.y);
			float k = wet * clamp(0.42 + 0.58 * (1.0 - cosv) * (1.0 - cosv), 0.0, 1.0);
			if (refleksi_aktif) {
				// riak air menggeser pantulan ke samping
				// riak.xy = fase waktu (TIME * 10 * 2.6 dan * 1.7, dibatasi 0..2pi di CPU), riak.z = 1 / lebar pantulan
				float amp = 1.2 + clamp((P.z + 250.0) * (1.0 / 300.0), 0.0, 3.0);
				float ox = trunc(sin(P.z * 0.55 + riak.x) * amp + sin(P.x * 0.21 - riak.y) * 0.8) * 0.5;
				vec2 ruv = vec2(SCREEN_UV.x + ox * riak.z, 1.0 - SCREEN_UV.y);
				vec3 refl = texture(refleksi, ruv).rgb;
				// garis cahaya memanjang: bagian terang pantulan dioles ke arah kamera (24 piksel layar ke atas)
				vec3 coret = texture(refleksi_coret, ruv).rgb * 16.0;
				float bawah = clamp((SCREEN_UV.y - 0.78) * (1.0 / 0.22), 0.0, 1.0);
				c = c * (1.0 - k * 0.8) + refl * k * vec3(1.0, 1.04, 1.16)
						+ coret * k * (0.05 + 0.05 * bawah) * vec3(1.0, 0.95, 0.9);
			}
			c += kilau_lantai(P, v, g) * wet * vec3(1.0, 0.86, 0.64);
		}
#endif
		ALBEDO = ke_linear(c);
	}
}
