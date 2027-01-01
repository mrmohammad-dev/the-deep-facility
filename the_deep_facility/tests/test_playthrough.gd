extends "res://tests/test_case.gd"
## Plays the game from the first line to all three endings in the real game
## scene. Elias is moved straight to each thing, but the doors, locks, trigger
## strips, story events, menus, puzzles and encounters are the real ones.

const Game := preload("res://scripts/main/game.gd")
const Screen := preload("res://scripts/ui/screen.gd")
const Journal := preload("res://scripts/ui/journal.gd")
const DocumentViewer := preload("res://scripts/ui/document_viewer.gd")
const ConfirmDialog := preload("res://scripts/ui/confirm_dialog.gd")
const PauseMenu := preload("res://scripts/ui/pause_menu.gd")
const SaveLoadMenu := preload("res://scripts/ui/save_load_menu.gd")
const EndingScreen := preload("res://scripts/ui/ending_screen.gd")
const Keypad := preload("res://scripts/puzzles/keypad_screen.gd")
const Breaker := preload("res://scripts/puzzles/breaker_screen.gd")
const Timeline := preload("res://scripts/puzzles/timeline_screen.gd")
const Voices := preload("res://scripts/puzzles/voices_screen.gd")
const Alcoves := preload("res://scripts/puzzles/alcoves_screen.gd")
const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")

## Game seconds per real second.
const SPEED := 8.0

var game: Game = null

var _stuck := false


func test_from_the_front_door_to_all_three_endings() -> void:
	reset_state()
	Engine.time_scale = SPEED
	await _open_game()
	await _the_gatehouse()
	await _the_offices()
	await _the_laboratories()
	await _the_storeroom_and_tunnels()
	await _the_power_room()
	await _below()
	await _the_choice()
	await _continue_and_choose("con_purge", "sealed")
	await _continue_and_choose("con_stay", "stay")
	await _close_game()
	equal(Settings.endings_seen.size(), 3, "all three endings are recorded")
	done()


# --- The route -----------------------------------------------------------------

func _the_gatehouse() -> void:
	equal(GameState.current_room, "entrance", "the game begins outside")
	equal(GameState.objective, "OBJ_ENTER", "with its first objective")
	await _expect_locked("security")
	await _do("entrance_reader")
	check(GameState.has_flag("gate_opened"), "Jonah's card opens the blast door")
	await _go("security")
	await _check_pause_and_saving()
	await _expect_locked("reception")
	await _do("read_doc_ortiz_log")
	await _do("play_log_ortiz")
	await _do("drawing_1")
	var keypad: Keypad = await _open_puzzle("puzzle_gate", Keypad)
	if keypad != null:
		for digit in Logic.GATE_CODE:
			keypad.press(digit)
		await _settle("the security gate")
	check(GameState.has_flag("gate_unlocked"), "the stopped clocks give the code")
	await _go("reception")


func _the_offices() -> void:
	for room_id: String in ["labs", "medical", "storage", "power", "restricted"]:
		await _expect_locked(room_id)
	await _go("offices")
	await _do("read_doc_jonah_letter")
	await _do("offices_bookshelf")
	check(not GameState.has_flag("bookshelf_open"), "the shelf means nothing before the photograph")
	await _do("offices_photo")
	await _do("offices_bookshelf")
	check(GameState.has_flag("bookshelf_open"), "the photograph shows where to look")
	await _do("keycard_l2")
	await _do("read_doc_incident_report")
	await _do("play_log_sayle")
	await _go("study")
	await _do("read_doc_jonah_journal")
	await _do("drawing_2")
	await _go("offices")
	await _go("reception")


func _the_laboratories() -> void:
	await _go("labs")
	await _walk_into(1400.0)
	await _settle("the shape in the laboratory")
	await _do("read_doc_memo_mimicry")
	await _do("play_log_okafor_1")
	await _do("splicing_kit")
	await _do("read_doc_animal_trials")
	await _do("drawing_5")
	await _go("archives")
	await _do("read_doc_clara_card")
	var timeline: Timeline = await _open_puzzle("puzzle_timeline", Timeline)
	if timeline != null:
		for pick: int in [0, 3, 2, 4]:
			timeline._press(pick)
		timeline._submit()
		await _settle("the locked cabinet")
	check(GameState.has_item("medical_key"), "the timeline gives up the key")
	check(GameState.documents.has("doc_sayle_order"), "and the order")
	await _go("labs")
	await _go("reception")
	await _go("medical")
	await _do("tape_damaged")
	await _do("drawing_3")
	await _do("read_doc_petra_notes")
	await _repair_the_tape()
	await _do("med_recorder")
	check(GameState.has_flag("lullaby_heard"), "the lullaby plays")
	await _do("play_log_okafor_2")
	await _go("reception")


