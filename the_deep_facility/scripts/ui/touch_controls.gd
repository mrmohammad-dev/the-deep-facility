extends CanvasLayer
## Thumb stick and buttons. They feed the same input actions as the keyboard.

const Kit := preload("res://scripts/ui/ui_kit.gd")
const ICON := "res://assets/ui/icons/touch_%s.png"
const NAMES := ["use", "run", "duck", "torch", "bag", "pause"]
const TAP_ACTIONS := {"use": "interact", "torch": "flashlight", "bag": "inventory", "pause": "pause"}
const LIT := Color(0.95, 0.72, 0.36)

var _pad: Control
var _textures: Dictionary = {}
var _buttons: Dictionary = {}
var _fingers: Dictionary = {}
var _sent: Dictionary = {}
var _scale := 1.0
var _stick_finger := -1
var _stick_home := Vector2.ZERO
var _stick_origin := Vector2.ZERO
var _stick := Vector2.ZERO
var _crouching := false


func _ready() -> void:
	layer = 20
	for button_name in NAMES:
		_textures[button_name] = load(ICON % button_name)
	_pad = Control.new()
	_pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pad.layout_direction = Control.LAYOUT_DIRECTION_LTR
	add_child(_pad)
	Kit.full_rect(_pad)
	_pad.draw.connect(_draw_pad)
	get_viewport().size_changed.connect(_layout)
	Settings.changed.connect(_on_setting_changed)
	_layout()


func _on_setting_changed(key: String) -> void:
	if key.begins_with("touch_"):
		_layout()


func _layout() -> void:
	var size := _pad.get_viewport_rect().size
	var edge := Kit.safe_margins(size)
	_scale = float(Settings.get_value("touch_scale"))
	var right := size.x - edge.z
	var bottom := size.y - edge.w
	var s := _scale
	_buttons = {
		"use": [Vector2(right - 132 * s, bottom - 138 * s), 68.0 * s],
		"run": [Vector2(right - 296 * s, bottom - 96 * s), 52.0 * s],
		"duck": [Vector2(right - 118 * s, bottom - 302 * s), 50.0 * s],
		"torch": [Vector2(right - 270 * s, bottom - 236 * s), 50.0 * s],
		"bag": [Vector2(right - 172 * s, edge.y + 62 * s), 40.0 * s],
		"pause": [Vector2(right - 66 * s, edge.y + 62 * s), 40.0 * s],
	}
	_stick_home = Vector2(edge.x + 170 * s, bottom - 170 * s)
	_pad.queue_redraw()


## Hides or shows the controls. A thumb still resting on the stick and the
## crouch toggle are remembered, so they carry on after a line of dialogue.
func set_active(value: bool) -> void:
	if value == visible:
		return
	visible = value
	if value:
		_apply_stick()
	else:
		_fingers.clear()
		for action in _sent.keys():
			_set_action(action, false)
	_pad.queue_redraw()


## Forgets the crouch toggle (a new room, or waking at a checkpoint).
func stand_up() -> void:
	_crouching = false
	_apply_holds()


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		# A lifted finger is noticed even while the controls are hidden.
		if not event.pressed:
			_release(event.index)
		elif visible:
			_press(event.index, event.position)
	elif event is InputEventScreenDrag and event.index == _stick_finger:
		_move_stick(event.position)


func _press(finger: int, at: Vector2) -> void:
	for button_name in _buttons:
		var spec: Array = _buttons[button_name]
		if at.distance_to(spec[0]) <= spec[1] * 1.15:
			_fingers[finger] = button_name
			if TAP_ACTIONS.has(button_name):
				_set_action(TAP_ACTIONS[button_name], true)
			elif button_name == "duck":
				_crouching = not _crouching
			_apply_holds()
			return
	var size := _pad.get_viewport_rect().size
	if _stick_finger < 0 and at.x < size.x * 0.5 and at.y > size.y * 0.35:
		_stick_finger = finger
		_stick_origin = at
		_stick = Vector2.ZERO
		_pad.queue_redraw()


func _release(finger: int) -> void:
	if finger == _stick_finger:
		_stick_finger = -1
		_stick = Vector2.ZERO
		_apply_stick()
		return
	if not _fingers.has(finger):
		return
	var button_name: String = _fingers[finger]
	_fingers.erase(finger)
	if TAP_ACTIONS.has(button_name):
		_set_action(TAP_ACTIONS[button_name], false)
	_apply_holds()


func _move_stick(at: Vector2) -> void:
	_stick = ((at - _stick_origin) / (78.0 * _scale)).limit_length(1.0)
	_apply_stick()


func _apply_stick() -> void:
	var amount := absf(_stick.x)
	var strength := 0.0
	if amount > 0.18:
		strength = 1.0 if amount > 0.5 else 0.6
	_set_action("move_right", _stick.x > 0.18, strength)
	_set_action("move_left", _stick.x < -0.18, strength)
	_apply_holds()


func _apply_holds() -> void:
	_set_action("run", _fingers.values().has("run") or absf(_stick.x) > 0.93)
	_set_action("crouch", _crouching or _stick.y > 0.72)
	_pad.queue_redraw()


func _set_action(action: String, pressed: bool, strength := 1.0) -> void:
	if pressed and not visible:
		return
	var value := strength if pressed else 0.0
	if is_equal_approx(float(_sent.get(action, 0.0)), value):
		return
	_sent[action] = value
	var event := InputEventAction.new()
	event.action = action
	event.pressed = pressed
	event.strength = value
	Input.parse_input_event(event)


func _draw_pad() -> void:
	var alpha := float(Settings.get_value("touch_opacity"))
	for button_name in _buttons:
		var spec: Array = _buttons[button_name]
		var centre: Vector2 = spec[0]
		var radius: float = spec[1]
		var held: bool = _fingers.values().has(button_name) or (button_name == "duck" and _crouching)
		var ring := LIT if held else Color(0.7, 0.74, 0.86)
		_pad.draw_circle(centre, radius, Color(0.04, 0.05, 0.08, alpha * 0.72))
		_pad.draw_arc(centre, radius, 0.0, TAU, 40, Color(ring, alpha), 2.5, true)
		var icon_size := Vector2.ONE * radius * 1.3
		_pad.draw_texture_rect(_textures[button_name], Rect2(centre - icon_size / 2.0, icon_size), false,
				Color(1, 1, 1, alpha))
	var base := _stick_origin if _stick_finger >= 0 else _stick_home
	_pad.draw_circle(base, 84.0 * _scale, Color(0.04, 0.05, 0.08, alpha * 0.45))
	_pad.draw_arc(base, 84.0 * _scale, 0.0, TAU, 48, Color(0.7, 0.74, 0.86, alpha * 0.8), 2.0, true)
	_pad.draw_circle(base + _stick * 70.0 * _scale, 34.0 * _scale, Color(0.75, 0.78, 0.9, alpha * 0.75))
