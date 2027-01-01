extends CharacterBody2D
## Elias. Walks, runs, crouches, hides and uses things.

const Motion := preload("res://scripts/player/player_motion.gd")

enum State { NORMAL, HIDDEN, BUSY, TAKEN }

const STAND_HEIGHT := 190.0
const CROUCH_HEIGHT := 110.0

var state: int = State.NORMAL
var facing := 1.0
var input_enabled := true
var crouched := false
var floor_kind := "concrete"
var hiding_spot: Node2D = null
var target: Node = null

var _prompt := ""
var _stride := 0.0
var _busy_time := 0.0
var _shake := 0.0
var _shake_time := 0.0

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var body: CollisionShape2D = $Shape
@onready var sensor: Area2D = $Sensor
@onready var torch: Node2D = $Flashlight
@onready var camera: Camera2D = $Camera
@onready var shadow: Sprite2D = $Shadow


func _ready() -> void:
	body.shape = body.shape.duplicate()
	set_facing(1.0)
	sprite.play("idle")


func _physics_process(delta: float) -> void:
	match state:
		State.NORMAL:
			_move(delta)
		State.BUSY:
			velocity = Vector2.ZERO
			_busy_time -= delta
			if _busy_time <= 0.0:
				state = State.NORMAL
		_:
			velocity = Vector2.ZERO
	_update_target()


func _process(delta: float) -> void:
	camera.position.x = lerpf(camera.position.x, facing * 90.0, minf(1.0, delta * 2.0))
	if _shake_time > 0.0:
		_shake_time -= delta
		camera.offset = Vector2(randf_range(-_shake, _shake), randf_range(-_shake, _shake))
	else:
		camera.offset = Vector2.ZERO


func _move(delta: float) -> void:
	var axis := 0.0
	var running := false
	var ducking := false
	if input_enabled:
		axis = Input.get_axis("move_left", "move_right")
		running = Input.is_action_pressed("run")
		ducking = Input.is_action_pressed("crouch")
	_set_crouched(ducking or (crouched and not can_stand()))
	velocity = Vector2(Motion.next_velocity(velocity.x, axis, running, crouched, delta), 0.0)
	move_and_slide()
	if absf(axis) > 0.05:
		set_facing(signf(axis))
	var animation := Motion.animation_for(velocity.x, crouched)
	if sprite.animation != animation or not sprite.is_playing():
		sprite.play(animation)
	_footsteps(delta)


func _footsteps(delta: float) -> void:
	var speed := absf(velocity.x)
	if speed <= Motion.MOVING:
		_stride = 40.0
		return
	_stride += speed * delta
	if _stride < Motion.stride_length(speed, crouched):
		return
	_stride = 0.0
	var volume := -9.0
	if crouched:
		volume = -17.0
	elif Motion.is_running(speed):
		volume = -4.0
	AudioDirector.sfx_variant("step_" + floor_kind, 4, volume)


func set_facing(direction: float) -> void:
	if direction == 0.0:
		return
	facing = signf(direction)
	sprite.flip_h = facing < 0.0
	torch.aim(facing)


func _set_crouched(value: bool) -> void:
	if value == crouched:
		return
	crouched = value
	var height := CROUCH_HEIGHT if value else STAND_HEIGHT
	var rectangle: RectangleShape2D = body.shape
	rectangle.size = Vector2(40, height)
	body.position = Vector2(0, -height / 2.0)
	torch.set_low(value)


## False while something solid is directly overhead.
func can_stand() -> bool:
	var probe := RectangleShape2D.new()
	probe.size = Vector2(38, STAND_HEIGHT - 4.0)
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = probe
	query.transform = Transform2D(0.0, global_position + Vector2(0, -STAND_HEIGHT / 2.0))
	query.collision_mask = 1
	query.exclude = [get_rid()]
	return get_world_2d().direct_space_state.intersect_shape(query, 1).is_empty()


func _update_target() -> void:
	var best: Node = null
	if state == State.NORMAL:
		var best_score := INF
		for area in sensor.get_overlapping_areas():
			if not area.has_method("is_available") or not area.is_available():
				continue
			var score: float = absf(area.global_position.x - global_position.x) - area.use_priority
			if score < best_score:
				best = area
				best_score = score
	target = best
	var text := ""
	if state == State.HIDDEN:
		text = tr("PROMPT_LEAVE")
	elif target != null:
		text = target.prompt()
	if not input_enabled:
		text = ""
	if text != _prompt:
		_prompt = text
		Events.prompt_changed.emit(text)


func _unhandled_input(event: InputEvent) -> void:
	if not input_enabled:
		return
	if event.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		if state == State.HIDDEN:
			leave_hiding()
		elif state == State.NORMAL and is_instance_valid(target) and target.is_available():
			_use(target)
	elif event.is_action_pressed("flashlight") and state == State.NORMAL:
		get_viewport().set_input_as_handled()
		torch.toggle()


func _use(object: Node) -> void:
	velocity = Vector2.ZERO
	set_facing(signf(object.global_position.x - global_position.x + 0.01 * facing))
	if not crouched:
		perform(object.use_animation(), 0.35)
	object.interact(self)


## Plays a short one-off animation during which the player stands still.
func perform(animation: String, duration: float) -> void:
	if state != State.NORMAL:
		return
	state = State.BUSY
	_busy_time = duration
	sprite.play(animation)


func is_hidden() -> bool:
	return state == State.HIDDEN


func enter_hiding(spot: Node2D) -> void:
	if state != State.NORMAL and state != State.BUSY:
		return
	hiding_spot = spot
	state = State.HIDDEN
	velocity = Vector2.ZERO
	global_position.x = spot.global_position.x
	sprite.visible = false
	shadow.visible = false
	torch.suppress(true)
	AudioDirector.sfx("locker_close")


func leave_hiding() -> void:
	if state != State.HIDDEN:
		return
	state = State.NORMAL
	hiding_spot = null
	sprite.visible = true
	shadow.visible = true
	torch.suppress(false)
	AudioDirector.sfx("locker_open")


func taken() -> void:
	state = State.TAKEN
	velocity = Vector2.ZERO
	sprite.visible = true
	sprite.play("taken")


func revive() -> void:
	state = State.NORMAL
	hiding_spot = null
	target = null
	_prompt = ""
	sprite.visible = true
	shadow.visible = true
	torch.suppress(false)
	sprite.play("idle")


func teleport(to: Vector2, direction: float) -> void:
	revive()
	velocity = Vector2.ZERO
	global_position = to
	_set_crouched(false)
	set_facing(direction)
	camera.position.x = facing * 90.0


func set_bounds(width: float) -> void:
	camera.limit_left = 0
	camera.limit_right = int(width)
	camera.limit_top = -240
	camera.limit_bottom = 720


func shake(amount: float, duration := 0.6) -> void:
	_shake = amount
	_shake_time = duration
