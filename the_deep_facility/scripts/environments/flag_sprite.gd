extends Sprite2D
## Scenery that changes once something has happened. Anchored bottom-centre.

@export var flag := ""
@export var texture_on: Texture2D

var _texture_off: Texture2D


func _ready() -> void:
	_texture_off = texture
	centered = false
	Events.flag_changed.connect(_on_flag_changed)
	_apply()


func _on_flag_changed(_flag: String) -> void:
	_apply()


func _apply() -> void:
	texture = texture_on if GameState.has_flag(flag) and texture_on != null else _texture_off
	if texture != null:
		offset = Vector2(-texture.get_width() / 2.0, -texture.get_height())
