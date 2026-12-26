extends Area2D
## Invisible strip that reports the player walking into it, once per visit.

@export var zone_id := ""
@export var width := 80.0

var _fired := false


func _ready() -> void:
	collision_layer = 0
	collision_mask = 4
	monitorable = false
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = Vector2(width, 300)
	shape.shape = rectangle
	shape.position = Vector2(0, -150)
	add_child(shape)
	body_entered.connect(_on_body_entered)


func _on_body_entered(body: Node2D) -> void:
	# A body just teleported away is still at its old place for one physics step.
	if _fired or absf(body.global_position.x - global_position.x) > width / 2.0 + 80.0:
		return
	_fired = true
	_report.call_deferred()


func _report() -> void:
	Events.zone_entered.emit(zone_id)
