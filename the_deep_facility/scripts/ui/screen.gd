extends Control
## Base for menus and puzzles: dims the game, holds a centred panel, and reports
## when it wants to be closed. Subclasses fill `body` in build().

signal closed

const UiTheme := preload("res://scripts/ui/ui_theme.gd")
const Kit := preload("res://scripts/ui/ui_kit.gd")

var shade := 0.72
var body: VBoxContainer
## What had the keyboard when this screen opened on top of another one.
var return_focus: Control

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
	# Remember which button had the keyboard, so that picking something does not
	# throw the selection back to the top.
	var held := -1
	if is_inside_tree():
		held = _buttons().find(get_viewport().gui_get_focus_owner())
	Kit.clear(body)
	build()
	_restore_focus.call_deferred(held)


func _on_setting_changed(key: String) -> void:
	if key == "language":
		rebuild.call_deferred()


func heading(key: String) -> void:
	body.add_child(Kit.centred(key, 32, UiTheme.ACCENT))


func focus_first() -> void:
	if not _wants_focus():
		return
	var first := _first_button(self)
	if first != null and first.is_inside_tree():
		first.grab_focus()


## Called when a screen that covered this one closes.
func take_focus_back(control: Variant) -> void:
	if not _wants_focus():
		return
	if is_instance_valid(control) and control.is_inside_tree() and control.is_visible_in_tree():
		control.grab_focus()
	else:
		focus_first()


func _restore_focus(index: int) -> void:
	if _closing or not is_inside_tree():
		return
	var buttons := _buttons()
	if index < 0 or buttons.is_empty() or not _wants_focus():
		focus_first()
		return
	var button := buttons[mini(index, buttons.size() - 1)] as Button
	if button.visible and not button.disabled:
		button.grab_focus()
	else:
		focus_first()


func _buttons() -> Array[Node]:
	return body.find_children("*", "Button", true, false)


func _wants_focus() -> bool:
	# On a touch screen the focus frame only looks like something is selected.
	return not Settings.is_mobile or not Input.get_connected_joypads().is_empty()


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
