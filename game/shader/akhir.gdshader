// Sentuhan akhir layar: vinyet dan sedikit kontras, sama dengan finish() di mesin.py.
shader_type canvas_item;

uniform sampler2D layar : hint_screen_texture, filter_nearest;
uniform float kekuatan_vinyet = 1.0;

void fragment() {
	vec3 c = texture(layar, SCREEN_UV).rgb;
	vec2 n = (SCREEN_UV - 0.5) * 2.0;
	vec2 n2 = n * n;
	float vig = clamp(1.06 - 0.30 * n2.x * n2.x - 0.22 * n2.y * n2.y - 0.14 * (n2.x + n2.y), 0.0, 1.0);
	c = clamp(c * mix(1.0, vig, kekuatan_vinyet), 0.0, 1.0);
	c = pow(clamp((c - 0.5) * 1.06 + 0.5, 0.0, 1.0), vec3(0.95));
	COLOR = vec4(c, 1.0);
}
