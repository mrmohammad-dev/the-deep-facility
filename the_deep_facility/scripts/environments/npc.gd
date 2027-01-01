extends AnimatedSprite2D
## A person standing or walking in a scene: Victor, or a figure from memory.


func setup(who: String) -> void:
	sprite_frames = load("res://assets/characters/%s_frames.tres" % who)
	centered = false
	offset = Vector2(-96, -246)
	z_index = 1
	play("idle")


func walk_to(x: float, speed: float, animation := "walk") -> void:
	flip_h = x < position.x
	play(animation)
	var tween := create_tween()
	tween.tween_property(self, "position:x", x, absf(x - position.x) / maxf(speed, 1.0))
	tween.tween_callback(play.bind("idle"))
