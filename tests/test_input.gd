extends "res://tests/test_case.gd"
## Keyboard, gamepad and touch all drive the same actions.

const TouchControls := preload("res://scripts/ui/touch_controls.gd")
const ExaminePoint := preload("res://scripts/interactions/examine_point.gd")


func test_keyboard_and_gamepad_bindings() -> void:
	var keys := {
		KEY_A: "move_left", KEY_D: "move_right", KEY_LEFT: "move_left", KEY_RIGHT: "move_right",
		KEY_S: "crouch", KEY_SHIFT: "run", KEY_E: "interact", KEY_F: "flashlight",
		KEY_ESCAPE: "pause", KEY_TAB: "inventory",
	}
	for code in keys:
		var event := InputEventKey.new()
		event.physical_keycode = code
		check(event.is_action(keys[code]), "%s should be %s" % [OS.get_keycode_string(code), keys[code]])
	var buttons := {JOY_BUTTON_A: "interact", JOY_BUTTON_START: "pause", JOY_BUTTON_Y: "flashlight"}
	for index in buttons:
		for device in [0, 1]:
			var event := InputEventJoypadButton.new()
			event.device = device
			event.button_index = index
			check(event.is_action(buttons[index]), "no gamepad button for " + str(buttons[index]))
	var accept := InputEventJoypadButton.new()
	accept.button_index = JOY_BUTTON_A
	check(accept.is_action("ui_accept"), "the pad presses menu buttons")
	done()


func test_keys_reach_the_player() -> void:
	reset_state()
	var player := spawn_player(500.0)
	var bench: ExaminePoint = scene_of("res://scenes/interactions/examine_point.tscn")
	bench.interact_id = "bench"
	bench.position = Vector2(520, Room.FLOOR_Y)
	place(bench)
	var used: Array = []
	var on_used := func(id: String) -> void: used.append(id)
	Events.interacted.connect(on_used)
	await frames(4)
	var lit: bool = player.torch.on
	_tap(KEY_F)
	equal(player.torch.on, not lit, "F switches the torch")
	check(player.target == bench, "the bench is in reach")
	_tap(KEY_E)
	equal(used, ["bench"], "E uses what is in reach")
	Events.interacted.disconnect(on_used)
	done()


func test_touch_controls_drive_the_same_actions() -> void:
	reset_state()
	var touch := TouchControls.new()
	place(touch)
	await frames(2)
	var view: Vector2 = host.get_viewport().get_visible_rect().size
	var thumb := Vector2(view.x * 0.15, view.y * 0.85)
	_finger(touch, 0, thumb, true)
	_drag(touch, 0, thumb + Vector2(120, 0))
	check(Input.is_action_pressed("move_right"), "the stick walks right")
	check(Input.is_action_pressed("run"), "pushed all the way, he runs")
	_drag(touch, 0, thumb + Vector2(35, 0))
	near(Input.get_axis("move_left", "move_right"), 0.6, 0.05, "a light push is slower")
	check(not Input.is_action_pressed("run"), "and does not run")
	_drag(touch, 0, thumb + Vector2(-120, 0))
	check(Input.is_action_pressed("move_left") and not Input.is_action_pressed("move_right"), "left")
	_finger(touch, 0, thumb, false)
	check(not Input.is_action_pressed("move_left"), "lifting the thumb stops him")

	var use_at: Vector2 = touch._buttons["use"][0]
	_finger(touch, 1, use_at, true)
	check(Input.is_action_pressed("interact"), "the use button")
	_finger(touch, 1, use_at, false)
	check(not Input.is_action_pressed("interact"), "released")

	var duck_at: Vector2 = touch._buttons["duck"][0]
	_finger(touch, 2, duck_at, true)
	_finger(touch, 2, duck_at, false)
	check(Input.is_action_pressed("crouch"), "crouch stays on")
	_finger(touch, 2, duck_at, true)
	_finger(touch, 2, duck_at, false)
	check(not Input.is_action_pressed("crouch"), "and off again")

	_finger(touch, 3, thumb, true)
	_drag(touch, 3, thumb + Vector2(120, 0))
	touch.set_active(false)
	Input.flush_buffered_events()
	check(not Input.is_action_pressed("move_right"), "hiding the controls lets go of everything")
	done()


func _tap(code: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = code
		event.pressed = pressed
		host.get_viewport().push_input(event)


func _finger(touch: TouchControls, index: int, at: Vector2, pressed: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = index
	event.position = at
	event.pressed = pressed
	touch._input(event)
	Input.flush_buffered_events()


func _drag(touch: TouchControls, index: int, at: Vector2) -> void:
	var event := InputEventScreenDrag.new()
	event.index = index
	event.position = at
	touch._input(event)
	Input.flush_buffered_events()
