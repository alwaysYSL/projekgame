// Shader lantai (aspal, trotoar, ubin): cahaya per titik sudut ditambah kilau, genangan, dan pantulan basah.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;

#define LANTAI
#include "res://shader/dunia_inti.gdshaderinc"
