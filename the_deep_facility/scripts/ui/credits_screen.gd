extends "res://scripts/ui/screen.gd"
## Credits and licences.


func build() -> void:
	heading("MENU_CREDITS")
	body.add_child(Kit.paragraph("CREDITS_BODY", 720, 20))
	body.add_child(Kit.button("UI_BACK", on_cancel, 240))
