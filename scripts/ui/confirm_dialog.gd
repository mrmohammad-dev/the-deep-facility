extends "res://scripts/ui/screen.gd"
## Yes or no. "No" has the focus so that nothing drastic happens by accident.

signal answered(yes: bool)

var message := ""


func build() -> void:
	var text := Kit.paragraph(message, 560, 26)
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(text)
	var line := Kit.row(18)
	line.add_child(Kit.button("UI_NO", _answer.bind(false), 200))
	line.add_child(Kit.button("UI_YES", _answer.bind(true), 200))
	body.add_child(line)


func _answer(yes: bool) -> void:
	if _closing:
		return
	answered.emit(yes)
	close()


func on_cancel() -> void:
	_answer(false)
