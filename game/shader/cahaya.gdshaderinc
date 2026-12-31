// Pencahayaan bersama, meniru mesin.py (perender pratinjau Python) supaya hasil Godot sama dengan pratinjau.
// Semua hitungan memakai koordinat "py": x kanan, y atas, z menjauh dari kamera (z Godot dibalik).
// Warna dihitung dalam ruang sRGB seperti Python, lalu diubah ke linear tepat sebelum ditulis ke ALBEDO.

// Data lampu dan bayangan diisi oleh skrip/pencahayaan.gd setiap frame:
// baris 0 = posisi xyz + 1/jangkauan (lampu mati = 1e4, jangkauan praktis 0), baris 1 = warna rgb + energi (kedip sudah dihitung di CPU),
// baris 2 = indeks lampu bergerak, baris 3 = bayangan x, z, 1/rx, 1/rz, baris 4 = kekuatan bayangan,
// baris 5 = indeks bayangan bergerak.
// Grid (grid_aktif): lampu_grid per sel x-z = (awal lampu, jumlah lampu, awal bayangan, jumlah bayangan)
// di lampu_indeks. Piksel hanya menghitung lampu diam di selnya + lampu bergerak.
global uniform sampler2D lampu_data : filter_nearest;
global uniform int lampu_jumlah;
global uniform int bayangan_jumlah;
global uniform bool grid_aktif;
global uniform sampler2D lampu_grid : filter_nearest;
global uniform sampler2D lampu_indeks : filter_nearest;
global uniform vec4 grid_info;          // x0, z0, 1 / ukuran sel
global uniform ivec2 grid_ukuran;
global uniform int lampu_dinamis;
global uniform int bayangan_dinamis;

const vec3 AMBIEN = vec3(0.30, 0.35, 0.56);
const vec3 WARNA_KABUT = vec3(0.12, 0.13, 0.22);
const float JARAK_KAMERA = 360.0;      // D: jarak kamera ke bidang z = 0

vec3 ke_py(vec3 g) {
	return vec3(g.x, g.y, -g.z);
}

// sRGB -> linear. Polinomial derajat 4 yang dicocokkan ke rumus resmi (selisih setelah kembali ke sRGB
// paling besar 1,6 dari 255, rata-rata 0,3), supaya tidak perlu 3 pow per piksel:
// pow di GPU HP dihitung unit fungsi khusus yang jauh lebih lambat dari perkalian.
vec3 ke_linear(vec3 c) {
	c = max(c, vec3(0.0));
	return c * (0.045970 + c * (0.500733 + c * (0.582287 - 0.125733 * c)));
}

// x^70 dengan pengkuadratan berulang (8 perkalian, tanpa pow).
float pangkat70(float x) {
	float x2 = x * x;
	float x4 = x2 * x2;
	float x8 = x4 * x4;
	float x16 = x8 * x8;
	float x64 = x16 * x16;
	x64 *= x64;
	return x64 * x4 * x2;
}

// Isi sel grid di titik P: (awal lampu, jumlah lampu, awal bayangan, jumlah bayangan). Di luar grid = kosong.
// Tekstur grid RGBA8: (awal rendah, awal tinggi, jumlah lampu, jumlah bayangan); bayangan menyusul daftar lampu.
ivec4 sel_grid(vec3 P) {
	ivec2 s = ivec2(floor((P.xz - grid_info.xy) * grid_info.z));
	if (any(lessThan(s, ivec2(0))) || any(greaterThanEqual(s, grid_ukuran))) {
		return ivec4(0);
	}
	ivec4 g = ivec4(texelFetch(lampu_grid, s, 0) * 255.0 + 0.5);
	int o = g.x + g.y * 256;
	return ivec4(o, g.z, o + g.z, g.w);
}

int indeks_grid(int k) {
	return int(texelFetch(lampu_indeks, ivec2(k & 255, k >> 8), 0).r * 255.0 + 0.5);
}

// Hitungan per lampu dibuat murah untuk GPU HP: jarak dari inversesqrt (bukan length + bagi),
// jangkauan dikirim sebagai 1/r (perkalian, bukan pembagian), kuadrat sebagai perkalian (bukan pow).
vec3 satu_lampu(int i, vec3 P, vec3 N, bool billboard) {
	vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
	vec3 d = a.xyz - P;
	float d2 = dot(d, d);
	float ir = a.w;
	if (d2 * ir * ir >= 1.0) {
		return vec3(0.0);
	}
	vec4 b = texelFetch(lampu_data, ivec2(i, 1), 0);
	float inv = inversesqrt(d2 + 1e-6);
	float t = 1.0 - d2 * inv * ir;
	float ndl = dot(N, d) * inv;
	ndl = billboard ? 0.55 + 0.45 * abs(ndl) : clamp(ndl * 0.85 + 0.15, 0.0, 1.0);
	return (t * t * b.w * ndl) * b.rgb;
}

