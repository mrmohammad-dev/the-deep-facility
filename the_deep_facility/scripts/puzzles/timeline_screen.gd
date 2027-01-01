extends "res://scripts/ui/screen.gd"
## Put five events of one night into order.

signal solved
signal failed

const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")

var _order: Array = Logic.TIMELINE_START.duplicate()
var _selected := -1
var _note := ""
var _busy := false


func build() -> void:
	heading("PZ_TIMELINE_TITLE")
	body.add_child(Kit.centred("PZ_TIMELINE_HINT", 18, UiTheme.DIM))
	for index in _order.size():
		var card := Kit.button("TL_" + str(_order[index]).to_upper(), _press.bind(index), 800)
		card.toggle_mode = true
		card.button_pressed = index == _selected
		card.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		body.add_child(card)
	body.add_child(Kit.centred(_note, 20, UiTheme.ACCENT))
	var line := Kit.row(18)
	line.add_child(Kit.button("UI_BACK", on_cancel, 200))
	line.add_child(Kit.button("PZ_SUBMIT", _submit, 320))
	body.add_child(line)


func _press(index: int) -> void:
	if _busy:
		return
	_note = ""
	if _selected == -1:
		_selected = index
	elif _selected == index:
		_selected = -1
	else:
		_order = Logic.swapped(_order, _selected, index)
		_selected = -1
		AudioDirector.ui("paper")
	rebuild()


func _submit() -> void:
	if _busy:
		return
	var right := Logic.timeline_solved(_order)
	AudioDirector.ui("keypad_ok" if right else "keypad_fail")
	_note = "PZ_OK" if right else "PZ_WRONG"
	_selected = -1
	rebuild()
	if right:
		_busy = true
		await get_tree().create_timer(0.9).timeout
		if is_inside_tree() and not _closing:
			solved.emit()
