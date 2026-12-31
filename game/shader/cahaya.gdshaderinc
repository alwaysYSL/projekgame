// Pencahayaan bersama, meniru mesin.py (perender pratinjau Python) supaya hasil Godot sama dengan pratinjau.
// Semua hitungan memakai koordinat "py": x kanan, y atas, z menjauh dari kamera (z Godot dibalik).
// Warna dihitung dalam ruang sRGB seperti Python, lalu diubah ke linear tepat sebelum ditulis ke ALBEDO.
//
// Ditulis untuk GPU HP (Mali-G52, diperiksa dengan Arm Mali Offline Compiler): satu putaran lampu saja, tanpa
// pow/pembagian di dalam putaran. Shader dinding muat dalam 32 register (okupansi penuh); lebih dari itu, jumlah
// piksel yang dikerjakan GPU bersamaan turun separuh. mediump sengaja tidak dipakai: pemroses SPIR-V Godot 4.8
// menolak sebagian instruksinya (pesan "SPIR-V Parsing error"), dan selisih registernya kecil.
//
// Data diisi skrip/pencahayaan.gd setiap frame (lampu_data, float 16 bit):
// baris 0 = posisi xyz + 1/jangkauan (lampu mati = 1e4), baris 1 = warna rgb + energi (kedip dihitung di CPU),
// baris 2 = indeks lampu tambahan (lampu bergerak; saat grid mati = semua lampu), baris 3 = bayangan x, z, 1/rx, 1/rz,
// baris 4 = kekuatan bayangan, baris 5 = indeks bayangan tambahan.
// Grid (grid_aktif): lampu_grid RGBA8 per sel x-z = (awal rendah, awal tinggi, jumlah lampu, jumlah bayangan),
// daftar bayangan sel menyusul daftar lampunya di lampu_indeks (R8).
global uniform sampler2D lampu_data : filter_nearest;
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
// paling besar 1,6 dari 255, rata-rata 0,3), supaya tidak perlu 3 pow per piksel.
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

float kabut(float z) {
	return clamp((z - 160.0) * (1.0 / 1500.0), 0.0, 0.72);
}

// Isi sel grid di titik P: (awal lampu, jumlah lampu, awal bayangan, jumlah bayangan). Di luar grid / grid mati = kosong.
ivec4 sel_grid(vec3 P) {
	ivec2 s = ivec2(floor((P.xz - grid_info.xy) * grid_info.z));
	if (!grid_aktif || any(lessThan(s, ivec2(0))) || any(greaterThanEqual(s, grid_ukuran))) {
		return ivec4(0);
	}
	ivec4 g = ivec4(texelFetch(lampu_grid, s, 0) * 255.0 + 0.5);
	int o = g.x + g.y * 256;
	return ivec4(o, g.z, o + g.z, g.w);
}

// Lampu ke-j dari gabungan daftar sel (j < n) lalu daftar tambahan di baris `baris` lampu_data.
int ambil_indeks(int j, int o, int n, int baris) {
	if (j < n) {
		int k = o + j;
		return int(texelFetch(lampu_indeks, ivec2(k & 255, k >> 8), 0).r * 255.0 + 0.5);
	}
	return int(texelFetch(lampu_data, ivec2(j - n, baris), 0).r + 0.5);
}

// Cahaya lampu (tanpa cahaya sekitar) di titik P dengan normal N. billboard = papan yang selalu menghadap kamera.
vec3 cahaya_lampu(vec3 P, vec3 N, bool billboard) {
	vec3 L = vec3(0.0);
	ivec4 g = sel_grid(P);
	int n = g.y + lampu_dinamis;
	for (int j = 0; j < n; j++) {
		int i = ambil_indeks(j, g.x, g.y, 2);
		vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
		vec3 d = a.xyz - P;
		float d2 = dot(d, d);
		if (d2 * a.w * a.w >= 1.0) {
			continue;
		}
		vec4 b = texelFetch(lampu_data, ivec2(i, 1), 0);
		float inv = inversesqrt(d2 + 1e-6);
		float t = 1.0 - d2 * inv * a.w;
		vec3 arah = d * inv;
		float ndl = dot(N, arah);
		ndl = billboard ? 0.55 + 0.45 * abs(ndl) : clamp(ndl * 0.85 + 0.15, 0.0, 1.0);
		L += (t * t * b.w * ndl) * b.rgb;
	}
	return L;
}

