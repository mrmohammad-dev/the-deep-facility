extends StaticBody2D
## Something solid: a wall end, a low pipe, or a gate that a story flag opens.
## The node sits at the bottom edge of the obstacle.

@export var size := Vector2(60, 800)
@export var until_flag := ""

var _shape: CollisionShape2D


func _ready() -> void:
	collision_layer = 1
	collision_mask = 0
	_shape = CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = size
	_shape.shape = rectangle
	_shape.position = Vector2(0, -size.y / 2.0)
	add_child(_shape)
	Events.flag_changed.connect(_on_flag_changed)
	_apply()


func _on_flag_changed(_flag: String) -> void:
	_apply()


func _apply() -> void:
	if until_flag != "" and GameState.has_flag(until_flag):
		_shape.set_deferred("disabled", true)
