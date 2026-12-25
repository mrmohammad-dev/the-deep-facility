extends "res://tests/test_case.gd"
## Doors, pickups, papers, terminals, hiding places and trigger strips.

const Door := preload("res://scripts/interactions/door.gd")
const Pickup := preload("res://scripts/interactions/pickup.gd")
const DocumentPickup := preload("res://scripts/interactions/document_pickup.gd")
const AudioPickup := preload("res://scripts/interactions/audio_pickup.gd")
const BatteryPickup := preload("res://scripts/interactions/battery_pickup.gd")
const ExaminePoint := preload("res://scripts/interactions/examine_point.gd")
const UsePoint := preload("res://scripts/interactions/use_point.gd")
const PuzzleTerminal := preload("res://scripts/interactions/puzzle_terminal.gd")
const HidingSpot := preload("res://scripts/interactions/hiding_spot.gd")
const TriggerZone := preload("res://scripts/interactions/trigger_zone.gd")

const SCENE := "res://scenes/interactions/%s.tscn"


func test_a_locked_door_explains_itself_then_opens() -> void:
	reset_state()
	var door: Door = scene_of(SCENE % "door")
	door.interact_id = "test_door"
	door.requires = PackedStringArray(["flag:key=door_needs_card"])
	door.target_room = "security"
	door.target_spawn = "from_entrance"
	place(door)
	var said: Array = []
	var went: Array = []
	var on_say := func(key: String) -> void: said.append(key)
	var on_go := func(room_id: String, spawn_id: String) -> void: went.append([room_id, spawn_id])
	Events.request_dialogue.connect(on_say)
	Events.request_room.connect(on_go)
	door.interact(null)
	equal(said, ["door_needs_card"], "a locked door says why")
	check(went.is_empty(), "and stays shut")
	GameState.set_flag("key")
	door.interact(null)
	equal(went, [["security", "from_entrance"]], "then it opens")
	Events.request_dialogue.disconnect(on_say)
	Events.request_room.disconnect(on_go)
	done()


func test_picking_something_up() -> void:
	reset_state()
	var item: Pickup = scene_of(SCENE % "pickup")
	item.interact_id = "fuse"
	item.item_id = "fuse"
	place(item)
	check(item.is_available(), "it lies there")
	var used: Array = []
	var on_used := func(id: String) -> void: used.append(id)
	Events.interacted.connect(on_used)
	item.interact(null)
	check(GameState.has_item("fuse") and GameState.has_flag("picked_fuse"), "he has it")
	check(not item.visible and not item.is_available(), "it is gone from the floor")
	equal(used, ["fuse"], "the story is told")
	var again: Pickup = scene_of(SCENE % "pickup")
	again.interact_id = "fuse"
	again.item_id = "fuse"
	place(again)
	check(not again.is_available(), "it stays gone when the room is loaded again")
	Events.interacted.disconnect(on_used)
	done()


func test_papers_tapes_and_batteries() -> void:
	reset_state()
	var paper: DocumentPickup = scene_of(SCENE % "document_pickup")
	paper.interact_id = "read_doc_news"
	paper.doc_id = "doc_news"
	place(paper)
	var tape: AudioPickup = scene_of(SCENE % "audio_pickup")
	tape.interact_id = "play_log_ortiz"
	tape.log_id = "log_ortiz"
	place(tape)
	var shown: Array = []
	var on_shown := func(id: String) -> void: shown.append(id)
	Events.request_document.connect(on_shown)
	Events.request_audio_log.connect(on_shown)
	paper.interact(null)
	tape.interact(null)
	equal(shown, ["doc_news", "log_ortiz"], "both are presented")
	check(GameState.documents.has("doc_news") and GameState.audio_logs.has("log_ortiz"), "both are kept")
	check(paper.is_available() and tape.is_available(), "both can be used again")
	Events.request_document.disconnect(on_shown)
	Events.request_audio_log.disconnect(on_shown)
	GameState.battery = 20.0
	var cells: BatteryPickup = scene_of(SCENE % "battery_pickup")
	cells.interact_id = "battery_test"
	place(cells)
	cells.interact(null)
	near(GameState.battery, 55.0, 0.01, "batteries recharge the torch")
	check(not cells.is_available(), "once")
	done()


