extends "res://scripts/ui/screen.gd"
## Five switches, one right order. A wrong one trips the board.

signal solved
signal failed

const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")
const SHOWN := ["lights", "pumps", "lift", "vent", "containment"]

var _progress: Array = []
var _busy := false
var _switches: Dictionary = {}


func build() -> void:
	heading("PZ_BREAKER_TITLE")
	body.add_child(Kit.centred("PZ_BREAKER_HINT", 18, UiTheme.DIM))
	var line := Kit.row(12)
	body.add_child(line)
	_switches = {}
	for switch_id in SHOWN:
		var stack := Kit.column(8)
		var lamp := Kit.centred("○", 34, UiTheme.DIM)
		stack.add_child(lamp)
		var id: String = switch_id
		var button := Kit.button("SW_" + id.to_upper(), func() -> void: press(id), 170)
		button.custom_minimum_size = Vector2(170, 110)
		button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		stack.add_child(button)
		line.add_child(stack)
		_switches[id] = lamp
	body.add_child(Kit.button("UI_BACK", on_cancel, 240))
	_refresh()


func press(switch_id: String) -> void:
	if _busy or _progress.has(switch_id):
		return
	var after := Logic.breaker_press(_progress, switch_id)
	if after.is_empty():
		AudioDirector.ui("breaker_trip")
		_progress = []
		_refresh()
		return
	_progress = after
	AudioDirector.ui("breaker")
	_refresh()
	if Logic.breaker_solved(_progress):
		_busy = true
		await get_tree().create_timer(0.9).timeout
		if is_inside_tree() and not _closing:
			solved.emit()


func _refresh() -> void:
	for switch_id in _switches:
		var on := _progress.has(switch_id)
		var lamp: Label = _switches[switch_id]
		lamp.text = "●" if on else "○"
		lamp.add_theme_color_override("font_color", UiTheme.ACCENT if on else UiTheme.DIM)
