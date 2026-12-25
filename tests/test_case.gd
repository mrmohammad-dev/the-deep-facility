extends RefCounted
## Base class of the test suites. Every method named test_* is run once and must
## end with done(), so that a script error can never pass unnoticed.

const Player := preload("res://scripts/player/player.gd")
const Room := preload("res://scripts/environments/room.gd")
const Interactable := preload("res://scripts/interactions/interactable.gd")

const ACTIONS := ["move_left", "move_right", "move_up", "crouch", "run", "interact", "flashlight",
		"pause", "inventory"]

var tree: SceneTree
var host: Node
var current := ""
var checks := 0
var failures: Array[String] = []
var finished: Array[String] = []

var _placed: Array = []


# --- Assertions --------------------------------------------------------------

func check(condition: bool, message: String) -> bool:
	checks += 1
	if not condition:
		failures.append("%s: %s" % [current, message])
	return condition


func equal(actual: Variant, expected: Variant, message: String) -> bool:
	var numbers := [TYPE_INT, TYPE_FLOAT]
	var texts := [TYPE_STRING, TYPE_STRING_NAME]
	var comparable := typeof(actual) == typeof(expected)
	if numbers.has(typeof(actual)) and numbers.has(typeof(expected)):
		comparable = true
	if texts.has(typeof(actual)) and texts.has(typeof(expected)):
		comparable = true
	var same: bool = comparable and actual == expected
	return check(same, "%s (expected %s, got %s)" % [message, expected, actual])


func near(actual: float, expected: float, tolerance: float, message: String) -> bool:
	return check(absf(actual - expected) <= tolerance,
			"%s (expected %s, got %s)" % [message, expected, actual])


func done() -> void:
	finished.append(current)


# --- Setting up and clearing away --------------------------------------------

## A new game, default settings, no saves, nothing pressed, normal speed.
func reset_state() -> void:
	release_inputs()
	Engine.time_scale = 1.0
	tree.paused = false
	Settings.values = Settings.DEFAULTS.duplicate()
	Settings.endings_seen = []
	Loc.apply()
	for slot: String in SaveSystem.ALL_SLOTS:
		SaveSystem.delete_slot(slot)
	GameState.reset()


func release_inputs() -> void:
	Input.flush_buffered_events()
	for action: String in ACTIONS:
		Input.action_release(action)


## Adds a node for the length of the current test.
func place(node: Node) -> Node:
	host.add_child(node)
	_placed.append(node)
	return node


## Takes a placed node out of the tree straight away.
func drop(node: Node) -> void:
	if not is_instance_valid(node):
		return
	if node.get_parent() != null:
		node.get_parent().remove_child(node)
	node.queue_free()


func cleanup() -> void:
	release_inputs()
	Engine.time_scale = 1.0
	tree.paused = false
	for node in _placed:
		if is_instance_valid(node):
			drop(node)
	_placed.clear()


# --- Scenes ------------------------------------------------------------------

func scene_of(path: String) -> Node:
	var scene: PackedScene = load(path)
	return scene.instantiate()


func load_room(room_id: String) -> Room:
	var room: Room = scene_of("res://scenes/environments/rooms/%s.tscn" % room_id)
	place(room)
	return room


func spawn_player(x: float) -> Player:
	var player: Player = scene_of("res://scenes/player/player.tscn")
	place(player)
	player.global_position = Vector2(x, Room.FLOOR_Y)
	return player


func room_data() -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/rooms.json"))
	return parsed if parsed is Dictionary else {}


func find_interactable(room: Node, interact_id: String) -> Interactable:
	var group := room.get_node_or_null("Interactables")
	if group == null:
		return null
	for node in group.get_children():
		var thing := node as Interactable
		if thing != null and thing.interact_id == interact_id:
			return thing
	return null


func files_in(folder: String, ending: String) -> Array:
	var found: Array = []
	for file_name in DirAccess.get_files_at(folder):
		if file_name.ends_with(ending):
			found.append(folder.path_join(file_name))
	for dir_name in DirAccess.get_directories_at(folder):
		found.append_array(files_in(folder.path_join(dir_name), ending))
	return found


# --- Waiting -----------------------------------------------------------------

func frames(count: int) -> void:
	for i in count:
		await tree.physics_frame


## Waits until `ready` returns true. False if `seconds` of real time pass first.
func wait_until(ready: Callable, seconds := 10.0) -> bool:
	var deadline := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not ready.call():
		if Time.get_ticks_msec() > deadline:
			return false
		await tree.process_frame
	return true