// Cahaya total di titik P dengan normal N. billboard = sprite/papan yang selalu menghadap kamera.
// t tidak dipakai lagi (kedip dihitung di CPU), dibiarkan supaya pemanggil tidak berubah.
vec3 cahaya(vec3 P, vec3 N, bool billboard, float t) {
	vec3 L = AMBIEN * (0.72 + 0.28 * clamp(N.y, 0.0, 1.0) + 0.08 * clamp(-N.x, 0.0, 1.0));
	if (grid_aktif) {
		ivec4 g = sel_grid(P);
		int o = g.x;
		int n = g.y;
		for (int j = 0; j < n; j++) {
			L += satu_lampu(indeks_grid(o + j), P, N, billboard);
		}
		for (int j = 0; j < lampu_dinamis; j++) {
			L += satu_lampu(int(texelFetch(lampu_data, ivec2(j, 2), 0).r + 0.5), P, N, billboard);
		}
	} else {
		for (int i = 0; i < lampu_jumlah; i++) {
			L += satu_lampu(i, P, N, billboard);
		}
	}
	return L;
}

// Lantai: cahaya dan kilau basah dalam satu putaran (data tiap lampu dibaca sekali, bukan dua kali).
void satu_lantai(int i, vec3 P, vec3 N, vec3 v, inout vec3 L, inout float s) {
	vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
	vec3 d = a.xyz - P;
	float ir = a.w;
	if (any(greaterThan(abs(d) * ir, vec3(1.0)))) {
		return;
	}
	vec4 b = texelFetch(lampu_data, ivec2(i, 1), 0);
	float d2 = dot(d, d);
	float inv = inversesqrt(d2 + 1e-6);
	float x = d2 * inv * ir;                 // jarak / jangkauan
	vec3 arah = d * inv;
	if (x < 1.0) {
		float t = 1.0 - x;
		L += (t * t * b.w * clamp(dot(N, arah) * 0.85 + 0.15, 0.0, 1.0)) * b.rgb;
	}
	vec3 h = arah + v;
	h *= inversesqrt(dot(h, h) + 1e-6);
	s += pangkat70(clamp(dot(N, h), 0.0, 1.0)) * clamp(1.0 - x * 0.625, 0.0, 1.0) * b.w * 2.2;
}

// Sama dengan cahaya(P, N, false, t) dan spekular(P, N, C, t) sekaligus.
vec3 cahaya_lantai(vec3 P, vec3 N, vec3 C, out float s) {
	vec3 L = AMBIEN * (0.72 + 0.28 * clamp(N.y, 0.0, 1.0) + 0.08 * clamp(-N.x, 0.0, 1.0));
	s = 0.0;
	vec3 v = normalize(C - P);
	if (grid_aktif) {
		ivec4 g = sel_grid(P);
		int o = g.x;
		int n = g.y;
		for (int j = 0; j < n; j++) {
			satu_lantai(indeks_grid(o + j), P, N, v, L, s);
		}
		for (int j = 0; j < lampu_dinamis; j++) {
			satu_lantai(int(texelFetch(lampu_data, ivec2(j, 2), 0).r + 0.5), P, N, v, L, s);
		}
	} else {
		for (int i = 0; i < lampu_jumlah; i++) {
			satu_lantai(i, P, N, v, L, s);
		}
	}
	return L;
}

float satu_bayangan(int i, vec3 P) {
	vec4 s = texelFetch(lampu_data, ivec2(i, 3), 0);
	float dx = (P.x - s.x) * s.z;            // s.zw = 1/rx, 1/rz
	float dz = (P.z - s.y) * s.w;
	float q = dx * dx + dz * dz;
	if (q >= 1.0) {
		return 1.0;
	}
	float kuat = texelFetch(lampu_data, ivec2(i, 4), 0).x;
	float w = 1.0 - q;
	return 1.0 - w * sqrt(w) * kuat;
}

// Bayangan kontak (elips) di lantai: 1 = terang penuh.
float bayangan_lantai(vec3 P) {
	float occ = 1.0;
	if (grid_aktif) {
		ivec4 g = sel_grid(P);
		int o = g.z;
		int n = g.w;
		for (int j = 0; j < n; j++) {
			occ *= satu_bayangan(indeks_grid(o + j), P);
		}
		for (int j = 0; j < bayangan_dinamis; j++) {
			occ *= satu_bayangan(int(texelFetch(lampu_data, ivec2(j, 5), 0).r + 0.5), P);
		}
	} else {
		for (int i = 0; i < bayangan_jumlah; i++) {
			occ *= satu_bayangan(i, P);
		}
	}
	return occ;
}

float kabut(float z) {
	return clamp((z - 160.0) / 1500.0, 0.0, 0.72);
}
