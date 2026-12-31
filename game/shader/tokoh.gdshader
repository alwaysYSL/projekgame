// Shader sprite beranimasi (tokoh, kendaraan): lembar frame, cermin, layar HP menyala, cahaya tepi.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

#define TOKOH
#include "res://shader/dunia_inti.gdshaderinc"
