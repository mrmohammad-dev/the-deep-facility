extends Node
## Everything that belongs to one playthrough and goes into a save file.

const Inventory = preload("res://scripts/inventory/inventory.gd")
const SAVE_VERSION := 1
const MAX_BATTERY := 100.0

var started := false
var flags: Dictionary = {}
var inventory := Inventory.new()
var documents: Array[String] = []
var audio_logs: Array[String] = []
var solved_puzzles: Array[String] = []
var current_room := "entrance"
var spawn_id := "start"
var spawn_x := -1.0
var objective := ""
var chapter := 1
var battery := MAX_BATTERY
var playtime := 0.0


func reset() -> void:
	_clear()
	for item_id in Narrative.starting_items:
		inventory.add(item_id)
	for doc_id in Narrative.starting_documents:
		documents.append(doc_id)
	started = true


func _clear() -> void:
	flags = {}
	inventory = Inventory.new()
	documents = []
	audio_logs = []
	solved_puzzles = []
	current_room = "entrance"
	spawn_id = "start"
	spawn_x = -1.0
	objective = ""
	chapter = 1
	battery = MAX_BATTERY
	playtime = 0.0


func has_flag(flag: String) -> bool:
	return bool(flags.get(flag, false))


func set_flag(flag: String) -> void:
	if has_flag(flag):
		return
	flags[flag] = true
	Events.flag_changed.emit(flag)


func has_item(item_id: String) -> bool:
	return inventory.contains(item_id)


func add_item(item_id: String) -> bool:
	if not inventory.add(item_id):
		return false
	Events.item_added.emit(item_id)
	return true


func remove_item(item_id: String) -> bool:
	if not inventory.remove(item_id):
		return false
	Events.item_removed.emit(item_id)
	return true


func combine_items(first: String, second: String) -> String:
	var result := inventory.combine(Narrative.recipes, first, second)
	if result != "":
		Events.item_removed.emit(first)
		Events.item_removed.emit(second)
		Events.item_added.emit(result)
	return result


func add_document(doc_id: String) -> bool:
	if documents.has(doc_id):
		return false
	documents.append(doc_id)
	Events.document_added.emit(doc_id)
	return true


func add_audio_log(log_id: String) -> bool:
	if audio_logs.has(log_id):
		return false
	audio_logs.append(log_id)
	Events.audio_log_added.emit(log_id)
	return true


func is_solved(puzzle_id: String) -> bool:
	return solved_puzzles.has(puzzle_id)


func solve_puzzle(puzzle_id: String) -> void:
	if is_solved(puzzle_id):
		return
	solved_puzzles.append(puzzle_id)
	Events.puzzle_solved.emit(puzzle_id)


func set_objective(key: String) -> void:
	if objective == key:
		return
	objective = key
	Events.objective_changed.emit(key)


func drawings_found() -> int:
	var count := 0
	for item_id in inventory.items:
		if Narrative.drawing_number(item_id) > 0:
			count += 1
	return count


func to_dict() -> Dictionary:
	return {
		"version": SAVE_VERSION,
		"flags": flags.duplicate(),
		"inventory": Array(inventory.items),
		"documents": Array(documents),
		"audio_logs": Array(audio_logs),
		"solved_puzzles": Array(solved_puzzles),
		"current_room": current_room,
		"spawn_id": spawn_id,
		"spawn_x": spawn_x,
		"objective": objective,
		"chapter": chapter,
		"battery": battery,
		"playtime": playtime,
	}


## Replaces the current state. Returns false, leaving state alone, on bad data.
func from_dict(data: Dictionary) -> bool:
	if int(data.get("version", -1)) != SAVE_VERSION:
		return false
	if not (data.get("flags") is Dictionary and data.get("inventory") is Array and data.get("current_room") is String):
		return false
	_clear()
	flags = data["flags"].duplicate()
	inventory.items.assign(data["inventory"])
	documents.assign(data.get("documents", []))
	audio_logs.assign(data.get("audio_logs", []))
	solved_puzzles.assign(data.get("solved_puzzles", []))
	current_room = data["current_room"]
	spawn_id = str(data.get("spawn_id", "start"))
	spawn_x = float(data.get("spawn_x", -1.0))
	objective = str(data.get("objective", ""))
	chapter = int(data.get("chapter", 1))
	battery = clampf(float(data.get("battery", MAX_BATTERY)), 0.0, MAX_BATTERY)
	playtime = float(data.get("playtime", 0.0))
	started = true
	return true
