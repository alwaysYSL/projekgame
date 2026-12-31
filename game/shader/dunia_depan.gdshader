// Shader bidang satu sisi (dinding, atap, fasad): sisi belakang dibuang GPU sebelum dihitung.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;

#include "res://shader/dunia_inti.gdshaderinc"
