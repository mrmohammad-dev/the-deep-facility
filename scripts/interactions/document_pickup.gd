extends "res://scripts/interactions/interactable.gd"
## A paper that goes into the journal and can be read again where it lies.

@export var doc_id := ""


func use_animation() -> String:
	return "read"


func activate(actor: Node) -> void:
	AudioDirector.sfx("paper")
	GameState.add_document(doc_id)
	super.activate(actor)
	Events.request_document.emit(doc_id)
