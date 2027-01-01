extends Node2D
## The thing below. Encounter logic decides where it goes; this moves, draws and
## sounds it.

const FEET_RIGHT := Vector2(-168, -372)
const FEET_LEFT := Vector2(-232, -372)
const FLOOR_Y := 648.0
const STRIDE := 118.0

var facing := -1.0
var moving := false
var frozen := false
var listener: Node2D = null

var _target_x := 0.0
var _speed := 0.0
var _stride := 0.0
var _breath := 2.0
var _fade: Tween

@onready var sprite: AnimatedSprite2D = $Sprite


func appear(x: float, direction: float) -> void:
	_stop_fade()
	position = Vector2(x, FLOOR_Y)
	modulate = Color.WHITE
	visible = true
	moving = false
	frozen = false
	face(direction)
	sprite.play("idle")


func vanish() -> void:
	_stop_fade()
	visible = false
	moving = false
	frozen = false


func fade_out(delay: float, time: float) -> void:
	_stop_fade()
	_fade = create_tween()
	_fade.tween_interval(delay)
	_fade.tween_property(self, "modulate:a", 0.0, time)
	_fade.tween_callback(vanish)


func _stop_fade() -> void:
	if _fade != null and _fade.is_valid():
		_fade.kill()
	_fade = null


func face(direction: float) -> void:
	if direction == 0.0:
		return
	facing = signf(direction)
	sprite.flip_h = facing < 0.0
	sprite.offset = FEET_LEFT if facing < 0.0 else FEET_RIGHT


func play(animation: String) -> void:
	if sprite.animation != animation or not sprite.is_playing():
		sprite.play(animation)


## Walk to a point on its own; `moving` turns false on arrival.
func walk_to(x: float, speed: float, animation := "walk") -> void:
	_target_x = x
	_speed = speed
	moving = true
	face(x - position.x)
	play(animation)


## One frame of movement under the caller's control.
func drive(direction: float, speed: float, delta: float, animation: String) -> void:
	moving = false
	face(direction)
	play(animation)
	_advance(direction * speed * delta)


func halt(animation := "idle") -> void:
	moving = false
	sprite.play(animation)


func _process(delta: float) -> void:
	sprite.speed_scale = 0.0 if frozen else 1.0
	if not visible or frozen:
		return
	if moving:
		var next := move_toward(position.x, _target_x, _speed * delta)
		_advance(next - position.x)
		if is_equal_approx(position.x, _target_x):
			moving = false
			sprite.play("idle")
	_breath -= delta
	if _breath <= 0.0:
		_breath = randf_range(3.5, 6.5)
		var volume := _volume_at_listener()
		if volume > -26.0:
			AudioDirector.sfx("creature_breath", volume - 3.0)


func _advance(distance: float) -> void:
	position.x += distance
	_stride += absf(distance)
	if _stride >= STRIDE:
		_stride = 0.0
		AudioDirector.sfx_variant("creature_step", 3, _volume_at_listener())


func _volume_at_listener() -> float:
	if listener == null:
		return -12.0
	return clampf(-1.0 - absf(listener.global_position.x - global_position.x) / 55.0, -34.0, -1.0)
