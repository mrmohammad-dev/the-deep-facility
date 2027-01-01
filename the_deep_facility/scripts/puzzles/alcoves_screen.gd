extends "res://scripts/ui/screen.gd"
## Three hollows in the crystal. He always hid in the same one.

signal solved
signal failed

const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")

var _busy := false


func build() -> void:
	heading("PZ_ALCOVE_TITLE")
	body.add_child(Kit.centred("PZ_ALCOVE_HINT", 20, UiTheme.DIM))
	var line := Kit.row(24)
	body.add_child(line)
	for choice in ["window", "door", "sun"]:
		var id: String = choice
		var button := Kit.button("ALC_" + id.to_upper(), func() -> void: _choose(id), 220)
		button.custom_minimum_size = Vector2(220, 240)
		button.icon = load("res://assets/props/alcove_%s.png" % id)
		button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		button.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		button.expand_icon = true
		line.add_child(button)
	body.add_child(Kit.button("UI_BACK", on_cancel, 240))


func _choose(choice: String) -> void:
	if _busy or _closing:
		return
	_busy = true
	if Logic.alcove_correct(choice):
		solved.emit()
	else:
		failed.emit()
