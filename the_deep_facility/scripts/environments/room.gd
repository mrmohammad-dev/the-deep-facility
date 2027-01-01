extends Node2D
## One area of the facility: its size, sound, lighting and named positions.

const FLOOR_Y := 648.0

@export var room_id := ""
@export var width := 2400.0
@export var ambience := "facility"
@export var music := ""
@export var floor_kind := "concrete"
@export var ambient_color := Color(0.4, 0.42, 0.5)
@export var powered_color := Color(0.4, 0.42, 0.5)
## Colour of the light from further in, caught on the edges of figures.
@export var rim_color := Color(0.6, 0.8, 1.0)
## Stretches with a low ceiling, as (from, to) x positions.
@export var low_zones: PackedVector2Array = PackedVector2Array()

var _lights: Array[Node] = []
var _tween: Tween

@onready var shade: CanvasModulate = $Ambient


func _ready() -> void:
	_collect_lights(self)
	shade.color = base_color()


func _collect_lights(node: Node) -> void:
	for child in node.get_children():
		if child.is_in_group("room_light"):
			_lights.append(child)
		_collect_lights(child)


func base_color() -> Color:
	return powered_color if GameState.has_flag("power_on") else ambient_color


func spawn_position(spawn_id: String) -> Vector2:
	var marker := get_node_or_null("Spawns/" + spawn_id)
	if marker == null:
		marker = get_node_or_null("Spawns/start")
	if marker == null:
		push_warning("No spawn '%s' in %s" % [spawn_id, room_id])
		return Vector2(200, FLOOR_Y)
	return marker.position


func spawn_facing(spawn_id: String) -> float:
	return 1.0 if spawn_position(spawn_id).x < width / 2.0 else -1.0


func anchor(anchor_name: String) -> Vector2:
	var marker := get_node_or_null("Anchors/" + anchor_name)
	if marker == null:
		push_warning("No anchor '%s' in %s" % [anchor_name, room_id])
		return Vector2(width / 2.0, FLOOR_Y)
	return marker.position


func is_low(x: float) -> bool:
	for zone in low_zones:
		if x >= zone.x and x <= zone.y:
			return true
	return false


func set_lights(mode: String) -> void:
	match mode:
		"out":
			_fade_to(base_color().darkened(0.6), 0.12, 0.0)
		"restore":
			_fade_to(base_color(), 1.2, 1.0)
		"powered":
			_fade_to(powered_color, 2.2, 1.0)
		"flicker":
			for light in _lights:
				light.stutter(1.6)


func _fade_to(color: Color, time: float, factor: float) -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
	_tween = create_tween().set_parallel(true)
	_tween.tween_property(shade, "color", color, time)
	for light in _lights:
		_tween.tween_property(light, "factor", factor, time)