func _the_storeroom_and_tunnels() -> void:
	await _go("storage")
	await _be_caught()
	await _hide_through_the_count()
	check(GameState.has_flag("storage_hunt_done"), "the count is survived")
	await _do("fuse")
	await _do("drawing_4")
	await _do("read_doc_maintenance")
	await _go("tunnels")
	await _outrun_it()
	check(GameState.has_flag("chase_done"), "the chase is survived")
	await _go("power")


func _the_power_room() -> void:
	await _do("read_doc_fuel_log")
	await _do("puzzle_breaker")
	check(_top() == null, "the board is dead without a fuse")
	await _do("power_fusebox")
	check(GameState.has_flag("fuse_in") and not GameState.has_item("fuse"), "the fuse is fitted")
	var board: Breaker = await _open_puzzle("puzzle_breaker", Breaker)
	if board != null:
		for switch_id: String in Logic.BREAKER_ORDER:
			board.press(switch_id)
		await _settle("the power coming back")
	check(GameState.has_flag("power_on"), "the lights come back")
	await _do("victor_badge")
	check(GameState.has_flag("victor_admitted"), "the badge says whose it was")
	await _do("drawing_6")
	await _do("read_doc_breaker_card")
	await _go("reception")


func _below() -> void:
	await _go("restricted")
	await _slip_past_it()
	check(GameState.has_flag("patrol_done"), "the patrol is passed")
	await _do("read_doc_trial7_log")
	await _do("play_log_jonah_day40")
	await _go("observation")
	await _expect_locked("containment")
	await _do("drawing_7")
	await _do("ex_camp")
	await _do("read_doc_jonah_camp")
	await _do("puzzle_voices")
	check(_top() == null, "the intercom waits for his father's last tape")
	await _do("play_log_jonah_final")
	check(GameState.has_flag("jonah_final_heard"), "the last recording is heard")
	await _answer_the_wrong_voice()
	var intercom: Voices = await _open_puzzle("puzzle_voices", Voices)
	if intercom != null:
		for answer: int in Logic.VOICE_ANSWERS:
			intercom._choose(answer)
		await _settle("Victor's confession")
	check(GameState.has_flag("victor_confessed"), "the real voice is found")
	await _go("containment")


func _the_choice() -> void:
	await _walk_into(430.0)
	await _settle("Victor on the stairs")
	check(GameState.has_flag("victor_arrived"), "Victor comes down")
	if not _stuck:
		check(game._save_to("3"), "a save before the choice")
	var hollows: Alcoves = await _open_puzzle("puzzle_alcoves", Alcoves)
	if hollows != null:
		hollows._choose(Logic.ALCOVE_ANSWER)
	await _expect_ending("found")


## Loads the save made before the choice, as the Continue button would.
func _continue_and_choose(lever_id: String, ending_id: String) -> void:
	await _close_game()
	if _stuck:
		return
	Engine.time_scale = SPEED
	check(SaveSystem.load_game("3"), "the save loads")
	await _open_game()
	equal(GameState.current_room, "containment", "restored to the same room")
	check(GameState.has_flag("victor_arrived"), "with Victor there")
	equal(GameState.drawings_found(), 7, "and every drawing")
	var asked := func() -> bool: return _top() is ConfirmDialog
	for yes: bool in [false, true]:
		if not await _use(lever_id):
			return
		if not await _until("the question", asked):
			return
		(_top() as ConfirmDialog)._answer(yes)
		if not yes:
			await _settle("declining")
			check(not game.ending, "saying no changes nothing")
	await _expect_ending(ending_id)


# --- Set pieces ------------------------------------------------------------------

