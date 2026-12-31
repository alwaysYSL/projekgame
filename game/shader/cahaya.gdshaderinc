// Pencahayaan bersama, meniru mesin.py (perender pratinjau Python) supaya hasil Godot sama dengan pratinjau.
// Semua hitungan memakai koordinat "py": x kanan, y atas, z menjauh dari kamera (z Godot dibalik).
// Warna dihitung dalam ruang sRGB seperti Python, lalu diubah ke linear tepat sebelum ditulis ke ALBEDO.

// Data lampu dan bayangan diisi oleh skrip/pencahayaan.gd setiap frame:
// baris 0 = posisi xyz + jangkauan, baris 1 = warna rgb + energi, baris 2 = kedip,
// baris 3 = bayangan x, z, rx, rz, baris 4 = kekuatan bayangan.
global uniform sampler2D lampu_data : filter_nearest;
global uniform int lampu_jumlah;
global uniform int bayangan_jumlah;

const vec3 AMBIEN = vec3(0.30, 0.35, 0.56);
const vec3 WARNA_KABUT = vec3(0.12, 0.13, 0.22);
const float JARAK_KAMERA = 360.0;      // D: jarak kamera ke bidang z = 0

vec3 ke_py(vec3 g) {
	return vec3(g.x, g.y, -g.z);
}

vec3 ke_linear(vec3 c) {
	c = max(c, vec3(0.0));
	vec3 rendah = c / 12.92;
	vec3 tinggi = pow((c + 0.055) / 1.055, vec3(2.4));
	return mix(rendah, tinggi, step(vec3(0.04045), c));
}

float energi_lampu(vec3 p, float k, float kedip, float t) {
	if (kedip > 0.0) {
		k *= 1.0 + kedip * (sin(t * 2.3 + p.x) * 0.6 + sin(t * 7.1 + p.z) * 0.4);
	}
	return k;
}

// Cahaya total di titik P dengan normal N. billboard = sprite/papan yang selalu menghadap kamera.
vec3 cahaya(vec3 P, vec3 N, bool billboard, float t) {
	vec3 L = AMBIEN * (0.72 + 0.28 * clamp(N.y, 0.0, 1.0) + 0.08 * clamp(-N.x, 0.0, 1.0));
	for (int i = 0; i < lampu_jumlah; i++) {
		vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
		vec3 d = a.xyz - P;
		float r = a.w;
		float jarak = length(d) + 1e-3;
		if (jarak >= r) {
			continue;
		}
		vec4 b = texelFetch(lampu_data, ivec2(i, 1), 0);
		float kedip = texelFetch(lampu_data, ivec2(i, 2), 0).x;
		float k = energi_lampu(a.xyz, b.w, kedip, t);
		float att = pow(1.0 - jarak / r, 2.0) * k;
		float ndl = dot(N, d / jarak);
		ndl = billboard ? 0.55 + 0.45 * abs(ndl) : clamp(ndl * 0.85 + 0.15, 0.0, 1.0);
		L += att * ndl * b.rgb;
	}
	return L;
}

// Kilau lampu di lantai basah (Blinn-Phong, pangkat 70).
float spekular(vec3 P, vec3 N, vec3 C, float t) {
	float s = 0.0;
	vec3 v = normalize(C - P);
	for (int i = 0; i < lampu_jumlah; i++) {
		vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
		vec3 d = a.xyz - P;
		float r = a.w;
		if (any(greaterThan(abs(d), vec3(r)))) {
			continue;
		}
		vec4 b = texelFetch(lampu_data, ivec2(i, 1), 0);
		float kedip = texelFetch(lampu_data, ivec2(i, 2), 0).x;
		float k = energi_lampu(a.xyz, b.w, kedip, t);
		float jarak = length(d) + 1e-3;
		vec3 hv = normalize(d / jarak + v);
		s += pow(clamp(dot(N, hv), 0.0, 1.0), 70.0) * clamp(1.0 - jarak / (r * 1.6), 0.0, 1.0) * k * 2.2;
	}
	return s;
}

// Bayangan kontak (elips) di lantai: 1 = terang penuh.
float bayangan_lantai(vec3 P) {
	float occ = 1.0;
	for (int i = 0; i < bayangan_jumlah; i++) {
		vec4 s = texelFetch(lampu_data, ivec2(i, 3), 0);
		float kuat = texelFetch(lampu_data, ivec2(i, 4), 0).x;
		float dx = (P.x - s.x) / s.z;
		float dz = (P.z - s.y) / s.w;
		occ *= 1.0 - pow(clamp(1.0 - (dx * dx + dz * dz), 0.0, 1.0), 1.5) * kuat;
	}
	return occ;
}

float kabut(float z) {
	return clamp((z - 160.0) / 1500.0, 0.0, 0.72);
}