func test_terminals_introduce_themselves_once() -> void:
	reset_state()
	var terminal: PuzzleTerminal = scene_of(SCENE % "puzzle_terminal")
	terminal.interact_id = "puzzle_timeline"
	terminal.puzzle_id = "timeline"
	terminal.intro_key = "ex_cabinet_locked"
	place(terminal)
	var sequences: Array = []
	var opened: Array = []
	var on_sequence := func(steps: Array) -> void: sequences.append(steps)
	var on_puzzle := func(puzzle_id: String) -> void: opened.append(puzzle_id)
	Events.request_sequence.connect(on_sequence)
	Events.request_puzzle.connect(on_puzzle)
	terminal.interact(null)
	equal(sequences.size(), 1, "a few words first")
	check(opened.is_empty(), "the screen follows the words")
	terminal.interact(null)
	equal(opened, ["timeline"], "then straight to the screen")
	GameState.solve_puzzle("timeline")
	terminal.interact(null)
	equal(opened.size(), 1, "a solved puzzle stays solved")
	Events.request_sequence.disconnect(on_sequence)
	Events.request_puzzle.disconnect(on_puzzle)
	done()


func test_a_lever_asks_before_it_acts() -> void:
	reset_state()
	var lever: UsePoint = scene_of(SCENE % "use_point")
	lever.interact_id = "con_purge"
	lever.confirm_key = "CONFIRM_PURGE"
	place(lever)
	var asked: Array = []
	var on_ask := func(message_key: String, id: String) -> void: asked.append([message_key, id])
	Events.request_confirm.connect(on_ask)
	lever.interact(null)
	equal(asked, [["CONFIRM_PURGE", "con_purge"]], "it asks")
	Events.request_confirm.disconnect(on_ask)
	done()


func test_flags_show_hide_and_disable_things() -> void:
	reset_state()
	var spot: ExaminePoint = scene_of(SCENE % "examine_point")
	spot.interact_id = "x"
	spot.visible_if_flags = PackedStringArray(["a"])
	spot.hidden_if_flags = PackedStringArray(["b"])
	spot.disabled_if_flags = PackedStringArray(["c"])
	place(spot)
	check(not spot.visible, "not yet there")
	GameState.set_flag("a")
	check(spot.is_available(), "revealed")
	GameState.set_flag("c")
	check(spot.visible and not spot.is_available(), "still seen, no longer used")
	GameState.set_flag("b")
	check(not spot.visible, "hidden")
	done()


func test_hiding() -> void:
	reset_state()
	var player := spawn_player(300.0)
	var locker: HidingSpot = scene_of(SCENE % "hiding_spot")
	locker.position = Vector2(300, Room.FLOOR_Y)
	place(locker)
	await frames(2)
	locker.interact(player)
	check(player.is_hidden() and not player.sprite.visible, "out of sight")
	check(not player.torch.is_lit(), "the torch is off")
	player.leave_hiding()
	check(not player.is_hidden() and player.sprite.visible, "out again")
	done()


func test_a_trigger_strip_fires_once_a_visit() -> void:
	reset_state()
	var zone: TriggerZone = scene_of(SCENE % "trigger_zone")
	zone.zone_id = "test_zone"
	zone.width = 100.0
	zone.position = Vector2(600, Room.FLOOR_Y)
	place(zone)
	var entered: Array = []
	var on_enter := func(zone_id: String) -> void: entered.append(zone_id)
	Events.zone_entered.connect(on_enter)
	var player := spawn_player(400.0)
	await frames(4)
	check(entered.is_empty(), "nothing before he steps in")
	player.global_position.x = 600.0
	await frames(5)
	equal(entered, ["test_zone"], "stepping in is noticed")
	player.global_position.x = 400.0
	await frames(5)
	player.global_position.x = 600.0
	await frames(5)
	equal(entered.size(), 1, "only once")
	Events.zone_entered.disconnect(on_enter)
	done()


## Every object in every room must be the chosen target from somewhere.
func test_everything_in_every_room_can_be_reached() -> void:
	var rooms := room_data()
	for room_id: String in rooms:
		reset_state()
		var entries: Array = rooms[room_id]["doors"] + rooms[room_id]["interactables"]
		var room := load_room(room_id)
		var player := spawn_player(200.0)
		await frames(2)
		var later: Array = []
		for entry: Dictionary in entries:
			if entry["visible_if"].is_empty():
				await _expect_reach(room, player, str(entry["id"]))
			else:
				later.append(entry)
		for entry: Dictionary in later:
			for flag in entry["visible_if"]:
				GameState.set_flag(str(flag))
			await _expect_reach(room, player, str(entry["id"]))
		drop(player)
		drop(room)
		await frames(2)
	done()


func _expect_reach(room: Room, player: Player, interact_id: String) -> void:
	var thing := find_interactable(room, interact_id)
	if not check(thing != null, "%s/%s is missing" % [room.room_id, interact_id]):
		return
	for offset: float in [0.0, -30.0, 30.0, -60.0, 60.0, -80.0, 80.0]:
		player.global_position.x = thing.global_position.x + offset
		await frames(3)
		if player.target == thing:
			check(true, "")
			return
	check(false, "%s/%s can never be chosen" % [room.room_id, interact_id])
