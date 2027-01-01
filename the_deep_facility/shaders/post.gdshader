shader_type canvas_item;
// Vignette, film grain and a red pulse when something is close. It only draws
// over the picture, so it costs very little on phones.

uniform float vignette = 0.66;
uniform float grain = 0.045;
uniform float tension = 0.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec2 centred = UV - vec2(0.5);
	float edge = smoothstep(0.1, 0.6, dot(centred, centred) * 1.5);
	float pulse = tension * (0.5 + 0.5 * sin(TIME * 5.2));
	float darkness = edge * (vignette + tension * 0.22 + pulse * 0.18);
	float noise = hash(floor(FRAGCOORD.xy) + fract(TIME) * 61.7) - 0.5;
	vec3 colour = mix(vec3(0.01, 0.018, 0.065), vec3(0.3, 0.02, 0.05), pulse * edge);
	float alpha = clamp(darkness + noise * grain, 0.0, 0.94);
	COLOR = vec4(colour, alpha);
}
