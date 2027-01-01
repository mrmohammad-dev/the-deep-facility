extends RefCounted
## Small helpers so that screens can be assembled in a few lines.


static func label(text: String, size := 22, color := Color(0.86, 0.87, 0.9)) -> Label:
	var node := Label.new()
	node.text = text
	node.add_theme_font_size_override("font_size", size)
	node.add_theme_color_override("font_color", color)
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return node


static func paragraph(text: String, width: float, size := 22, color := Color(0.86, 0.87, 0.9)) -> Label:
	var node := label(text, size, color)
	node.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	node.custom_minimum_size = Vector2(width, 0)
	return node


## Story text follows the reading direction of its language. The alignment is
## set by hand, so the containers around it can stay laid out left to right.
static func story_text(node: Label, rtl: bool, align := true) -> void:
	node.layout_direction = Control.LAYOUT_DIRECTION_LTR
	node.text_direction = Control.TEXT_DIRECTION_RTL if rtl else Control.TEXT_DIRECTION_LTR
	if align:
		node.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT if rtl else HORIZONTAL_ALIGNMENT_LEFT


static func centred(text: String, size := 22, color := Color(0.86, 0.87, 0.9)) -> Label:
	var node := label(text, size, color)
	node.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return node


static func button(text: String, action: Callable, width := 0.0) -> Button:
	var node := Button.new()
	node.text = text
	node.custom_minimum_size = Vector2(width, 52)
	node.pressed.connect(func() -> void: AudioDirector.ui("ui_select"))
	node.pressed.connect(action)
	return node


static func column(separation := 10) -> VBoxContainer:
	var node := VBoxContainer.new()
	node.add_theme_constant_override("separation", separation)
	return node


static func row(separation := 10) -> HBoxContainer:
	var node := HBoxContainer.new()
	node.add_theme_constant_override("separation", separation)
	node.alignment = BoxContainer.ALIGNMENT_CENTER
	return node


static func full_rect(node: Control) -> Control:
	node.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return node


## Anchors (left, top, right, bottom) followed by pixel offsets in the same order.
static func pin(node: Control, anchors: Vector4, offsets: Vector4) -> void:
	node.anchor_left = anchors.x
	node.anchor_top = anchors.y
	node.anchor_right = anchors.z
	node.anchor_bottom = anchors.w
	node.offset_left = offsets.x
	node.offset_top = offsets.y
	node.offset_right = offsets.z
	node.offset_bottom = offsets.w


static func picture(texture: Texture2D, size: Vector2) -> TextureRect:
	var node := TextureRect.new()
	node.texture = texture
	node.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	node.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	node.custom_minimum_size = size
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return node


static func clear(node: Node) -> void:
	for child in node.get_children():
		node.remove_child(child)
		child.queue_free()


## How far (left, top, right, bottom) the notch and rounded corners reach in.
static func safe_margins(view_size: Vector2) -> Vector4:
	if not Settings.is_mobile:
		return Vector4.ZERO
	var window := DisplayServer.window_get_size()
	var safe := DisplayServer.get_display_safe_area()
	if window.x <= 0 or window.y <= 0 or safe.size.x <= 0:
		return Vector4.ZERO
	var ratio := view_size / Vector2(window)
	return Vector4(
		maxf(0.0, safe.position.x * ratio.x),
		maxf(0.0, safe.position.y * ratio.y),
		maxf(0.0, (window.x - safe.end.x) * ratio.x),
		maxf(0.0, (window.y - safe.end.y) * ratio.y))
