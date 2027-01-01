extends RefCounted
## One look for every menu: cold dark panels with a warm highlight.

const SANS := "res://assets/fonts/DejaVuSans.ttf"
const BOLD := "res://assets/fonts/DejaVuSansCondensed-Bold.ttf"
const SERIF := "res://assets/fonts/DejaVuSerif.ttf"
const MONO := "res://assets/fonts/DejaVuSansMono.ttf"
const HAND := "res://assets/fonts/TeXGyreChorus-MediumItalic.otf"

const TEXT := Color(0.86, 0.87, 0.9)
const DIM := Color(0.6, 0.62, 0.72)
const ACCENT := Color(0.95, 0.72, 0.36)
const PANEL := Color(0.045, 0.05, 0.072, 0.95)
const EDGE := Color(0.27, 0.3, 0.42, 0.95)

static var _theme: Theme = null


static func box(fill: Color, border: Color, width := 1, radius := 6, padding := 12.0) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(width)
	style.set_corner_radius_all(radius)
	style.set_content_margin_all(padding)
	return style


static func get_theme() -> Theme:
	if _theme != null:
		return _theme
	var theme := Theme.new()
	theme.default_font = load(SANS)
	theme.default_font_size = 22
	theme.set_color("font_color", "Label", TEXT)
	theme.set_stylebox("panel", "PanelContainer", box(PANEL, EDGE, 1, 10, 22.0))
	theme.set_constant("v_separation", "PopupMenu", 22)
	for type in ["Button", "OptionButton"]:
		theme.set_stylebox("normal", type, box(Color(0.09, 0.1, 0.14, 0.94), EDGE))
		theme.set_stylebox("hover", type, box(Color(0.14, 0.155, 0.215, 0.97), ACCENT))
		theme.set_stylebox("pressed", type, box(Color(0.19, 0.16, 0.11, 0.98), ACCENT, 2))
		theme.set_stylebox("disabled", type, box(Color(0.06, 0.065, 0.085, 0.85), Color(0.17, 0.18, 0.24)))
		theme.set_stylebox("focus", type, box(Color(0, 0, 0, 0), ACCENT, 2))
		theme.set_color("font_color", type, TEXT)
		theme.set_color("font_hover_color", type, Color.WHITE)
		theme.set_color("font_focus_color", type, Color.WHITE)
		theme.set_color("font_pressed_color", type, ACCENT)
		theme.set_color("font_disabled_color", type, Color(0.4, 0.42, 0.5))
	_theme = theme
	return theme
