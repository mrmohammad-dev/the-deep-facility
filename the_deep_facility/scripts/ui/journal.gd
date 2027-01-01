extends "res://scripts/ui/screen.gd"
## Items (with combining), documents, recordings and the current objective.

const Inventory := preload("res://scripts/inventory/inventory.gd")
## How far a finger travels before a touch counts as a swipe and not a tap.
const SWIPE_DEADZONE := 14

signal read_document(doc_id: String)
signal play_log(log_id: String)

const TABS := [["JOURNAL_ITEMS", "items"], ["JOURNAL_DOCS", "documents"], ["JOURNAL_RECORDINGS", "recordings"]]

var _tab := "items"
var _selected := ""
var _combining := ""
var _note := ""


func is_journal() -> bool:
	return true


func build() -> void:
	heading("JOURNAL_TITLE")
	if GameState.objective != "":
		var goal := Kit.centred("%s:  %s" % [tr("JOURNAL_OBJECTIVE"), tr(GameState.objective)], 20, UiTheme.DIM)
		goal.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		body.add_child(goal)
	var tabs := Kit.row(8)
	for entry in TABS:
		var tab_id: String = entry[1]
		var button := Kit.button(entry[0], func() -> void: _switch(tab_id), 220)
		button.toggle_mode = true
		button.button_pressed = tab_id == _tab
		tabs.add_child(button)
	body.add_child(tabs)
	var page := Control.new()
	page.custom_minimum_size = Vector2(880, 360)
	body.add_child(page)
	match _tab:
		"items":
			_build_items(page)
		"documents":
			_build_documents(page)
		"recordings":
			_build_recordings(page)
	body.add_child(Kit.button("UI_CLOSE", on_cancel, 240))


func _switch(tab_id: String) -> void:
	_tab = tab_id
	_combining = ""
	_note = ""
	rebuild()


func _build_items(page: Control) -> void:
	var layout := Kit.row(28)
	layout.alignment = BoxContainer.ALIGNMENT_BEGIN
	page.add_child(layout)
	Kit.full_rect(layout)
	var left := Kit.column(10)
	layout.add_child(left)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(440, 320)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.scroll_deadzone = SWIPE_DEADZONE
	left.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	scroll.add_child(grid)
	for item in GameState.inventory.items:
		var item_id: String = item
		var button := Button.new()
		button.custom_minimum_size = Vector2(96, 96)
		button.icon = Narrative.item_icon(item_id)
		button.expand_icon = true
		button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		button.toggle_mode = true
		button.button_pressed = item_id == _selected
		button.pressed.connect(func() -> void: _pick(item_id))
		# Lets a swipe that starts on the button scroll the list.
		button.mouse_filter = Control.MOUSE_FILTER_PASS
		grid.add_child(button)
	left.add_child(Kit.label(tr("JOURNAL_DRAWINGS") % GameState.drawings_found(), 18, UiTheme.DIM))

	var detail := Kit.column(10)
	detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	layout.add_child(detail)
	if _selected == "" or not GameState.has_item(_selected):
		return
	var number: int = Narrative.drawing_number(_selected)
	if number > 0:
		var art: Texture2D = load("res://assets/ui/drawings/drawing_%d.png" % number)
		detail.add_child(Kit.picture(art, Vector2(380, 200)))
	var title := Kit.label(Narrative.item_name(_selected), 26, UiTheme.ACCENT)
	title.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	detail.add_child(title)
	var about := Kit.paragraph(Narrative.item_description(_selected), 390, 19)
	about.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	detail.add_child(about)
	if _combining != "":
		detail.add_child(Kit.button("JOURNAL_COMBINE_CANCEL", _cancel_combine, 200))
	elif Inventory.is_ingredient(Narrative.recipes, _selected):
		detail.add_child(Kit.button("JOURNAL_COMBINE", _start_combine, 200))
	if _note != "":
		detail.add_child(Kit.paragraph(_note, 390, 19, UiTheme.ACCENT))


func _start_combine() -> void:
	_combining = _selected
	_note = "JOURNAL_COMBINE_HINT"
	rebuild()


func _cancel_combine() -> void:
	_combining = ""
	_note = ""
	rebuild()


func _pick(item_id: String) -> void:
	if _combining != "" and _combining == item_id:
		_cancel_combine()
		return
	if _combining != "":
		var made: String = GameState.combine_items(_combining, item_id)
		_combining = ""
		if made != "":
			_selected = made
			_note = ""
			AudioDirector.ui("tape_click")
		else:
			_note = "JOURNAL_COMBINE_FAIL"
	else:
		_selected = item_id
		_note = ""
	rebuild()


func _list(page: Control) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	scroll.scroll_deadzone = SWIPE_DEADZONE
	page.add_child(scroll)
	Kit.full_rect(scroll)
	var list := Kit.column(8)
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list)
	return list


func _build_documents(page: Control) -> void:
	var list := _list(page)
	if GameState.documents.is_empty():
		list.add_child(Kit.centred("JOURNAL_EMPTY", 20, UiTheme.DIM))
	for entry in GameState.documents:
		var doc_id: String = entry
		var data: Dictionary = Narrative.documents.get(doc_id, {})
		var button := Kit.button(str(data.get("title", doc_id)), func() -> void: read_document.emit(doc_id), 860)
		button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		button.mouse_filter = Control.MOUSE_FILTER_PASS
		list.add_child(button)


func _build_recordings(page: Control) -> void:
	var list := _list(page)
	if GameState.audio_logs.is_empty():
		list.add_child(Kit.centred("JOURNAL_EMPTY", 20, UiTheme.DIM))
	for entry in GameState.audio_logs:
		var log_id: String = entry
		var data: Dictionary = Narrative.audio_logs.get(log_id, {})
		var text := "♪  %s" % str(data.get("title", log_id))
		var button := Kit.button(text, func() -> void: play_log.emit(log_id), 860)
		button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		button.mouse_filter = Control.MOUSE_FILTER_PASS
		list.add_child(button)
