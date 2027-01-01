extends Control
## The closing picture and epilogue.

signal finished

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")

var ending_id := ""

var _paragraphs: Array = []
var _index := -1
var _text: Label
var _hint: Label
var _column: VBoxContainer
var _cooldown := 0.0
var _done := false


func _ready() -> void:
	theme = UiTheme.get_theme()
	Kit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var data: Dictionary = Narrative.endings.get(ending_id, {})
	_paragraphs = data.get("paragraphs", []).duplicate()
	if data.has("extra_drawings") and GameState.drawings_found() >= 7:
		_paragraphs.append(data["extra_drawings"])
	if data.has("extra_fuel") and GameState.documents.has("doc_fuel_log"):
		_paragraphs.append(data["extra_fuel"])

	var picture := Kit.picture(load("res://assets/ui/%s.png" % data.get("art", "ending_found")), Vector2.ZERO)
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	add_child(picture)
	Kit.full_rect(picture)
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.62)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	Kit.pin(shade, Vector4(0, 0.54, 1, 1), Vector4.ZERO)

	var title := Kit.centred(str(data.get("title_key", "")), 48, UiTheme.ACCENT)
	title.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	title.add_theme_constant_override("outline_size", 8)
	add_child(title)
	Kit.pin(title, Vector4(0, 0, 1, 0), Vector4(0, 46, 0, 120))

	_column = Kit.column(14)
	_column.alignment = BoxContainer.ALIGNMENT_CENTER
	add_child(_column)
	Kit.pin(_column, Vector4(0.5, 0.56, 0.5, 0.96), Vector4(-440, 0, 440, 0))
	_text = Kit.paragraph("", 880, 26)
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_text.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	Kit.story_text(_text, Loc.is_rtl(), false)
	_column.add_child(_text)
	_hint = Kit.centred("▼", 18, UiTheme.DIM)
	_column.add_child(_hint)
	advance()


func advance() -> void:
	if _done or _cooldown > 0.0:
		return
	_index += 1
	_cooldown = 0.7
	if _index >= _paragraphs.size():
		_show_end()
		return
	_text.text = str(_paragraphs[_index])
	_text.modulate.a = 0.0
	_text.create_tween().tween_property(_text, "modulate:a", 1.0, 0.8)


func _show_end() -> void:
	_done = true
	_hint.visible = false
	_text.text = "%s\n%s\n\n%s" % [tr("END_THE_END"), tr("END_COUNT") % Settings.endings_seen.size(), tr("CREDIT_MADE_BY")]
	var button := Kit.button("PAUSE_MENU", func() -> void: finished.emit(), 280)
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_column.add_child(button)
	button.grab_focus()


func _process(delta: float) -> void:
	_cooldown = maxf(0.0, _cooldown - delta)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		advance()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact") or event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		advance()
