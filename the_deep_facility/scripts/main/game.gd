extends Node2D
## The playing scene. It loads rooms, opens menus over them, and gives the story
## director and the encounters what they need. It keeps running while the tree is
## paused; everything that should freeze is set to PAUSABLE.

const Player := preload("res://scripts/player/player.gd")
const Creature := preload("res://scripts/ai/creature.gd")
const Room := preload("res://scripts/environments/room.gd")
const Director := preload("res://scripts/story/story_director.gd")
const Encounters := preload("res://scripts/ai/encounters.gd")
const Npc := preload("res://scripts/environments/npc.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")
const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Screen := preload("res://scripts/ui/screen.gd")
const Hud := preload("res://scripts/ui/hud.gd")
const DialogueBox := preload("res://scripts/ui/dialogue_box.gd")
const LogPlayer := preload("res://scripts/ui/log_player.gd")
const TouchControls := preload("res://scripts/ui/touch_controls.gd")
const PauseMenu := preload("res://scripts/ui/pause_menu.gd")
const Journal := preload("res://scripts/ui/journal.gd")
const DocumentViewer := preload("res://scripts/ui/document_viewer.gd")
const ConfirmDialog := preload("res://scripts/ui/confirm_dialog.gd")
const SettingsMenu := preload("res://scripts/ui/settings_menu.gd")
const SaveLoadMenu := preload("res://scripts/ui/save_load_menu.gd")
const EndingScreen := preload("res://scripts/ui/ending_screen.gd")
const PUZZLES := {
	"gate": preload("res://scripts/puzzles/keypad_screen.gd"),
	"breaker": preload("res://scripts/puzzles/breaker_screen.gd"),
	"timeline": preload("res://scripts/puzzles/timeline_screen.gd"),
	"voices": preload("res://scripts/puzzles/voices_screen.gd"),
	"alcoves": preload("res://scripts/puzzles/alcoves_screen.gd"),
}
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const CREATURE_SCENE := preload("res://scenes/enemies/creature.tscn")
const POST_SHADER := preload("res://shaders/post.gdshader")
const RIM_SHADER := preload("res://shaders/rim.gdshader")
const ROOM_PATH := "res://scenes/environments/rooms/%s.tscn"
const FLOOR_Y := 648.0

var world: Node2D
var room: Room = null
var player: Player
var creature: Creature
var director: Director
var encounters: Encounters
var hud: Hud
var dialogue: DialogueBox
var logs: LogPlayer
var touch: TouchControls

var transitioning := false
var dying := false
var ending := false

var _menus: CanvasLayer
var _stack: Array = []
var _extras: Array[Node] = []
var _post: CanvasLayer
var _post_material: ShaderMaterial
var _tint: ColorRect
var _tension := 0.0
var _touch_mode := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_touch_mode = Settings.is_mobile or OS.get_cmdline_user_args().has("--touch")
	if not GameState.started:
		GameState.reset()
	_build_world()
	_build_interface()
	_connect_events()
	_enter_room(GameState.current_room, GameState.spawn_id, GameState.spawn_x)
	_autosave()
	Events.room_entered.emit(GameState.current_room)


func _build_world() -> void:
	world = Node2D.new()
	world.name = "World"
	_add_pausable(world)
	player = PLAYER_SCENE.instantiate()
	world.add_child(player)
	creature = CREATURE_SCENE.instantiate()
	world.add_child(creature)
	creature.listener = player


func _build_interface() -> void:
	_post = CanvasLayer.new()
	_post.layer = 5
	add_child(_post)
	var veil := ColorRect.new()
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_post_material = ShaderMaterial.new()
	_post_material.shader = POST_SHADER
	veil.material = _post_material
	_post.add_child(veil)
	Kit.full_rect(veil)

	var memory := CanvasLayer.new()
	memory.layer = 6
	add_child(memory)
	_tint = ColorRect.new()
	_tint.color = Color(0.92, 0.66, 0.34, 0.0)
	_tint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	memory.add_child(_tint)
	Kit.full_rect(_tint)

	hud = Hud.new()
	_add_pausable(hud)
	hud.watch(player)
	hud.set_touch_layout(_touch_mode)
	logs = LogPlayer.new()
	_add_pausable(logs)
	dialogue = DialogueBox.new()
	_add_pausable(dialogue)
	touch = TouchControls.new()
	add_child(touch)
	touch.set_active(false)
	_menus = CanvasLayer.new()
	_menus.layer = 40
	add_child(_menus)

	director = Director.new()
	director.game = self
	_add_pausable(director)
	encounters = Encounters.new()
	encounters.game = self
	_add_pausable(encounters)
	encounters.caught.connect(_on_caught)


func _add_pausable(node: Node) -> void:
	node.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(node)


