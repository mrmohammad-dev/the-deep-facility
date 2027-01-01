shader_type canvas_item;
// A thin line of light on the edge of a figure or object: `cool` from the distance
// behind it (upper left), `warm` from the torch in front (upper right).

uniform vec4 cool : source_color = vec4(0.6, 0.8, 1.0, 0.8);
uniform vec4 warm : source_color = vec4(1.0, 0.76, 0.46, 0.0);
uniform float width = 3.0;

void fragment() {
	vec2 reach = TEXTURE_PIXEL_SIZE * width;
	float back = max(COLOR.a - texture(TEXTURE, UV - reach).a, 0.0);
	float front = max(COLOR.a - texture(TEXTURE, UV + vec2(reach.x, -reach.y)).a, 0.0);
	COLOR.rgb += cool.rgb * cool.a * back + warm.rgb * warm.a * front;
}