func _check_pause_and_saving() -> void:
	if _stuck:
		return
	game.cancel()
	await _read_frames(2)
	if not check(_top() is PauseMenu and tree.paused, "Esc and Back pause the game"):
		return
	(_top() as PauseMenu).chosen.emit("save")
	await _read_frames(2)
	if check(_top() is SaveLoadMenu, "the save screen opens"):
		(_top() as SaveLoadMenu).chosen.emit("1")
	await _read_frames(2)
	equal(SaveSystem.read_slot("1").get("current_room"), GameState.current_room, "a manual save")
	game.cancel()
	await _read_frames(2)
	var held: Control = game.get_viewport().gui_get_focus_owner()
	check(held != null and _top().is_ancestor_of(held), "the keyboard goes back to the pause menu")
	game.cancel()
	await _read_frames(2)
	check(game._stack.is_empty() and not tree.paused, "Back closes the menus again")
	game.open_journal()
	await _read_frames(2)
	for pressed: bool in [true, false]:
		var tab_key := InputEventKey.new()
		tab_key.keycode = KEY_TAB
		tab_key.physical_keycode = KEY_TAB
		tab_key.pressed = pressed
		host.get_viewport().push_input(tab_key)
	await _read_frames(2)
	check(game._stack.is_empty() and not tree.paused, "Tab closes the journal")


## Combines the tape and the splicing kit on the journal screen.
func _repair_the_tape() -> void:
	if _stuck:
		return
	game.open_journal()
	await _read_frames(2)
	if not check(_top() is Journal, "the journal opens"):
		return
	var journal: Journal = _top()
	journal._pick("tape_damaged")
	journal._start_combine()
	journal._pick("splicing_kit")
	check(GameState.has_item("tape_lullaby"), "the tape is spliced")
	journal.on_cancel()
	await _settle("the repaired tape")


## Standing in the open while it counts is fatal; the checkpoint brings him back.
func _be_caught() -> void:
	await _walk_into(1500.0)
	if not await _until("the counting", _encounter_is.bind("storage_hunt")):
		return
	var dead := func() -> bool: return game.dying
	if not await _until("being found", dead, 90.0):
		return
	await _settle("waking at the checkpoint")
	equal(GameState.current_room, "storage", "death returns to the last checkpoint")
	check(not GameState.has_flag("storage_hunt_done"), "and the hunt still lies ahead")
	check(game.encounters.active == "" and not game.creature.visible, "it is gone again")


func _hide_through_the_count() -> void:
	await _walk_into(1500.0)
	if not await _until("the counting", _encounter_is.bind("storage_hunt")):
		return
	if not await _use("hide_storage_1720"):
		return
	check(game.player.is_hidden(), "he gets into the locker")
	if not await _until("it to give up", _encounter_is.bind(""), 90.0):
		return
	check(not game.dying, "hidden, he is not found")
	game.player.leave_hiding()
	await _settle("the end of the count")


func _outrun_it() -> void:
	await _walk_into(800.0)
	if not await _until("the chase", _encounter_is.bind("tunnel_chase")):
		return
	game.player.global_position.x = 3280.0
	if await _until("the end of the chase", _encounter_is.bind(""), 90.0):
		await _settle("getting away")


func _slip_past_it() -> void:
	await _walk_into(750.0)
	if not await _until("the patrol", _encounter_is.bind("restricted_patrol")):
		return
	game.player.global_position.x = 2160.0
	if await _until("it to move off", _encounter_is.bind(""), 90.0):
		await _settle("slipping past")


## Answering the mimic is fatal too.
func _answer_the_wrong_voice() -> void:
	var intercom: Voices = await _open_puzzle("puzzle_voices", Voices)
	if intercom == null:
		return
	intercom._choose(1 - int(Logic.VOICE_ANSWERS[0]))
	var dead := func() -> bool: return game.dying
	if not await _until("the mimic", dead):
		return
	await _settle("waking at the checkpoint")
	equal(GameState.current_room, "observation", "back to the checkpoint")
	check(GameState.has_flag("jonah_final_heard") and not GameState.has_flag("victor_confessed"),
			"nothing is lost but the mistake")


