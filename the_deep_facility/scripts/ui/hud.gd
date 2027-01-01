extends CanvasLayer
## Objective, prompts, toasts, captions, torch battery and chapter titles.

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")

var touch_layout := false

var _root: Control
var _objective_box: VBoxContainer
var _objective: Label
var _location: Label
var _toasts: VBoxContainer
var _prompt: Label
var _caption: Label
var _hidden: Label
var _torch_row: HBoxContainer
var _battery: ProgressBar
var _card: Label
var _objective_time := 0.0
var _caption_time := 0.0
var _card_tween: Tween
var _player: Node = null


func _ready() -> void:
	layer = 10
	_root = Control.new()
	_root.theme = UiTheme.get_theme()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	Kit.full_rect(_root)

	_objective_box = Kit.column(2)
	_location = Kit.label("", 18, UiTheme.DIM)
	_objective = Kit.paragraph("", 520, 22)
	_shadowed(_objective)
	_shadowed(_location)
	_objective_box.add_child(_location)
	_objective_box.add_child(_objective)
	_root.add_child(_objective_box)

	_toasts = Kit.column(6)
	_root.add_child(_toasts)

	_prompt = _line(26, Color.WHITE)
	_caption = _line(22, Color(0.8, 0.84, 0.94))
	_hidden = _line(22, UiTheme.ACCENT)
	_hidden.text = "HUD_HIDDEN"
	_hidden.visible = false

	_torch_row = Kit.row(10)
	_torch_row.alignment = BoxContainer.ALIGNMENT_BEGIN
	_torch_row.add_child(Kit.label("HUD_TORCH", 16, UiTheme.DIM))
	_battery = ProgressBar.new()
	_battery.show_percentage = false
	_battery.custom_minimum_size = Vector2(150, 10)
	_battery.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_battery.add_theme_stylebox_override("background", UiTheme.box(Color(0, 0, 0, 0.55), UiTheme.EDGE, 1, 3, 0.0))
	_battery.add_theme_stylebox_override("fill", UiTheme.box(UiTheme.ACCENT, UiTheme.ACCENT, 0, 3, 0.0))
	_torch_row.add_child(_battery)
	_root.add_child(_torch_row)

	_card = Kit.centred("", 44, UiTheme.TEXT)
	_card.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_shadowed(_card)
	_card.modulate.a = 0.0
	_root.add_child(_card)

	_layout()
	get_viewport().size_changed.connect(_layout)
	Events.objective_changed.connect(_on_objective_changed)
	Events.item_added.connect(_on_item_added)
	Events.document_added.connect(_on_document_added)
	Events.audio_log_added.connect(_on_audio_log_added)
	Events.toast.connect(show_toast)
	Events.prompt_changed.connect(_on_prompt_changed)
	Events.caption.connect(_on_caption)
	Events.chapter_started.connect(_on_chapter_started)
	refresh()


func watch(player: Node) -> void:
	_player = player


func _shadowed(node: Label) -> void:
	node.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	node.add_theme_constant_override("outline_size", 6)


func _line(size: int, color: Color) -> Label:
	var node := Kit.centred("", size, color)
	_shadowed(node)
	_root.add_child(node)
	return node


func _layout() -> void:
	var size := _root.get_viewport_rect().size
	var edge := Kit.safe_margins(size)
	Kit.pin(_objective_box, Vector4(0, 0, 0, 0), Vector4(24 + edge.x, 18 + edge.y, 560 + edge.x, 130 + edge.y))
	var toast_top := (130.0 if touch_layout else 24.0) + edge.y
	Kit.pin(_toasts, Vector4(1, 0, 1, 0), Vector4(-460 - edge.z, toast_top, -24 - edge.z, toast_top + 260))
	var lift := 40.0 if touch_layout else 0.0
	Kit.pin(_prompt, Vector4(0, 1, 1, 1), Vector4(0, -150 - lift - edge.w, 0, -112 - lift - edge.w))
	Kit.pin(_caption, Vector4(0, 1, 1, 1), Vector4(0, -212 - lift - edge.w, 0, -176 - lift - edge.w))
	Kit.pin(_hidden, Vector4(0, 1, 1, 1), Vector4(0, -108 - edge.w, 0, -72 - edge.w))
	if touch_layout:
		Kit.pin(_torch_row, Vector4(0, 0, 0, 0), Vector4(24 + edge.x, 136 + edge.y, 300 + edge.x, 162 + edge.y))
	else:
		Kit.pin(_torch_row, Vector4(0, 1, 0, 1), Vector4(24 + edge.x, -52 - edge.w, 320 + edge.x, -22 - edge.w))
	Kit.pin(_card, Vector4(0, 0, 1, 1), Vector4(0, -120, 0, -120))


func set_touch_layout(value: bool) -> void:
	touch_layout = value
	if _root != null:
		# In Persian the HUD would otherwise flip onto the pause and bag buttons.
		_root.layout_direction = Control.LAYOUT_DIRECTION_LTR if value else Control.LAYOUT_DIRECTION_INHERITED
		_layout()


func refresh() -> void:
	_objective.text = GameState.objective
	_objective_time = 8.0
	_prompt.text = ""
	_caption.text = ""


func set_location(room_id: String) -> void:
	_location.text = "ROOM_" + room_id.to_upper()
	_objective_time = maxf(_objective_time, 5.0)


func show_toast(message: String) -> void:
	var note := Kit.paragraph(message, 420, 20, Color(0.94, 0.92, 0.86))
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	note.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_shadowed(note)
	_toasts.add_child(note)
	while _toasts.get_child_count() > 4:
		var oldest := _toasts.get_child(0)
		_toasts.remove_child(oldest)
		oldest.queue_free()
	var time := 2.6 + message.length() * 0.035
	var tween := note.create_tween()
	tween.tween_interval(time)
	tween.tween_property(note, "modulate:a", 0.0, 0.6)
	tween.tween_callback(note.queue_free)


func _on_objective_changed(key: String) -> void:
	_objective.text = key
	_objective_time = 10.0


func _on_item_added(item_id: String) -> void:
	show_toast(tr("TOAST_ITEM") % Narrative.item_name(item_id))


func _on_document_added(_doc_id: String) -> void:
	show_toast(tr("TOAST_DOC"))


func _on_audio_log_added(_log_id: String) -> void:
	show_toast(tr("TOAST_LOG"))


func _on_prompt_changed(text: String) -> void:
	if text == "" or touch_layout:
		_prompt.text = text
	else:
		_prompt.text = "[ E ]   " + text


func _on_caption(text: String, duration: float) -> void:
	if not bool(Settings.get_value("captions")):
		return
	_caption.text = text
	_caption_time = duration


func _on_chapter_started(number: int) -> void:
	_card.text = "CH_%d" % number
	if _card_tween != null and _card_tween.is_valid():
		_card_tween.kill()
	_card.modulate.a = 0.0
	_card_tween = create_tween()
	_card_tween.tween_property(_card, "modulate:a", 1.0, 0.9)
	_card_tween.tween_interval(2.2)
	_card_tween.tween_property(_card, "modulate:a", 0.0, 1.2)


func _process(delta: float) -> void:
	_objective_time -= delta
	var wanted := 1.0 if _objective_time > 0.0 else 0.38
	_objective_box.modulate.a = move_toward(_objective_box.modulate.a, wanted, delta)
	if _caption_time > 0.0:
		_caption_time -= delta
		if _caption_time <= 0.0:
			_caption.text = ""
	_battery.value = GameState.battery
	_hidden.visible = _player != null and _player.is_hidden()
