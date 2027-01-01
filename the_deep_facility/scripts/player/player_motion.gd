extends RefCounted
## Movement, noise and torch rules, kept free of nodes so they can be tested.

const WALK_SPEED := 150.0
const RUN_SPEED := 300.0
const CROUCH_SPEED := 90.0
const ACCELERATION := 1200.0
const FRICTION := 1600.0
const TORCH_DRAIN := 0.25
const BATTERY_REFILL := 35.0
const MOVING := 8.0


static func target_speed(running: bool, crouching: bool) -> float:
	if crouching:
		return CROUCH_SPEED
	return RUN_SPEED if running else WALK_SPEED


static func next_velocity(current: float, axis: float, running: bool, crouching: bool, delta: float) -> float:
	if absf(axis) < 0.05:
		return move_toward(current, 0.0, FRICTION * delta)
	var target := clampf(axis, -1.0, 1.0) * target_speed(running, crouching)
	return move_toward(current, target, ACCELERATION * delta)


static func is_running(speed: float) -> bool:
	return absf(speed) > WALK_SPEED + 20.0


static func animation_for(speed: float, crouching: bool) -> String:
	var moving := absf(speed) > MOVING
	if crouching:
		return "crouch_walk" if moving else "crouch_idle"
	if not moving:
		return "idle"
	return "run" if is_running(speed) else "walk"


## How far away the player can be heard.
static func noise_radius(speed: float, crouching: bool) -> float:
	if absf(speed) <= MOVING:
		return 0.0
	if crouching:
		return 60.0
	return 500.0 if is_running(speed) else 200.0


static func stride_length(speed: float, crouching: bool) -> float:
	if crouching:
		return 56.0
	return 104.0 if is_running(speed) else 72.0


static func drain_battery(battery: float, seconds: float, torch_on: bool) -> float:
	if not torch_on:
		return battery
	return maxf(0.0, battery - TORCH_DRAIN * seconds)


## The torch dims with the battery but never fails completely.
static func torch_strength(battery: float) -> float:
	return clampf(0.4 + battery / 100.0 * 0.75, 0.4, 1.0)


static func refill(battery: float) -> float:
	return minf(100.0, battery + BATTERY_REFILL)
