extends Node
## Scripted threats: the counting hunt, the tunnel chase and the corridor patrol.

signal caught

const Brain := preload("res://scripts/ai/creature_brain.gd")
const Motion := preload("res://scripts/player/player_motion.gd")

const HUNT_SPEED := 270.0
const CHASE_SPEED := 215.0
const CHASE_CRAWL_SPEED := 130.0
const PATROL_SPEED := 80.0
const PURSUE_SPEED := 240.0

var game: Node = null
var active := ""
var phase := ""

var _timer := 0.0
var _count := 0
var _last_seen := 0.0


func start(encounter_id: String) -> void:
	if active != "":
		return
	active = encounter_id
	_timer = 0.0
	_count = 0
	match encounter_id:
		"storage_hunt":
			phase = "wait"
			AudioDirector.play_music("tension")
		"tunnel_chase":
			_begin_chase()
		"restricted_patrol":
			_begin_patrol()
		_:
			push_warning("Unknown encounter: " + encounter_id)
			active = ""


func cancel() -> void:
	active = ""
	phase = ""
	AudioDirector.effect_loop("")
	if game != null and game.creature != null:
		game.creature.vanish()


## The danger is over but the creature has not finished leaving: the player may
## already walk out of the room.
func winding_down() -> bool:
	return phase in ["stop", "retreat", "leave", "depart"]


## How frightened the screen and the heartbeat should be, 0 to 1.
func tension() -> float:
	match active:
		"storage_hunt":
			return 0.85 if phase in ["search", "linger", "pursue", "caught"] else 0.45
		"tunnel_chase":
			return 0.4 if phase in ["stop", "retreat"] else 1.0
		"restricted_patrol":
			return 1.0 if phase in ["alert", "pursue", "caught"] else 0.35
		"ambush":
			return 1.0
	return 0.0


func _physics_process(delta: float) -> void:
	if active == "":
		return
	var creature: Node = game.creature
	creature.frozen = game.is_narrating()
	if creature.frozen:
		return
	_timer += delta
	if phase == "caught":
		if _timer > 1.1:
			active = ""
			phase = ""
			caught.emit()
		return
	match active:
		"storage_hunt":
			_tick_hunt(delta)
		"tunnel_chase":
			_tick_chase(delta)
		"restricted_patrol":
			_tick_patrol(delta)


func _next(new_phase: String) -> void:
	phase = new_phase
	_timer = 0.0


func _finish(encounter_id: String) -> void:
	active = ""
	phase = ""
	game.creature.vanish()
	game.restore_music()
	Events.encounter_finished.emit(encounter_id)


func _catch() -> void:
	_next("caught")
	game.creature.halt("reach")
	game.player.taken()
	AudioDirector.effect_loop("")
	AudioDirector.sfx("creature_screech")
	AudioDirector.sfx("stinger_hard")
	if Settings.is_mobile and Settings.get_value("vibration"):
		Input.vibrate_handheld(400)


## It comes for the player wherever they are (a wrong answer on the intercom).
func ambush() -> void:
	cancel()
	active = "ambush"
	var player: Node2D = game.player
	game.creature.appear(player.global_position.x + 150.0, -1.0)
	_catch()


## A brief, harmless sighting.
func glimpse(x: float) -> void:
	var creature: Node = game.creature
	creature.appear(x, -1.0)
	creature.modulate.a = 0.6
	creature.walk_to(x - 260.0, 215.0)
	creature.fade_out(0.9, 0.35)


func _pursue(speed: float, delta: float) -> void:
	var creature: Node = game.creature
	var target_x: float = game.player.global_position.x
	creature.drive(signf(target_x - creature.position.x), speed, delta, "chase")
	if absf(target_x - creature.position.x) < Brain.CATCH:
		_catch()


# --- Storage: it counts to seven, then comes looking ------------------------

func _hunt_down() -> void:
	_next("pursue")
	AudioDirector.effect_loop("")
	AudioDirector.sfx("creature_screech")
	AudioDirector.play_music("chase")


