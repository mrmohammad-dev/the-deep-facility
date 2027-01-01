extends PointLight2D
## A lamp. It can buzz and stutter, and some stay dead until power returns.

@export var flicker := 0.0
@export var powered_only := false

var factor := 1.0

var _base := 1.0
var _stutter := 0.0
var _drop := 1.0
var _wait := 0.0
var _glows: Array[CanvasItem] = []
var _strengths: Array[float] = []


func _ready() -> void:
	add_to_group("room_light")
	_base = energy
	# the visible glow of a lamp is drawn by child sprites
	for child in get_children():
		if child is CanvasItem:
			var glow := child as CanvasItem
			_glows.append(glow)
			_strengths.append(glow.modulate.a)


func stutter(duration: float) -> void:
	_stutter = duration


func _process(delta: float) -> void:
	var level := factor
	if powered_only and not GameState.has_flag("power_on"):
		level = 0.0
	var strength := flicker
	if _stutter > 0.0:
		_stutter -= delta
		strength = 1.0
	if strength > 0.0:
		_wait -= delta
		if _wait <= 0.0:
			_wait = randf_range(0.03, 0.18)
			var depth := randf_range(0.35, 0.95) if randf() < 0.28 else randf_range(0.0, 0.12)
			_drop = 1.0 - strength * depth
		level *= _drop
	energy = _base * level
	for i in _glows.size():
		_glows[i].modulate.a = _strengths[i] * level
