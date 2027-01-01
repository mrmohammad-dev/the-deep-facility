shader_type canvas_item;
// Painted distances keep their own brightness although the room's light is dim.
// They still darken together with the room when its lights go out.

uniform vec3 boost = vec3(1.0);

void fragment() {
	COLOR.rgb *= boost;
}