func _tick_hunt(delta: float) -> void:
	var creature: Node = game.creature
	var player: Node = game.player
	match phase:
		"wait":
			if _timer >= 2.6:
				_next("count")
		"count":
			if _timer >= 1.15:
				_timer = 0.0
				_count += 1
				AudioDirector.sfx("knock", -7.0 + _count)
				Events.caption.emit(tr("CNT_%d" % _count), 1.05)
				if _count >= 7:
					_next("enter")
		"enter":
			if _timer < 1.4:
				return
			var entry: Vector2 = game.room.anchor("hunt_entry")
			var player_x: float = player.global_position.x
			creature.appear(entry.x, signf(player_x - entry.x))
			AudioDirector.sfx("door_open")
			if player.is_hidden():
				creature.walk_to(player_x + signf(entry.x - player_x) * 140.0, 130.0)
				_next("search")
			else:
				_hunt_down()
		"search":
			if not player.is_hidden():
				_hunt_down()
			elif not creature.moving:
				creature.halt("search")
				AudioDirector.effect_loop("hum_child", -5.0)
				_next("linger")
		"linger":
			if not player.is_hidden():
				_hunt_down()
			elif _timer >= 6.5:
				AudioDirector.effect_loop("")
				creature.walk_to(game.room.anchor("hunt_entry").x, 170.0)
				_next("leave")
		"leave":
			var distance := absf(player.global_position.x - creature.position.x)
			if not player.is_hidden() and distance < 420.0:
				_hunt_down()
			elif not creature.moving or distance > 760.0:
				_finish("storage_hunt")
		"pursue":
			_pursue(HUNT_SPEED, delta)


# --- Tunnels: run -------------------------------------------------------------

func _begin_chase() -> void:
	phase = "run"
	var creature: Node = game.creature
	creature.appear(game.player.global_position.x - 520.0, 1.0)
	AudioDirector.play_music("chase")
	AudioDirector.sfx("creature_screech")


func _tick_chase(delta: float) -> void:
	var creature: Node = game.creature
	var player: Node = game.player
	match phase:
		"run":
			if _timer < 0.9:
				return
			var speed := CHASE_SPEED
			if game.room.is_low(creature.position.x):
				speed = CHASE_CRAWL_SPEED
			creature.drive(1.0, speed, delta, "chase")
			if player.global_position.x >= game.room.anchor("chase_finish").x:
				creature.halt("idle")
				_next("stop")
			elif Brain.catches(creature.position.x, player.global_position.x, false):
				_catch()
		"stop":
			if _timer > 1.0:
				creature.walk_to(creature.position.x - 420.0, 110.0)
				_next("retreat")
		"retreat":
			if _timer > 2.0:
				_finish("tunnel_chase")


# --- Restricted wing: stay unseen -------------------------------------------

func _begin_patrol() -> void:
	phase = "patrol"
	var creature: Node = game.creature
	creature.appear(game.room.anchor("patrol_max").x, -1.0)
	creature.walk_to(game.room.anchor("patrol_min").x, PATROL_SPEED)
	AudioDirector.play_music("tension")


func _detects() -> bool:
	var creature: Node = game.creature
	var player: Node = game.player
	if player.is_hidden():
		return false
	var noise := Motion.noise_radius(player.velocity.x, player.crouched)
	return (Brain.sees(creature.position.x, creature.facing, player.global_position.x, false,
			player.torch.is_lit(), player.crouched)
			or Brain.hears(creature.position.x, player.global_position.x, noise))


func _alert() -> void:
	_last_seen = game.player.global_position.x
	game.creature.face(_last_seen - game.creature.position.x)
	game.creature.halt("search")
	AudioDirector.sfx("creature_click")
	Events.caption.emit(tr("CAP_ALERT"), 1.2)
	_next("alert")


func _tick_patrol(delta: float) -> void:
	var creature: Node = game.creature
	var player: Node = game.player
	var player_x: float = player.global_position.x
	var distance := absf(player_x - creature.position.x)
	if player_x >= game.room.anchor("patrol_finish").x and phase != "pursue" and phase != "depart":
		creature.walk_to(game.room.anchor("patrol_min").x, 110.0)
		_next("depart")
	match phase:
		"patrol":
			if _detects():
				_alert()
			elif not creature.moving:
				creature.halt("search")
				_next("pause")
		"pause":
			if _detects():
				_alert()
			elif _timer > 1.8:
				var low: float = game.room.anchor("patrol_min").x
				var high: float = game.room.anchor("patrol_max").x
				var at_high := absf(creature.position.x - high) < absf(creature.position.x - low)
				creature.walk_to(low if at_high else high, PATROL_SPEED)
				_next("patrol")
		"alert":
			if _timer > 0.65:
				if player.is_hidden() and distance > 200.0:
					creature.walk_to(_last_seen, 150.0)
					_next("investigate")
				else:
					AudioDirector.sfx("creature_screech")
					_next("pursue")
		"pursue":
			if player.is_hidden() and distance > 200.0:
				creature.walk_to(_last_seen, 150.0)
				_next("investigate")
			else:
				if not player.is_hidden():
					_last_seen = player_x
				_pursue(PURSUE_SPEED, delta)
		"investigate":
			if _detects():
				_alert()
			elif not creature.moving:
				creature.halt("search")
				_next("pause")
		"depart":
			if not creature.moving or distance > 760.0:
				_finish("restricted_patrol")
