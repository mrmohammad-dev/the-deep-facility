extends Node
## Turns what the player does into the scripted sequences in story.json, and
## runs them one at a time.

const Rules := preload("res://scripts/story/story_rules.gd")

var game: Node = null
var locked := false

var _queue: Array = []
var _pending: Dictionary = {}
var _running := false
var _generation := 0


func _ready() -> void:
	Events.room_entered.connect(_on_room_entered)
	Events.interacted.connect(_on_interacted)
	Events.zone_entered.connect(_on_zone_entered)
	Events.item_added.connect(_on_item_added)
	Events.document_closed.connect(_on_document_closed)
	Events.audio_finished.connect(_on_audio_finished)
	Events.puzzle_solved.connect(_on_puzzle_solved)
	Events.encounter_finished.connect(_on_encounter_finished)
	Events.request_dialogue.connect(say)
	Events.request_sequence.connect(run)


func _on_room_entered(ref: String) -> void:
	handle("room_entered", ref)


func _on_interacted(ref: String) -> void:
	handle("interacted", ref)


func _on_zone_entered(ref: String) -> void:
	handle("zone_entered", ref)


func _on_item_added(ref: String) -> void:
	handle("item_added", ref)


func _on_document_closed(ref: String) -> void:
	handle("document_closed", ref)


func _on_audio_finished(ref: String) -> void:
	handle("audio_finished", ref)


func _on_puzzle_solved(ref: String) -> void:
	handle("puzzle_solved", ref)


func _on_encounter_finished(ref: String) -> void:
	handle("encounter_finished", ref)


func handle(kind: String, ref: String) -> void:
	for event in Rules.matching_events(Narrative.events, kind, ref, GameState):
		var id := str(event.get("id", ""))
		if _pending.has(id):
			continue
		_pending[id] = true
		_queue.append({"id": id, "steps": event.get("do", []), "once": bool(event.get("once", true))})
	_pump()


## Queues one line of dialogue behind whatever is already playing.
func say(key: String) -> void:
	_queue.append({"id": "", "steps": [{"say": key}], "once": false})
	_pump()


func run(steps: Array) -> void:
	_queue.append({"id": "", "steps": steps, "once": false})
	_pump()


func is_busy() -> bool:
	return _running


## Forgets everything queued (used when reloading a checkpoint).
func reset() -> void:
	_generation += 1
	_queue.clear()
	_pending.clear()
	_running = false
	locked = false


func _pump() -> void:
	if not _running and not _queue.is_empty():
		_work()


func _work() -> void:
	_running = true
	var generation := _generation
	while not _queue.is_empty():
		var entry: Dictionary = _queue.pop_front()
		for step in entry["steps"]:
			await _execute(step, entry)
			if generation != _generation:
				return
		locked = false
		if entry["id"] != "":
			_pending.erase(entry["id"])
			if entry["once"]:
				GameState.set_flag("ev_" + entry["id"])
	_running = false


func _execute(step: Dictionary, entry: Dictionary) -> void:
	if step.has("lock"):
		locked = bool(step["lock"])
	elif step.has("wait"):
		await get_tree().create_timer(float(step["wait"]), false).timeout
	elif step.has("say"):
		await game.say(str(step["say"]))
	elif step.has("objective"):
		GameState.set_objective(str(step["objective"]))
	elif step.has("chapter"):
		game.set_chapter(int(step["chapter"]))
	elif step.has("flag"):
		GameState.set_flag(str(step["flag"]))
	elif step.has("give"):
		GameState.add_item(str(step["give"]))
	elif step.has("take"):
		GameState.remove_item(str(step["take"]))
	elif step.has("sfx"):
		AudioDirector.sfx(str(step["sfx"]))
	elif step.has("lights"):
		game.set_lights(str(step["lights"]))
	elif step.has("checkpoint"):
		# Everything before this step has happened, so the event counts as done.
		if entry["id"] != "" and entry["once"]:
			GameState.set_flag("ev_" + entry["id"])
		game.checkpoint(true)
	elif step.has("encounter"):
		game.encounters.start(str(step["encounter"]))
	elif step.has("glimpse"):
		game.encounters.glimpse(float(step["glimpse"]))
	elif step.has("ambush"):
		game.encounters.ambush()
	elif step.has("puzzle"):
		game.open_puzzle(str(step["puzzle"]))
	elif step.has("creature"):
		game.creature.halt(str(step["creature"]))
	elif step.has("audio_log"):
		await game.play_log_and_wait(str(step["audio_log"]))
	elif step.has("document"):
		await game.show_document_and_wait(str(step["document"]))
	elif step.has("toast"):
		game.toast_key(str(step["toast"]))
	elif step.has("ending"):
		await game.play_ending(str(step["ending"]))
	elif step.has("flashback"):
		game.set_flashback(str(step["flashback"]))
	elif step.has("npc"):
		game.show_npc(str(step["npc"]))
	elif step.has("shake"):
		game.shake(float(step["shake"]))
	elif step.has("music"):
		game.set_music(str(step["music"]))
	else:
		push_warning("Unknown story step: %s" % str(step))
