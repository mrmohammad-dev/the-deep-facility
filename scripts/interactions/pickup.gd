extends "res://scripts/interactions/interactable.gd"
## An item lying in the world. It stays gone once taken.

@export var item_id := ""


func is_spent() -> bool:
	return GameState.has_flag("picked_" + interact_id) or GameState.has_item(item_id)


func activate(actor: Node) -> void:
	AudioDirector.sfx("pickup")
	GameState.add_item(item_id)
	GameState.set_flag("picked_" + interact_id)
	refresh()
	super.activate(actor)
