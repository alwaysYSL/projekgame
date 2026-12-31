// Shader lantai (aspal, trotoar, ubin): sama dengan dunia.gdshader ditambah pantulan basah.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

#define LANTAI
#include "res://shader/dunia_inti.gdshaderinc"
