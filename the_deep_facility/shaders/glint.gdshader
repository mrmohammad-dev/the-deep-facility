shader_type canvas_item;
render_mode blend_add, unshaded;
// A small star that flashes now and then over something worth picking up.

void fragment() {
	float flash = pow(max(sin(TIME * 2.2), 0.0), 5.0);
	COLOR.a *= 0.16 + 0.84 * flash;
}
