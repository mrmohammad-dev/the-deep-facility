extends "res://scripts/ui/screen.gd"
## Two calls on the intercom, one real. Three rounds. A wrong answer is heard.

signal solved
signal failed

const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")

var _round := 0
var _busy := false


func build() -> void:
	heading("PZ_VOICES_TITLE")
	body.add_child(Kit.paragraph("PZ_VOICES_HINT", 860, 18, UiTheme.DIM))
	var counter := Kit.centred(tr("PZ_VOICES_ROUND") % (_round + 1), 22, UiTheme.ACCENT)
	counter.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	body.add_child(counter)
	for choice in 2:
		var line := Kit.row(14)
		line.alignment = BoxContainer.ALIGNMENT_BEGIN
		var play := Kit.button("JOURNAL_PLAY", _listen, 110)
		line.add_child(play)
		var key := "VOICE_%s%d" % ["A" if choice == 0 else "B", _round + 1]
		var words := Kit.paragraph(key, 520, 21)
		words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		line.add_child(words)
		line.add_child(Kit.button("VOICE_ANSWER", _choose.bind(choice), 210))
		body.add_child(line)
	body.add_child(Kit.button("UI_BACK", on_cancel, 240))


func _listen() -> void:
	AudioDirector.ui("radio_on")
	AudioDirector.voice("victor")


func _choose(choice: int) -> void:
	if _busy or _closing:
		return
	if not Logic.voice_correct(_round, choice):
		_busy = true
		failed.emit()
		return
	_round += 1
	AudioDirector.ui("radio_off")
	if _round >= Logic.VOICE_ANSWERS.size():
		_busy = true
		solved.emit()
		return
	rebuild()
