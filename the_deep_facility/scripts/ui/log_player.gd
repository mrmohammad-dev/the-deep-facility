extends CanvasLayer
## Plays a recording line by line while the player is free to move.

signal done(log_id: String)

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")

## Set while dialogue is on screen so that the two never talk over each other.
var hold := false

var _id := ""
var _lines: Array = []
var _index := 0
var _time := 0.0

var _root: Control
var _title: Label
var _text: Label


func _ready() -> void:
	layer = 25
	_root = Control.new()
	_root.theme = UiTheme.get_theme()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.visible = false
	add_child(_root)
	Kit.full_rect(_root)
	var frame := PanelContainer.new()
	_root.add_child(frame)
	Kit.pin(frame, Vector4(0.5, 0, 0.5, 0), Vector4(-330, 170, 330, 170))
	var words := Kit.column(8)
	frame.add_child(words)
	var header := Kit.row(12)
	header.alignment = BoxContainer.ALIGNMENT_BEGIN
	words.add_child(header)
	_title = Kit.label("", 18, UiTheme.ACCENT)
	_title.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(_title)
	var skip := Kit.button("UI_SKIP", advance, 110)
	skip.focus_mode = Control.FOCUS_NONE
	header.add_child(skip)
	_text = Kit.paragraph("", 610, 22)
	_text.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	words.add_child(_text)


func is_playing() -> bool:
	return _id != ""


func play(log_id: String) -> void:
	var data: Dictionary = Narrative.audio_logs.get(log_id, {})
	_id = log_id
	_lines = data.get("lines", [])
	_index = 0
	_title.text = "♪  %s  ·  %s" % [data.get("title", log_id), data.get("date", "")]
	Kit.story_text(_title, Loc.is_rtl())
	Kit.story_text(_text, Loc.is_rtl())
	_root.visible = true
	_show_line()


func _show_line() -> void:
	if _index >= _lines.size():
		_time = 0.0
		return
	var line: Dictionary = _lines[_index]
	var who := str(line.get("s", ""))
	var content := str(line.get("t", ""))
	_text.text = "%s:  %s" % [tr("SPK_" + who.to_upper()), content]
	_time = 1.8 + content.length() / 17.0
	AudioDirector.voice(who)


func advance() -> void:
	if _id == "":
		return
	_index += 1
	if _index >= _lines.size():
		_finish()
	else:
		_show_line()


func _finish() -> void:
	var finished_id := _id
	stop()
	done.emit(finished_id)
	Events.audio_finished.emit(finished_id)


## Ends playback without reporting it as heard.
func stop() -> void:
	_id = ""
	_root.visible = false
	AudioDirector.stop_voice()


func _process(delta: float) -> void:
	if _id == "" or hold:
		return
	_time -= delta
	if _time <= 0.0:
		advance()
