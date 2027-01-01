extends "res://scripts/interactions/interactable.gd"
## A cupboard or locker the player can shut themselves into.


func prompt() -> String:
	return tr("PROMPT_HIDE")


func activate(actor: Node) -> void:
	if actor != null and actor.has_method("enter_hiding"):
		actor.enter_hiding(self)
