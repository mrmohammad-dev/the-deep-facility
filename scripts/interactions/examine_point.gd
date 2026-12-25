extends "res://scripts/interactions/interactable.gd"
## Something to look at. Elias says a line, and the story may react.

@export var dialogue_key := ""


func use_animation() -> String:
	return "look" if art == null else "interact"


func activate(actor: Node) -> void:
	if dialogue_key != "":
		Events.request_dialogue.emit(dialogue_key)
	super.activate(actor)
