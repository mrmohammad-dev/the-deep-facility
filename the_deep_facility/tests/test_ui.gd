extends "res://tests/test_case.gd"
## Menus, the journal, dialogue, recordings and the epilogues.

const MainMenu := preload("res://scripts/ui/main_menu.gd")
const SettingsMenu := preload("res://scripts/ui/settings_menu.gd")
const CreditsScreen := preload("res://scripts/ui/credits_screen.gd")
const SaveLoadMenu := preload("res://scripts/ui/save_load_menu.gd")
const Journal := preload("res://scripts/ui/journal.gd")
const DocumentViewer := preload("res://scripts/ui/document_viewer.gd")
const DialogueBox := preload("res://scripts/ui/dialogue_box.gd")
const LogPlayer := preload("res://scripts/ui/log_player.gd")
const EndingScreen := preload("res://scripts/ui/ending_screen.gd")
const Keypad := preload("res://scripts/puzzles/keypad_screen.gd")
const Timeline := preload("res://scripts/puzzles/timeline_screen.gd")


func test_the_title_screen_and_its_menus() -> void:
	reset_state()
	var menu: MainMenu = scene_of(SceneRouter.MENU)
	place(menu)
	await frames(3)
	equal(menu._buttons.get_child_count(), 5, "no Continue without a save")
	menu._open_settings()
	await frames(2)
	check(menu._screen is SettingsMenu, "settings open")
	Settings.set_value("language", "fa")
	await frames(3)
	var persian: Dictionary = Loc.read_table("fa")
	equal(menu.tr("MENU_NEW"), persian["MENU_NEW"], "the interface changes language")
	menu._screen.on_cancel()
	await frames(2)
	check(menu._screen == null, "settings close")
	menu._open_credits()
	await frames(2)
	check(menu._screen is CreditsScreen, "credits open")
	menu._screen.on_cancel()
	await frames(2)
	menu._open_load()
	await frames(2)
	check(menu._screen is SaveLoadMenu, "the load screen opens")
	menu._screen.on_cancel()
	done()


func test_continue_appears_once_there_is_a_save() -> void:
	reset_state()
	SaveSystem.save_game("2")
	var menu: MainMenu = scene_of(SceneRouter.MENU)
	place(menu)
	await frames(2)
	equal(menu._buttons.get_child_count(), 6, "Continue is offered")
	done()


func test_sliders_change_settings() -> void:
	reset_state()
	var screen := SettingsMenu.new()
	place(screen)
	await frames(2)
	var sliders: Array = screen.find_children("*", "HSlider", true, false)
	if check(not sliders.is_empty(), "there are volume sliders"):
		var first: HSlider = sliders[0]
		first.value = 0.3
		near(float(Settings.get_value("master")), 0.3, 0.001, "moving a slider changes the setting")
	done()


func test_the_window_always_fits_the_screen() -> void:
	reset_state()
	var wanted := Vector2i(1280, 720)
	var roomy: Vector2i = Settings.fitted_size(wanted, Vector2i(1920, 1040))
	equal(roomy, wanted, "a window that fits is left alone")
	var tight: Vector2i = Settings.fitted_size(wanted, Vector2i(1366, 728))
	check(tight.x <= 1366 and tight.y <= 728 - Settings.TITLE_BAR, "it shrinks to fit a small screen")
	done()


func test_the_keypad_takes_typing_and_backspace() -> void:
	reset_state()
	var pad := Keypad.new()
	place(pad)
	await frames(1)
	_type(pad, KEY_2)
	_type(pad, KEY_KP_1)
	equal(pad._entry, "21", "digits can be typed")
	_type(pad, KEY_BACKSPACE)
	equal(pad._entry, "2", "Backspace takes one back")
	done()


