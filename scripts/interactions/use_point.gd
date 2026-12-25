extends "res://scripts/interactions/interactable.gd"
## A choice that cannot be taken back, so it asks first.

@export var confirm_key := ""


func activate(_actor: Node) -> void:
	Events.request_confirm.emit(confirm_key, interact_id)
