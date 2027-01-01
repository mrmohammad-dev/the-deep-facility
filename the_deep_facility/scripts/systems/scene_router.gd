extends CanvasLayer
## Fades to black between scenes and rooms.

const MENU := "res://scenes/main/main_menu.tscn"
const GAME := "res://scenes/main/game.tscn"

var busy := false
var _shade: ColorRect


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_shade = ColorRect.new()
	_shade.color = Color(0, 0, 0, 0)
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_shade)
	_shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func goto_scene(scene_path: String) -> void:
	if busy:
		return
	busy = true
	await fade(1.0, 0.45)
	get_tree().paused = false
	AudioDirector.stop_effects()
	get_tree().change_scene_to_file(scene_path)
	await get_tree().process_frame
	await get_tree().process_frame
	await fade(0.0, 0.6)
	busy = false


func fade(alpha: float, time: float) -> void:
	_shade.mouse_filter = Control.MOUSE_FILTER_STOP if alpha > 0.5 else Control.MOUSE_FILTER_IGNORE
	var tween := create_tween()
	tween.tween_property(_shade, "color:a", alpha, time)
	await tween.finished


func is_dark() -> bool:
	return _shade.color.a > 0.99
