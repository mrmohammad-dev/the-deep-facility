extends "res://scripts/ui/screen.gd"
## The security gate keypad.

signal solved
signal failed

const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")

var _entry := ""
var _busy := false
var _display: Label


func build() -> void:
	heading("PZ_GATE_TITLE")
	body.add_child(Kit.centred("PZ_GATE_HINT", 18, UiTheme.DIM))
	_display = Kit.centred("", 46, UiTheme.ACCENT)
	_display.add_theme_font_override("font", load(UiTheme.MONO))
	_display.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	# The digits fill from the left in every language.
	_display.text_direction = Control.TEXT_DIRECTION_LTR
	body.add_child(_display)
	var grid := GridContainer.new()
	grid.columns = 3
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	grid.layout_direction = Control.LAYOUT_DIRECTION_LTR
	body.add_child(grid)
	for digit in ["1", "2", "3", "4", "5", "6", "7", "8", "9"]:
		grid.add_child(_key(digit))
	grid.add_child(Kit.button("PZ_CLEAR", _clear, 110))
	grid.add_child(_key("0"))
	grid.add_child(Kit.button("PZ_ENTER", _submit, 110))
	body.add_child(Kit.button("UI_BACK", on_cancel, 240))
	_show_entry()


func _key(digit: String) -> Button:
	return Kit.button(digit, func() -> void: press(digit), 110)


func press(digit: String) -> void:
	if _busy or _entry.length() >= Logic.GATE_CODE.length():
		return
	_entry += digit
	AudioDirector.ui("keypad_beep")
	_show_entry()
	if _entry.length() == Logic.GATE_CODE.length():
		_submit()


func _clear() -> void:
	if not _busy:
		_entry = ""
		_show_entry()


func _erase() -> void:
	if not _busy:
		_entry = _entry.left(-1)
		_show_entry()


func _show_entry() -> void:
	_display.text = _entry + "_".repeat(Logic.GATE_CODE.length() - _entry.length())


func _submit() -> void:
	if _busy or _entry == "":
		return
	_busy = true
	var right := Logic.code_correct(_entry)
	AudioDirector.ui("keypad_ok" if right else "keypad_fail")
	_display.text = tr("PZ_OK") if right else tr("PZ_WRONG")
	await get_tree().create_timer(0.9).timeout
	if not is_inside_tree() or _closing:
		return
	if right:
		solved.emit()
		return
	_entry = ""
	_busy = false
	_show_entry()


func _unhandled_key_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	# The physical key, so that a Persian or other layout types digits too.
	var code: int = key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
	if code >= KEY_0 and code <= KEY_9:
		press(str(code - KEY_0))
	elif code >= KEY_KP_0 and code <= KEY_KP_9:
		press(str(code - KEY_KP_0))
	elif code == KEY_BACKSPACE:
		_erase()