func _connect_events() -> void:
	Events.request_room.connect(change_room)
	Events.request_document.connect(open_document)
	Events.request_audio_log.connect(logs.play)
	Events.request_puzzle.connect(open_puzzle)
	Events.request_confirm.connect(open_confirm)
	Settings.changed.connect(_on_setting_changed)


func _process(delta: float) -> void:
	var in_menu := not _stack.is_empty()
	var talking := dialogue.is_open()
	if not get_tree().paused:
		GameState.playtime += delta
	var held := in_menu or talking or director.locked or transitioning or dying or ending
	player.input_enabled = not held
	touch.set_active(_touch_mode and not held)
	hud.visible = not (dying or ending)
	logs.hold = talking
	var goal := 0.0
	if not in_menu and not dying and not ending:
		goal = encounters.tension()
	_tension = move_toward(_tension, goal, delta * 1.4)
	_post_material.set_shader_parameter("tension", _tension)
	AudioDirector.heartbeat(_tension)


# --- Rooms -----------------------------------------------------------------

func _enter_room(room_id: String, spawn_id: String, x := -1.0) -> void:
	encounters.cancel()
	touch.stand_up()
	_clear_extras()
	_tint.color.a = 0.0
	if room != null:
		world.remove_child(room)
		room.queue_free()
	var scene: PackedScene = load(ROOM_PATH % room_id)
	room = scene.instantiate()
	var spot: Vector2 = room.spawn_position(spawn_id)
	var facing: float = room.spawn_facing(spawn_id)
	if x >= 0.0:
		spot.x = x
	player.teleport(spot, facing)
	world.add_child(room)
	world.move_child(room, 0)
	player.floor_kind = room.floor_kind
	player.set_bounds(room.width)
	player.camera.reset_smoothing()
	GameState.current_room = room_id
	GameState.spawn_id = spawn_id
	GameState.spawn_x = -1.0
	restore_music()
	AudioDirector.play_ambience(room.ambience)
	_light_figures()
	_dress_room()
	_apply_quality()
	hud.set_location(room_id)


## Everyone in a room catches the colour of its far light on their edges.
func _light_figures() -> void:
	var skin := player.sprite.material as ShaderMaterial
	if skin != null:
		skin.set_shader_parameter("cool", Color(room.rim_color, 0.8))
	creature.sprite.material = _rim_material()


func _rim_material() -> ShaderMaterial:
	var rim := ShaderMaterial.new()
	rim.shader = RIM_SHADER
	rim.set_shader_parameter("cool", Color(room.rim_color, 0.85))
	return rim


func _dress_room() -> void:
	if room.room_id != "containment":
		return
	var rest: Vector2 = room.anchor("creature_still")
	creature.appear(rest.x, -1.0)
	creature.halt("still")
	if GameState.has_flag("victor_arrived"):
		_add_person("victor", room.anchor("victor").x)


func change_room(room_id: String, spawn_id: String) -> void:
	if transitioning or dying or ending:
		return
	if encounters.active != "" and not encounters.winding_down():
		Events.caption.emit(tr("CAP_BLOCKED"), 1.4)
		return
	transitioning = true
	player.velocity = Vector2.ZERO
	await SceneRouter.fade(1.0, 0.3)
	# An encounter the player has already survived still counts as finished.
	var survived := encounters.active
	_enter_room(room_id, spawn_id)
	if survived != "":
		Events.encounter_finished.emit(survived)
	_autosave()
	Events.room_entered.emit(room_id)
	await SceneRouter.fade(0.0, 0.35)
	transitioning = false


func _apply_quality() -> void:
	var quality := int(Settings.get_value("quality"))
	_post.visible = quality > 0
	for node in get_tree().get_nodes_in_group("dust"):
		node.emitting = quality > 0
		node.visible = quality > 0
	# foreground, mist and light shafts: dropped on Low to spare weak phones
	for node in get_tree().get_nodes_in_group("fx"):
		node.visible = quality > 0


func _on_setting_changed(key: String) -> void:
	if key == "quality":
		_apply_quality()


# --- Saving ----------------------------------------------------------------

func _save_to(slot: String) -> bool:
	GameState.spawn_x = player.global_position.x
	var saved: bool = SaveSystem.save_game(slot)
	GameState.spawn_x = -1.0
	return saved


func _autosave() -> void:
	_save_to("auto")


func can_save() -> bool:
	return not (dying or ending or transitioning or encounters.active != "" or director.is_busy())


func checkpoint(announce := false) -> void:
	if dying or ending or encounters.active != "":
		return
	_autosave()
	if announce:
		Events.toast.emit(tr("TOAST_CHECKPOINT"))


# --- Menus and puzzles -----------------------------------------------------