func _expect_ending(ending_id: String) -> void:
	if _stuck:
		return
	var shown := func() -> bool: return _ending_screen() != null and not game.director.is_busy()
	if not await _until("the '%s' ending" % ending_id, shown, 90.0):
		return
	check(Settings.endings_seen.has(ending_id), "the '%s' ending is recorded" % ending_id)
	var screen := _ending_screen()
	equal(screen.ending_id, ending_id, "the right epilogue")
	var pages := 0
	while not screen._done and pages < 40:
		screen._cooldown = 0.0
		screen.advance()
		pages += 1
	check(screen._done, "the epilogue finishes")
	if ending_id == "found":
		var written: Array = Narrative.endings["found"]["paragraphs"]
		equal(screen._paragraphs.size(), written.size() + 2,
				"the seven drawings and the fuel log each add a paragraph")


# --- Driving the game ------------------------------------------------------------

func _open_game() -> void:
	var opened: Game = scene_of(SceneRouter.GAME)
	game = opened
	place(game)
	await _settle("the game to start")


func _close_game() -> void:
	if game == null:
		return
	AudioDirector.stop_effects()
	drop(game)
	game = null
	tree.paused = false
	await frames(3)


func _top() -> Screen:
	if game == null or game._stack.is_empty():
		return null
	return game._stack.back()


## Reads whatever is on screen, so that the story can go on.
func _pump() -> void:
	if game == null:
		return
	if game.dialogue.is_open():
		game.dialogue.advance()
	if game.logs.is_playing():
		game.logs.advance()
	var top := _top()
	if top is DocumentViewer:
		top.on_cancel()


func _read_frames(count: int) -> void:
	for i in count:
		_pump()
		await tree.physics_frame


func _until(what: String, ready: Callable, seconds := 30.0) -> bool:
	if _stuck:
		return false
	var deadline := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not ready.call():
		if Time.get_ticks_msec() > deadline:
			_stuck = true
			check(false, "stuck in %s waiting for %s" % [GameState.current_room, what])
			return false
		_pump()
		await tree.process_frame
	return true


func _quiet() -> bool:
	return (not game.director.is_busy() and not game.dialogue.is_open() and not game.logs.is_playing()
			and game._stack.is_empty() and not game.transitioning and not game.dying)


func _settle(what: String) -> bool:
	if _stuck:
		return false
	await _read_frames(4)
	return await _until(what, _quiet)


func _encounter_is(encounter_id: String) -> bool:
	return game.encounters.active == encounter_id


## Stands Elias where the thing is in reach, then presses "use".
func _use(interact_id: String) -> bool:
	if _stuck:
		return false
	var thing := find_interactable(game.room, interact_id)
	if not check(thing != null and thing.is_available(),
			"%s cannot be used in %s" % [interact_id, GameState.current_room]):
		return false
	for offset: float in [0.0, -30.0, 30.0, -60.0, 60.0]:
		game.player.global_position.x = thing.global_position.x + offset
		await _read_frames(3)
		if game.player.target == thing:
			break
	if not check(game.player.target == thing, "cannot reach " + interact_id):
		return false
	game.player._use(thing)
	return true


## Uses something and waits for everything it sets off.
func _do(interact_id: String) -> void:
	if await _use(interact_id):
		await _settle("what follows " + interact_id)


func _go(room_id: String) -> void:
	if not await _use("door_%s_%s" % [GameState.current_room, room_id]):
		return
	var there := func() -> bool: return GameState.current_room == room_id
	if await _until("the way into " + room_id, there):
		await _settle("arriving in " + room_id)
		print("      reached ", room_id)


func _expect_locked(room_id: String) -> void:
	var here: String = GameState.current_room
	await _do("door_%s_%s" % [here, room_id])
	equal(GameState.current_room, here, "the way to %s should still be locked" % room_id)


## Steps into a trigger strip without reading anything yet, so that whatever it
## starts is still waiting.
func _walk_into(x: float) -> void:
	if _stuck:
		return
	game.player.global_position.x = x
	await frames(5)


func _open_puzzle(interact_id: String, kind: Script) -> Screen:
	if not await _use(interact_id):
		return null
	var shown := func() -> bool: return is_instance_of(_top(), kind)
	if not await _until("the screen of " + interact_id, shown):
		return null
	return _top()


func _ending_screen() -> EndingScreen:
	for child in game.get_children():
		for node in child.get_children():
			if node is EndingScreen:
				return node as EndingScreen
	return null
