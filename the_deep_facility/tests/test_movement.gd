extends "res://tests/test_case.gd"
## Movement rules, and Elias against the real collision shapes of the rooms.

const Motion := preload("res://scripts/player/player_motion.gd")


func test_motion_rules() -> void:
	near(Motion.next_velocity(0.0, 1.0, false, false, 1.0), Motion.WALK_SPEED, 0.01, "walking speed")
	near(Motion.next_velocity(0.0, -1.0, true, false, 1.0), -Motion.RUN_SPEED, 0.01, "running left")
	near(Motion.next_velocity(0.0, 1.0, true, true, 1.0), Motion.CROUCH_SPEED, 0.01, "no running while low")
	near(Motion.next_velocity(120.0, 0.0, false, false, 1.0), 0.0, 0.01, "friction stops him")
	equal(Motion.animation_for(0.0, false), "idle", "still")
	equal(Motion.animation_for(150.0, false), "walk", "walking")
	equal(Motion.animation_for(300.0, false), "run", "running")
	equal(Motion.animation_for(0.0, true), "crouch_idle", "crouching")
	equal(Motion.animation_for(-90.0, true), "crouch_walk", "sneaking")
	near(Motion.noise_radius(0.0, false), 0.0, 0.01, "standing is silent")
	check(Motion.noise_radius(90.0, true) < Motion.noise_radius(150.0, false), "sneaking is quieter")
	check(Motion.noise_radius(150.0, false) < Motion.noise_radius(300.0, false), "running is loud")
	near(Motion.drain_battery(50.0, 8.0, true), 48.0, 0.01, "the torch drains")
	near(Motion.drain_battery(50.0, 8.0, false), 50.0, 0.01, "an unlit torch keeps its charge")
	near(Motion.refill(90.0), 100.0, 0.01, "batteries never overfill")
	check(Motion.torch_strength(0.0) >= 0.39, "the torch never dies completely")
	done()


func test_walking_running_and_crouching() -> void:
	reset_state()
	var player := spawn_player(500.0)
	Engine.time_scale = 4.0
	await frames(3)
	Input.action_press("move_right")
	await frames(30)
	check(player.global_position.x > 520.0, "he walks right")
	near(player.velocity.x, Motion.WALK_SPEED, 1.0, "at walking speed")
	equal(player.sprite.animation, "walk", "walk animation")
	Input.action_press("run")
	await frames(20)
	near(player.velocity.x, Motion.RUN_SPEED, 1.0, "at running speed")
	equal(player.sprite.animation, "run", "run animation")
	Input.action_release("run")
	Input.action_press("crouch")
	await frames(20)
	check(player.crouched, "he ducks")
	near(player.velocity.x, Motion.CROUCH_SPEED, 1.0, "at sneaking speed")
	equal(player.sprite.animation, "crouch_walk", "sneak animation")
	Input.action_release("move_right")
	await frames(20)
	near(player.velocity.x, 0.0, 1.0, "he stops")
	equal(player.sprite.animation, "crouch_idle", "crouch idle animation")
	Input.action_release("crouch")
	await frames(5)
	check(not player.crouched, "he stands up again")
	Input.action_press("move_left")
	await frames(10)
	check(player.facing < 0.0 and player.sprite.flip_h, "he turns round")
	done()


func test_the_security_gate_blocks_until_it_opens() -> void:
	reset_state()
	load_room("security")
	var player := spawn_player(1700.0)
	Engine.time_scale = 4.0
	await frames(3)
	Input.action_press("move_right")
	await frames(45)
	near(player.global_position.x, 1785.0, 3.0, "stopped by the closed gate")
	GameState.set_flag("gate_unlocked")
	await frames(45)
	check(player.global_position.x > 1900.0, "through the open gate")
	done()


func test_the_ends_of_a_room_are_solid() -> void:
	reset_state()
	var room := load_room("study")
	var player := spawn_player(60.0)
	Engine.time_scale = 4.0
	await frames(3)
	Input.action_press("move_left")
	await frames(20)
	near(player.global_position.x, 20.0, 2.0, "the left wall")
	Input.action_release("move_left")
	player.global_position.x = room.width - 60.0
	Input.action_press("move_right")
	await frames(20)
	near(player.global_position.x, room.width - 20.0, 2.0, "the right wall")
	done()


func test_low_pipes_must_be_crawled_under() -> void:
	reset_state()
	load_room("tunnels")
	var player := spawn_player(1150.0)
	Engine.time_scale = 4.0
	await frames(3)
	check(player.can_stand(), "open floor")
	Input.action_press("move_right")
	await frames(30)
	check(player.global_position.x < 1227.0, "standing, he cannot pass the pipe")
	Input.action_press("crouch")
	var under := func() -> bool: return player.global_position.x > 1320.0
	var got_under: bool = await wait_until(under)
	check(got_under, "crouching, he gets under it")
	Input.action_release("crouch")
	await frames(3)
	check(player.crouched and not player.can_stand(), "there is no room to stand up there")
	var clear := func() -> bool: return player.global_position.x > 1470.0 and not player.crouched
	var got_clear: bool = await wait_until(clear)
	check(got_clear, "he straightens up past the pipe")
	done()


func test_every_room_can_be_walked_from_end_to_end() -> void:
	for room_id: String in room_data():
		reset_state()
		GameState.set_flag("gate_unlocked")
		var room := load_room(room_id)
		var player := spawn_player(room.spawn_position("start").x)
		Engine.time_scale = 8.0
		await frames(2)
		Input.action_press("move_right")
		if room.low_zones.is_empty():
			Input.action_press("run")
		else:
			Input.action_press("crouch")
		var goal := room.width - 40.0
		var arrived := func() -> bool: return player.global_position.x >= goal
		var got_there: bool = await wait_until(arrived, 30.0)
		check(got_there, "%s: stuck at x = %d" % [room_id, int(player.global_position.x)])
		release_inputs()
		Engine.time_scale = 1.0
		drop(player)
		drop(room)
		await frames(2)
	done()