func open_screen(screen: Screen) -> void:
	screen.return_focus = get_viewport().gui_get_focus_owner()
	_stack.append(screen)
	screen.closed.connect(_on_screen_closed.bind(screen))
	_menus.add_child(screen)
	get_tree().paused = true


func _on_screen_closed(screen: Screen) -> void:
	_stack.erase(screen)
	screen.visible = false
	screen.queue_free()
	get_tree().paused = not _stack.is_empty()
	if not _stack.is_empty():
		_stack.back().take_focus_back(screen.return_focus)


func _close_all_screens() -> void:
	for screen in _stack:
		screen.visible = false
		screen.queue_free()
	_stack.clear()
	get_tree().paused = false


func open_pause() -> void:
	if not _stack.is_empty() or dying or ending or transitioning:
		return
	var menu := PauseMenu.new()
	menu.chosen.connect(_on_pause_choice.bind(menu))
	open_screen(menu)


func _on_pause_choice(action: String, menu: Screen) -> void:
	match action:
		"resume":
			menu.close()
		"journal":
			menu.close()
			open_journal()
		"save":
			_open_slots("save")
		"load":
			_open_slots("load")
		"settings":
			open_screen(SettingsMenu.new())
		"menu":
			if can_save():
				_autosave()
			SceneRouter.goto_scene(SceneRouter.MENU)


func _open_slots(mode: String) -> void:
	var screen := SaveLoadMenu.new()
	screen.mode = mode
	screen.chosen.connect(_on_slot.bind(screen))
	open_screen(screen)


func _on_slot(slot: String, screen: SaveLoadMenu) -> void:
	if screen.mode == "save":
		var saved := can_save() and _save_to(slot)
		screen.show_message("SL_SAVED" if saved else "SL_CANNOT_SAVE")
	elif SaveSystem.load_game(slot):
		SceneRouter.goto_scene(SceneRouter.GAME)
	else:
		screen.show_message("SL_LOAD_FAILED")


func open_journal() -> void:
	if dying or ending or transitioning:
		return
	var journal := Journal.new()
	journal.read_document.connect(open_document)
	journal.play_log.connect(_on_journal_log.bind(journal))
	open_screen(journal)


func _on_journal_log(log_id: String, journal: Screen) -> void:
	journal.close()
	logs.play(log_id)


func open_document(doc_id: String) -> void:
	var viewer := DocumentViewer.new()
	viewer.doc_id = doc_id
	viewer.closed.connect(func() -> void: Events.document_closed.emit(doc_id))
	open_screen(viewer)


func open_puzzle(puzzle_id: String) -> void:
	if not PUZZLES.has(puzzle_id):
		push_warning("Unknown puzzle: " + puzzle_id)
		return
	var screen = PUZZLES[puzzle_id].new()
	screen.solved.connect(_on_puzzle_solved.bind(puzzle_id, screen))
	screen.failed.connect(_on_puzzle_failed.bind(puzzle_id, screen))
	open_screen(screen)


func _on_puzzle_solved(puzzle_id: String, screen: Screen) -> void:
	screen.close()
	GameState.solve_puzzle(puzzle_id)


func _on_puzzle_failed(puzzle_id: String, screen: Screen) -> void:
	screen.close()
	match puzzle_id:
		"voices":
			director.run([{"say": "voices_wrong"}, {"ambush": true}])
		"alcoves":
			creature.halt("reach")
			AudioDirector.sfx("stinger_soft")
			director.run([{"say": "alcove_wrong"}, {"creature": "still"}])


func open_confirm(message_key: String, action_id: String) -> void:
	var dialog := ConfirmDialog.new()
	dialog.message = message_key
	dialog.answered.connect(_on_confirm.bind(action_id))
	open_screen(dialog)


func _on_confirm(yes: bool, action_id: String) -> void:
	if yes:
		Events.interacted.emit(action_id)


## Escape, the pause button and the Android back button.
func cancel() -> void:
	if dying or ending:
		return
	if not _stack.is_empty():
		_stack.back().on_cancel()
	elif not transitioning:
		open_pause()


func _input(event: InputEvent) -> void:
	# Tab also moves the focus between buttons, so the journal has to take it first.
	if event.is_action_pressed("inventory") and not _stack.is_empty() and _stack.back() is Journal:
		get_viewport().set_input_as_handled()
		_stack.back().close()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		cancel()
	elif event.is_action_pressed("inventory"):
		get_viewport().set_input_as_handled()
		if _stack.is_empty() and player.input_enabled:
			open_journal()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		cancel()
	elif what == NOTIFICATION_WM_CLOSE_REQUEST:
		# The window's close button or Alt+F4.
		if is_node_ready() and can_save():
			_autosave()
	elif what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if is_node_ready() and _stack.is_empty():
			if can_save():
				_autosave()
			open_pause()


# --- Story director actions ------------------------------------------------

