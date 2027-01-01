extends CanvasLayer
## Spoken lines with a portrait. Voices are wordless, so the text always shows.

signal finished

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")
const SIZES := [20, 24, 30]
const CHARS_PER_SECOND := 60.0

var _lines: Array = []
var _index := 0
var _shown := 0.0
var _length := 0
var _cooldown := 0.0
var _open := false

var _root: Control
var _frame: PanelContainer
var _portrait: TextureRect
var _speaker: Label
var _text: Label
var _more: Label
var _line: HBoxContainer


func _ready() -> void:
	layer = 30
	_root = Control.new()
	_root.theme = UiTheme.get_theme()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.layout_direction = Control.LAYOUT_DIRECTION_LTR
	_root.visible = false
	add_child(_root)
	Kit.full_rect(_root)

	_frame = PanelContainer.new()
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_frame)
	Kit.pin(_frame, Vector4(0.5, 1, 0.5, 1), Vector4(-520, -236, 520, -22))
	_frame.grow_vertical = Control.GROW_DIRECTION_BEGIN

	_line = Kit.row(20)
	_line.alignment = BoxContainer.ALIGNMENT_BEGIN
	_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.add_child(_line)
	_portrait = Kit.picture(null, Vector2(156, 156))
	_portrait.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_line.add_child(_portrait)

	var words := Kit.column(6)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_line.add_child(words)
	_speaker = Kit.label("", 20, UiTheme.ACCENT)
	words.add_child(_speaker)
	_text = Kit.paragraph("", 780, 24)
	# Shape whole words first, so Persian letters do not change form as they type out.
	_text.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	_text.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	words.add_child(_text)
	_more = Kit.label("▼", 18, UiTheme.DIM)
	_more.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	words.add_child(_more)


func is_open() -> bool:
	return _open


## Shows the lines and returns once the player has read the last one.
func play(lines: Array) -> void:
	if lines.is_empty():
		return
	_lines = lines
	_index = 0
	_open = true
	_root.visible = true
	_show_line()
	await finished


func cancel() -> void:
	if _open:
		_close()


func _close() -> void:
	_open = false
	_root.visible = false
	AudioDirector.stop_voice()
	finished.emit()


func _portrait_for(who: String, expression: String) -> Texture2D:
	for candidate in [expression, "neutral", "still", "warm"]:
		var path := "res://assets/characters/portraits/%s_%s.png" % [who, candidate]
		if ResourceLoader.exists(path):
			return load(path)
	return null


func _show_line() -> void:
	var line: Dictionary = _lines[_index]
	var who := str(line.get("s", "elias"))
	_portrait.texture = _portrait_for(who, str(line.get("e", "neutral")))
	_portrait.visible = _portrait.texture != null
	_speaker.text = "SPK_" + who.to_upper()
	# In Persian the portrait moves to the right and the words read from there.
	var rtl := Loc.is_rtl()
	_line.move_child(_portrait, 1 if rtl else 0)
	Kit.story_text(_speaker, rtl)
	Kit.story_text(_text, rtl)
	_more.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if rtl else HORIZONTAL_ALIGNMENT_RIGHT
	var content := str(line.get("t", ""))
	_text.text = content
	_length = content.length()
	_shown = 0.0
	_text.visible_characters = 0
	_cooldown = 0.2
	var size: int = SIZES[clampi(int(Settings.get_value("subtitle_size")), 0, 2)]
	_text.add_theme_font_size_override("font_size", size)
	var background: float = Settings.get_value("subtitle_bg")
	_frame.add_theme_stylebox_override("panel",
			UiTheme.box(Color(0.03, 0.035, 0.055, clampf(background + 0.25, 0.25, 0.98)), UiTheme.EDGE, 1, 10, 18.0))
	AudioDirector.voice(who)


func advance() -> void:
	if not _open or _cooldown > 0.0:
		return
	if _text.visible_characters >= 0:
		_text.visible_characters = -1
		_cooldown = 0.12
		return
	_index += 1
	if _index >= _lines.size():
		_close()
	else:
		_show_line()


func _process(delta: float) -> void:
	if not _open:
		return
	_cooldown = maxf(0.0, _cooldown - delta)
	if _text.visible_characters >= 0:
		_shown += delta * CHARS_PER_SECOND
		_text.visible_characters = -1 if _shown >= _length else int(_shown)
	_more.modulate.a = 1.0 if _text.visible_characters < 0 else 0.0


func _unhandled_input(event: InputEvent) -> void:
	if not _open:
		return
	var pressed := event.is_action_pressed("interact") or event.is_action_pressed("ui_accept")
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		pressed = true
	# Only the first finger on screen acts as a mouse, so tapping with the other
	# thumb while one rests on the stick arrives as a touch alone. The short
	# cooldown in advance() stops one tap from counting twice.
	if event is InputEventScreenTouch and event.pressed:
		pressed = true
	if pressed:
		get_viewport().set_input_as_handled()
		advance()