func test_the_keyboard_stays_put_when_a_screen_redraws() -> void:
	reset_state()
	var puzzle := Timeline.new()
	place(puzzle)
	await frames(2)
	var cards: Array = puzzle.body.find_children("*", "Button", true, false)
	(cards[2] as Button).grab_focus()
	puzzle._press(2)
	await frames(2)
	var redrawn: Array = puzzle.body.find_children("*", "Button", true, false)
	check(puzzle.get_viewport().gui_get_focus_owner() == redrawn[2], "the picked card keeps the keyboard")
	done()


func test_the_journal_shows_everything_found() -> void:
	reset_state()
	for item_id: String in Narrative.items:
		GameState.add_item(item_id)
	for doc_id: String in Narrative.documents:
		GameState.add_document(doc_id)
	for log_id: String in Narrative.audio_logs:
		GameState.add_audio_log(log_id)
	GameState.set_objective("OBJ_ENTER")
	var journal := Journal.new()
	place(journal)
	await frames(1)
	for tab: String in ["documents", "recordings", "items"]:
		journal._switch(tab)
		await frames(1)
	for item_id: String in GameState.inventory.items.duplicate():
		journal._pick(item_id)
	var read: Array = []
	journal.read_document.connect(func(doc_id: String) -> void: read.append(doc_id))
	journal._switch("documents")
	await frames(1)
	var title := str(Narrative.documents["doc_receipt"]["title"])
	for button: Button in journal.find_children("*", "Button", true, false):
		if button.text == title:
			button.pressed.emit()
	equal(read, ["doc_receipt"], "a paper can be opened again")
	done()


func test_every_document_can_be_read() -> void:
	reset_state()
	for doc_id: String in Narrative.documents:
		var viewer := DocumentViewer.new()
		viewer.doc_id = doc_id
		place(viewer)
		check(viewer.body.get_child_count() >= 2, "no page for " + doc_id)
		drop(viewer)
	done()


func test_every_line_of_dialogue_can_be_shown() -> void:
	reset_state()
	var box := DialogueBox.new()
	place(box)
	await frames(1)
	for key: String in Narrative.dialogue:
		box.play(Narrative.dialogue[key])
		var steps := 0
		while box.is_open() and steps < 200:
			box._cooldown = 0.0
			box.advance()
			steps += 1
		check(not box.is_open(), key + " never ends")
	done()


func test_persian_story_text_reads_right_to_left() -> void:
	reset_state()
	Settings.set_value("language", "fa")
	var box := DialogueBox.new()
	place(box)
	await frames(1)
	box.play(Narrative.dialogue["intro_arrive"])
	equal(box._text.text_direction, Control.TEXT_DIRECTION_RTL, "speech is right to left")
	equal(box._text.horizontal_alignment, HORIZONTAL_ALIGNMENT_RIGHT, "speech is right aligned")
	box.cancel()
	var viewer := DocumentViewer.new()
	viewer.doc_id = "doc_receipt"
	place(viewer)
	check(viewer.body.get_child_count() >= 2, "a Persian page opens")
	drop(viewer)
	Settings.set_value("language", "en")
	done()


func test_every_recording_plays_to_the_end() -> void:
	reset_state()
	var deck := LogPlayer.new()
	place(deck)
	await frames(1)
	var heard: Array = []
	deck.done.connect(func(log_id: String) -> void: heard.append(log_id))
	for log_id: String in Narrative.audio_logs:
		deck.play(log_id)
		var steps := 0
		while deck.is_playing() and steps < 100:
			deck.advance()
			steps += 1
	equal(heard.size(), Narrative.audio_logs.size(), "every recording reports its end")
	done()


func test_every_epilogue_reaches_the_end() -> void:
	reset_state()
	for ending_id: String in Narrative.endings:
		var screen := EndingScreen.new()
		screen.ending_id = ending_id
		place(screen)
		var pages := 0
		while not screen._done and pages < 20:
			screen._cooldown = 0.0
			screen.advance()
			pages += 1
		check(screen._done, ending_id + " reaches The End")
		drop(screen)
	done()


func _type(pad: Keypad, code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	pad._unhandled_key_input(event)
