// Hujan: setiap instance MultiMesh adalah satu garis air setebal 1 piksel.
// INSTANCE_CUSTOM.xyz = posisi awal (x relatif kamera, y, z) dalam koordinat py.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, world_vertex_coords;

#include "res://shader/cahaya.gdshaderinc"

uniform float kecepatan = 34.0;   // unit per frame 10 fps
uniform float angin = -5.0;
uniform float intensitas = 1.0;

varying vec3 terang;              // cahaya di titik sudut: garis hujan hanya 16 unit, cahaya lampu meredup 60-330 unit
varying float alfa;

void vertex() {
	vec3 b = INSTANCE_CUSTOM.xyz;
	float t = TIME * 10.0;
	float camx = INV_VIEW_MATRIX[3].x;
	float y = mod(b.y - t * kecepatan, 420.0);
	float x = b.x + camx + y * angin / kecepatan * 0.3;
	x = camx + mod(x - camx, 1400.0) - 700.0;
	float z = b.z;
	float s = VERTEX.y + 0.5;
	float lebar = (JARAK_KAMERA + z) / JARAK_KAMERA;    // 1 piksel layar
	vec3 p = vec3(x + 2.4 * s + VERTEX.x * lebar, y + 16.0 * s, z);
	terang = cahaya(p, vec3(0.0, 0.0, -1.0), true, 0.0);
	alfa = min(1.0, (70.0 + 150.0 * JARAK_KAMERA / (JARAK_KAMERA + z)) / 255.0) * step(float(INSTANCE_ID) / 900.0, intensitas);
	VERTEX = vec3(p.x, p.y, -p.z);
}

void fragment() {
	vec3 L = terang;
	vec3 c = alfa * (0.10 + clamp(L, vec3(0.0), vec3(2.5)) * 0.32) * vec3(0.85, 0.92, 1.1);
	ALBEDO = ke_linear(c);
}
