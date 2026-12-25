extends Control
## Base for menus and puzzles: dims the game, holds a centred panel, and reports
## when it wants to be closed. Subclasses fill `body` in build().

signal closed

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")

var shade := 0.72
var body: VBoxContainer

var _closing := false


func _ready() -> void:
	theme = UiTheme.get_theme()
	process_mode = Node.PROCESS_MODE_ALWAYS
	Kit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var backdrop := ColorRect.new()
	backdrop.color = Color(0, 0, 0, shade)
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(backdrop)
	Kit.full_rect(backdrop)
	var centre := CenterContainer.new()
	add_child(centre)
	Kit.full_rect(centre)
	var frame := PanelContainer.new()
	centre.add_child(frame)
	body = Kit.column(12)
	frame.add_child(body)
	build()
	Settings.changed.connect(_on_setting_changed)
	focus_first.call_deferred()


func build() -> void:
	pass


func rebuild() -> void:
	Kit.clear(body)
	build()
	focus_first.call_deferred()


func _on_setting_changed(key: String) -> void:
	if key == "language":
		rebuild.call_deferred()


func heading(key: String) -> void:
	body.add_child(Kit.centred(key, 32, UiTheme.ACCENT))


func focus_first() -> void:
	var first := _first_button(self)
	if first != null and first.is_inside_tree():
		first.grab_focus()


func _first_button(node: Node) -> Button:
	for child in node.get_children():
		if child is Button and child.visible and not child.disabled:
			return child
		var found := _first_button(child)
		if found != null:
			return found
	return null


func close() -> void:
	if _closing:
		return
	_closing = true
	closed.emit()


## Escape or the Android back button.
func on_cancel() -> void:
	AudioDirector.ui("ui_back")
	close()
