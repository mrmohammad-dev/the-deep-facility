extends Node
## Registers input actions in code. Physical key codes keep WASD working on any
## keyboard layout (including Persian).

const DEADZONE := 0.3
## Matches every controller, not only the first one.
const ANY_DEVICE := -1
const KEYS := {
	"move_left": [KEY_A, KEY_LEFT],
	"move_right": [KEY_D, KEY_RIGHT],
	"move_up": [KEY_W, KEY_UP],
	"crouch": [KEY_S, KEY_DOWN, KEY_CTRL],
	"run": [KEY_SHIFT],
	"interact": [KEY_E],
	"flashlight": [KEY_F],
	"pause": [KEY_ESCAPE],
	"inventory": [KEY_TAB, KEY_I],
}
const PAD_BUTTONS := {
	"move_left": [JOY_BUTTON_DPAD_LEFT],
	"move_right": [JOY_BUTTON_DPAD_RIGHT],
	"crouch": [JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_B],
	"run": [JOY_BUTTON_RIGHT_SHOULDER],
	"interact": [JOY_BUTTON_A],
	"flashlight": [JOY_BUTTON_Y],
	"pause": [JOY_BUTTON_START],
	"inventory": [JOY_BUTTON_BACK],
}


func _ready() -> void:
	setup()


func setup() -> void:
	for action in KEYS:
		if not InputMap.has_action(action):
			InputMap.add_action(action, DEADZONE)
		for key in KEYS[action]:
			var event := InputEventKey.new()
			event.physical_keycode = key
			_add(action, event)
		for button in PAD_BUTTONS.get(action, []):
			_add_button(action, button)
	_add_stick("move_left", JOY_AXIS_LEFT_X, -1.0)
	_add_stick("move_right", JOY_AXIS_LEFT_X, 1.0)
	# The engine's own menu action has no gamepad button of its own.
	_add_button("ui_accept", JOY_BUTTON_A)


func _add_button(action: String, button: int) -> void:
	var pad := InputEventJoypadButton.new()
	pad.device = ANY_DEVICE
	pad.button_index = button
	_add(action, pad)


func _add_stick(action: String, axis: int, value: float) -> void:
	var motion := InputEventJoypadMotion.new()
	motion.device = ANY_DEVICE
	motion.axis = axis
	motion.axis_value = value
	_add(action, motion)


func _add(action: String, event: InputEvent) -> void:
	if not InputMap.action_has_event(action, event):
		InputMap.action_add_event(action, event)