func say(key: String) -> void:
	var lines: Array = Narrative.dialogue.get(key, [])
	if lines.is_empty():
		push_warning("Missing dialogue: " + key)
		return
	await dialogue.play(lines)


func is_narrating() -> bool:
	return dialogue.is_open()


func set_chapter(number: int) -> void:
	GameState.chapter = number
	Events.chapter_started.emit(number)


func set_lights(mode: String) -> void:
	room.set_lights(mode)


func play_log_and_wait(log_id: String) -> void:
	GameState.add_audio_log(log_id)
	logs.play(log_id)
	await logs.done


func show_document_and_wait(doc_id: String) -> void:
	GameState.add_document(doc_id)
	open_document(doc_id)
	await Events.document_closed


func toast_key(key: String) -> void:
	if key == "TUT_MOVE" and _touch_mode:
		key = "TUT_MOVE_TOUCH"
	Events.toast.emit(tr(key))


func set_music(track: String) -> void:
	if track == "":
		restore_music()
	else:
		AudioDirector.play_music(track, 0.8)


func restore_music() -> void:
	AudioDirector.play_music(room.music if room != null else "")


func set_flashback(mode: String) -> void:
	var fade := create_tween()
	if mode == "end":
		fade.tween_property(_tint, "color:a", 0.0, 1.0)
		fade.tween_callback(_clear_extras)
		return
	fade.tween_property(_tint, "color:a", 0.2, 1.0)
	var at: float = room.anchor("memory").x
	var child := _add_person("child", at - 40.0)
	var father := _add_person("jonah", at + 130.0)
	father.flip_h = true
	for figure in [child, father]:
		figure.modulate = Color(1.0, 0.86, 0.62, 0.0)
		figure.create_tween().tween_property(figure, "modulate:a", 0.75, 1.2)


func show_npc(who: String) -> void:
	var person := _add_person(who, room.anchor("victor_entry").x)
	person.walk_to(room.anchor(who).x, 95.0)


func shake(amount: float) -> void:
	player.shake(amount, 0.9)
	AudioDirector.sfx("rumble", -6.0)


func _add_person(who: String, x: float) -> Npc:
	var person := Npc.new()
	person.setup(who)
	person.position = Vector2(x, FLOOR_Y)
	person.material = _rim_material()
	world.add_child(person)
	_extras.append(person)
	return person


func _clear_extras() -> void:
	for node in _extras:
		if is_instance_valid(node):
			node.queue_free()
	_extras.clear()


# --- Death and endings -----------------------------------------------------

func _on_caught() -> void:
	if dying:
		return
	dying = true
	director.reset()
	dialogue.cancel()
	logs.stop()
	_close_all_screens()
	await SceneRouter.fade(1.0, 0.7)
	AudioDirector.play_music("")
	var card := _title_card("TAKEN_TITLE", "TAKEN_SUB")
	await get_tree().create_timer(2.8).timeout
	card.queue_free()
	_reload_checkpoint()
	await SceneRouter.fade(0.0, 0.8)
	dying = false


func _reload_checkpoint() -> void:
	if not SaveSystem.load_game("auto"):
		GameState.reset()
	AudioDirector.stop_effects()
	_enter_room(GameState.current_room, GameState.spawn_id, GameState.spawn_x)
	hud.refresh()
	Events.room_entered.emit(GameState.current_room)


func _title_card(title_key: String, sub_key: String) -> CanvasLayer:
	var card := CanvasLayer.new()
	card.layer = 110
	add_child(card)
	var centre := CenterContainer.new()
	centre.theme = UiTheme.get_theme()
	card.add_child(centre)
	Kit.full_rect(centre)
	var column := Kit.column(16)
	column.add_child(Kit.centred(title_key, 52, Color(0.85, 0.26, 0.26)))
	column.add_child(Kit.centred(sub_key, 22, UiTheme.DIM))
	centre.add_child(column)
	return card


func play_ending(ending_id: String) -> void:
	ending = true
	var data: Dictionary = Narrative.endings.get(ending_id, {})
	logs.stop()
	AudioDirector.play_music(str(data.get("music", "")), 2.5)
	if ending_id == "sealed":
		AudioDirector.sfx("furnace")
		shake(7.0)
	await say(str(data.get("scene", "")))
	await SceneRouter.fade(1.0, 2.2)
	Settings.record_ending(ending_id)
	var screen := EndingScreen.new()
	screen.ending_id = ending_id
	screen.finished.connect(func() -> void: SceneRouter.goto_scene(SceneRouter.MENU))
	var stage := CanvasLayer.new()
	stage.layer = 60
	add_child(stage)
	stage.add_child(screen)
	AudioDirector.play_ambience("")
	await SceneRouter.fade(0.0, 1.6)
