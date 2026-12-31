// Langit layar penuh yang menempel di kamera (tidak ikut paralaks), seperti pratinjau Python.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

#include "res://shader/cahaya.gdshaderinc"

uniform sampler2D langit : filter_linear, repeat_disable;
uniform float kali = 1.0;   // 0.8 untuk pantulan

void fragment() {
	vec3 c = texture(langit, UV).rgb;
	// menjelang subuh: langit berganti ke gradasi biru pucat di atas, jingga di dekat cakrawala
	vec3 fajar = mix(vec3(0.36, 0.46, 0.66), vec3(0.92, 0.62, 0.46), smoothstep(0.15, 0.62, UV.y));
	c = mix(c, fajar, suasana.a);
	ALBEDO = ke_linear(c * kali);
}
