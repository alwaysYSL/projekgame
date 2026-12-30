// Langit layar penuh yang menempel di kamera (tidak ikut paralaks), seperti pratinjau Python.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

#include "res://shader/cahaya.gdshaderinc"

uniform sampler2D langit : filter_linear, repeat_disable;
uniform float kali = 1.0;   // 0.8 untuk pantulan

void fragment() {
	ALBEDO = ke_linear(texture(langit, UV).rgb * kali);
}
