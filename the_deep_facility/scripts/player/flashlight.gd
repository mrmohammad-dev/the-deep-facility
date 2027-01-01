extends Node2D
## The torch: a cone in front, a soft halo around, and a battery that runs down.

const Motion := preload("res://scripts/player/player_motion.gd")

var on := true

var _suppressed := false
var _clock := 0.0

@onready var cone: PointLight2D = $Cone
@onready var halo: PointLight2D = $Halo
@onready var beam: Sprite2D = $Beam
@onready var figure: CanvasItem = $"../Sprite"


func is_lit() -> bool:
	return on and not _suppressed


func toggle() -> void:
	on = not on
	AudioDirector.sfx("flashlight_click", -4.0)


func suppress(value: bool) -> void:
	_suppressed = value


func aim(direction: float) -> void:
	rotation = 0.0 if direction >= 0.0 else PI
	position.x = 22.0 * direction


func set_low(low: bool) -> void:
	position.y = -84.0 if low else -138.0


func _process(delta: float) -> void:
	var lit := is_lit()
	cone.visible = lit
	GameState.battery = Motion.drain_battery(GameState.battery, delta, lit)
	var strength := Motion.torch_strength(GameState.battery)
	_clock += delta
	var flutter := 1.0
	if GameState.battery < 15.0 and fmod(_clock * 1.7 + sin(_clock * 7.3), 2.3) < 0.18:
		flutter = 0.45
	cone.energy = 1.15 * strength * flutter
	var shine := strength * flutter if lit else 0.0
	beam.modulate.a = 0.3 * shine
	# the torch also lights the front edge of whoever holds it
	var skin := figure.material as ShaderMaterial
	if skin != null:
		skin.set_shader_parameter("warm", Color(1.0, 0.76, 0.46, 0.65 * shine))
	if _suppressed:
		halo.energy = 0.18
	else:
		halo.energy = 0.55 * strength if lit else 0.24
