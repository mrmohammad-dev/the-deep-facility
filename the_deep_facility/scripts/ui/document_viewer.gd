extends "res://scripts/ui/screen.gd"
## A page from the journal, typeset to suit who wrote it.

const INK := Color(0.11, 0.1, 0.09)
const INK_BLUE := Color(0.08, 0.12, 0.32)
const FADED := Color(0.36, 0.33, 0.29)

var doc_id := ""

var _scroll: ScrollContainer


func build() -> void:
	var data: Dictionary = Narrative.documents.get(doc_id, {})
	var style := str(data.get("style", "typed"))
	var font_path := UiTheme.MONO
	var font_size := 20
	var paper := Color(0.83, 0.8, 0.71)
	match style:
		"news":
			font_path = UiTheme.SERIF
			paper = Color(0.77, 0.76, 0.72)
		"handwritten":
			font_path = UiTheme.HAND
			font_size = 29
			paper = Color(0.86, 0.82, 0.72)
	var ink := INK
	if Loc.is_rtl():
		# The serif, typewriter and script faces have no Persian letters, so
		# handwriting is told apart by its blue ink.
		font_path = UiTheme.SANS
		font_size = 21
		if style == "handwritten":
			font_size = 23
			ink = INK_BLUE
	var font: Font = load(font_path)

	var sheet := PanelContainer.new()
	sheet.add_theme_stylebox_override("panel", UiTheme.box(paper, Color(0.45, 0.4, 0.32), 2, 3, 26.0))
	body.add_child(sheet)
	_scroll = ScrollContainer.new()
	_scroll.custom_minimum_size = Vector2(760, 450)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sheet.add_child(_scroll)
	var page := Kit.column(10)
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	page.layout_direction = Control.LAYOUT_DIRECTION_LTR
	_scroll.add_child(page)
	_text(page, str(data.get("title", doc_id)), load(UiTheme.BOLD), 27, INK)
	_text(page, str(data.get("date", "")), load(UiTheme.SANS), 18, FADED)
	_text(page, str(data.get("body", "")), font, font_size, ink)
	body.add_child(Kit.button("UI_CLOSE", on_cancel, 240))


func _text(parent: Control, content: String, font: Font, font_size: int, color: Color) -> void:
	var node := Kit.paragraph(content, 736, font_size, color)
	node.add_theme_font_override("font", font)
	node.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	Kit.story_text(node, Loc.is_rtl())
	parent.add_child(node)


## The key that picked the page up puts it down again.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		on_cancel()


func _process(delta: float) -> void:
	var push := Input.get_axis("move_up", "crouch")
	if push != 0.0 and _scroll != null:
		_scroll.scroll_vertical += int(push * 700.0 * delta)