vec3 cahaya_sekitar(vec3 N) {
	return AMBIEN * (0.72 + 0.28 * clamp(N.y, 0.0, 1.0) + 0.08 * clamp(-N.x, 0.0, 1.0));
}

// Cahaya total (sekitar + lampu). t tidak dipakai (kedip dihitung di CPU), dibiarkan supaya pemanggil tidak berubah.
vec3 cahaya(vec3 P, vec3 N, bool billboard, float t) {
	return cahaya_lampu(P, N, billboard) + cahaya_sekitar(N);
}

// Lantai datar (N = (0, 1, 0), semua lantai di adegan memang datar): cahaya lampu dan kilau basah (Blinn-Phong
// pangkat 70) dalam satu putaran. v = arah ke kamera. dot(N, x) = x.y.
vec3 cahaya_lantai(vec3 P, vec3 v, out float s) {
	vec3 L = vec3(0.0);
	s = 0.0;
	ivec4 g = sel_grid(P);
	int n = g.y + lampu_dinamis;
	for (int j = 0; j < n; j++) {
		int i = ambil_indeks(j, g.x, g.y, 2);
		vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
		vec3 d = a.xyz - P;
		if (any(greaterThan(abs(d) * a.w, vec3(1.0)))) {
			continue;
		}
		vec4 b = texelFetch(lampu_data, ivec2(i, 1), 0);
		float d2 = dot(d, d);
		float inv = inversesqrt(d2 + 1e-6);
		float x = d2 * inv * a.w;          // jarak / jangkauan
		vec3 arah = d * inv;
		float t = max(1.0 - x, 0.0);
		vec3 h = arah + v;
		float hy = h.y * inversesqrt(dot(h, h) + 1e-4);
		L += (t * t * clamp(arah.y * 0.85 + 0.15, 0.0, 1.0) * b.w) * b.rgb;
		s += pangkat70(clamp(hy, 0.0, 1.0)) * clamp(1.0 - x * 0.625, 0.0, 1.0) * b.w * 2.2;
	}
	return L;
}

// Kilau lantai basah saja (cahaya lampu lantai dihitung per titik sudut di vertex()). Lantai datar: N = (0, 1, 0),
// jadi N.h = (l.y + v.y) / |l + v| dan |l + v|^2 = 2 + 2 l.v (l, v satuan): tanpa vektor h sementara.
float kilau_lantai(vec3 P, vec3 v, ivec4 g) {
	float s = 0.0;
	int n = g.y + lampu_dinamis;
	for (int j = 0; j < n; j++) {
		int i = ambil_indeks(j, g.x, g.y, 2);
		vec4 a = texelFetch(lampu_data, ivec2(i, 0), 0);
		vec3 d = a.xyz - P;
		if (any(greaterThan(abs(d) * a.w, vec3(1.0)))) {
			continue;
		}
		float d2 = dot(d, d);
		float inv = inversesqrt(d2 + 1e-6);
		vec3 l = d * inv;
		float hy = (l.y + v.y) * inversesqrt(2.0 + 2.0 * dot(l, v) + 1e-4);
		float x = d2 * inv * a.w;
		s += pangkat70(clamp(hy, 0.0, 1.0)) * clamp(1.0 - x * 0.625, 0.0, 1.0) * texelFetch(lampu_data, ivec2(i, 1), 0).w;
	}
	return s * 2.2;
}

// Bayangan kontak (elips) di lantai: 1 = terang penuh.
float bayangan_lantai(vec3 P, ivec4 g) {
	float occ = 1.0;
	int n = g.w + bayangan_dinamis;
	for (int j = 0; j < n; j++) {
		int i = ambil_indeks(j, g.z, g.w, 5);
		vec4 s = texelFetch(lampu_data, ivec2(i, 3), 0);
		float dx = (P.x - s.x) * s.z;            // s.zw = 1/rx, 1/rz
		float dz = (P.z - s.y) * s.w;
		float w = 1.0 - (dx * dx + dz * dz);
		if (w <= 0.0) {
			continue;
		}
		occ *= 1.0 - w * sqrt(w) * texelFetch(lampu_data, ivec2(i, 4), 0).x;
	}
	return occ;
}
