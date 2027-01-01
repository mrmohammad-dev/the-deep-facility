extends Control
## Title screen.

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")
const Screen := preload("res://scripts/ui/screen.gd")
const SettingsMenu := preload("res://scripts/ui/settings_menu.gd")
const SaveLoadMenu := preload("res://scripts/ui/save_load_menu.gd")
const CreditsScreen := preload("res://scripts/ui/credits_screen.gd")
const ConfirmDialog := preload("res://scripts/ui/confirm_dialog.gd")

var _buttons: VBoxContainer
var _screen: Screen = null


func _ready() -> void:
	theme = UiTheme.get_theme()
	Kit.full_rect(self)
	GameState.started = false
	get_tree().paused = false

	var backdrop := Kit.picture(load("res://assets/ui/title_bg.png"), Vector2.ZERO)
	backdrop.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	add_child(backdrop)
	Kit.full_rect(backdrop)

	var logo := Kit.picture(load("res://assets/ui/logo.png"), Vector2(560, 254))
	add_child(logo)
	Kit.pin(logo, Vector4(0, 0, 0, 0), Vector4(56, 36, 616, 290))

	var tagline := Kit.centred("MENU_TAGLINE", 20, UiTheme.DIM)
	add_child(tagline)
	Kit.pin(tagline, Vector4(0, 0, 0, 0), Vector4(56, 292, 616, 322))

	_buttons = Kit.column(10)
	add_child(_buttons)
	Kit.pin(_buttons, Vector4(0, 0, 0, 0), Vector4(176, 340, 496, 700))

	var note := Kit.label("MENU_HEADPHONES", 17, UiTheme.DIM)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(note)
	Kit.pin(note, Vector4(0, 1, 1, 1), Vector4(24, -46, -28, -16))

	var credit := Kit.label("CREDIT_MADE_BY", 20, UiTheme.ACCENT)
	credit.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(credit)
	Kit.pin(credit, Vector4(0, 1, 1, 1), Vector4(24, -82, -28, -50))

	var version := Kit.label("v" + str(ProjectSettings.get_setting("application/config/version")), 16, UiTheme.DIM)
	version.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	version.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(version)
	Kit.pin(version, Vector4(0, 0, 1, 0), Vector4(24, 16, -28, 40))

	# The picture is composed for a title on the left, so it stays there in Persian.
	for part: Control in [logo, tagline, _buttons, note, credit, version]:
		part.layout_direction = Control.LAYOUT_DIRECTION_LTR

	AudioDirector.play_ambience("")
	AudioDirector.play_music("menu")
	_fill()


func _fill() -> void:
	Kit.clear(_buttons)
	if SaveSystem.latest_slot() != "":
		_buttons.add_child(Kit.button("MENU_CONTINUE", _continue, 320))
	_buttons.add_child(Kit.button("MENU_NEW", _ask_new, 320))
	_buttons.add_child(Kit.button("MENU_LOAD", _open_load, 320))
	_buttons.add_child(Kit.button("MENU_SETTINGS", _open_settings, 320))
	_buttons.add_child(Kit.button("MENU_CREDITS", _open_credits, 320))
	_buttons.add_child(Kit.button("MENU_QUIT", _quit, 320))
	_focus.call_deferred()


func _focus() -> void:
	if _screen == null and is_inside_tree() and _buttons.get_child_count() > 0:
		_buttons.get_child(0).grab_focus()


func _open(screen: Screen) -> void:
	if _screen != null:
		return
	_screen = screen
	screen.closed.connect(_on_closed.bind(screen))
	add_child(screen)


func _on_closed(screen: Screen) -> void:
	screen.visible = false
	screen.queue_free()
	_screen = null
	_focus.call_deferred()


func _continue() -> void:
	if SaveSystem.load_game(SaveSystem.latest_slot()):
		SceneRouter.goto_scene(SceneRouter.GAME)


func _ask_new() -> void:
	if SaveSystem.read_slot("auto").is_empty():
		_start_new()
		return
	var dialog := ConfirmDialog.new()
	dialog.message = "CONFIRM_NEW"
	dialog.answered.connect(_on_new_answer)
	_open(dialog)


func _on_new_answer(yes: bool) -> void:
	if yes:
		_start_new()


func _start_new() -> void:
	GameState.reset()
	SceneRouter.goto_scene(SceneRouter.GAME)


func _open_load() -> void:
	var screen := SaveLoadMenu.new()
	screen.mode = "load"
	screen.chosen.connect(_load_slot.bind(screen))
	_open(screen)


func _load_slot(slot: String, screen: SaveLoadMenu) -> void:
	if SaveSystem.load_game(slot):
		SceneRouter.goto_scene(SceneRouter.GAME)
	else:
		screen.show_message("SL_LOAD_FAILED")


func _open_settings() -> void:
	_open(SettingsMenu.new())


func _open_credits() -> void:
	_open(CreditsScreen.new())


func _quit() -> void:
	get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause") and _screen != null:
		get_viewport().set_input_as_handled()
		_screen.on_cancel()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if _screen != null:
			_screen.on_cancel()
		else:
			get_tree().quit()
