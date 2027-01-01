extends "res://scripts/ui/screen.gd"
## Audio, subtitles, language, graphics, display and touch settings.

const LABEL_WIDTH := 330.0

var _fullscreen: CheckButton


func build() -> void:
	heading("SET_TITLE")
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(760, 440)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	body.add_child(scroll)
	var list := Kit.column(10)
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list)

	_section(list, "SET_AUDIO")
	_slider(list, "SET_MASTER", "master")
	_slider(list, "SET_MUSIC", "music")
	_slider(list, "SET_SFX", "sfx")
	_slider(list, "SET_AMBIENCE", "ambience")
	_slider(list, "SET_VOICE", "voice")

	_section(list, "SET_SUBTITLES")
	_toggle(list, "SET_SUB_SHOW", "captions")
	_choice(list, "SET_SUB_SIZE", "subtitle_size", [tr("SET_SUB_SMALL"), tr("SET_SUB_MEDIUM"), tr("SET_SUB_LARGE")])
	_slider(list, "SET_SUB_BG", "subtitle_bg")

	_section(list, "SET_LANGUAGE")
	_language(list)
	list.add_child(Kit.paragraph("SET_LANG_NOTE", 700, 18, UiTheme.DIM))

	_section(list, "SET_GRAPHICS")
	_choice(list, "SET_QUALITY", "quality", [tr("SET_Q_LOW"), tr("SET_Q_MEDIUM"), tr("SET_Q_HIGH")])

	if Settings.is_mobile or OS.get_cmdline_user_args().has("--touch"):
		_slider(list, "SET_TOUCH_SIZE", "touch_scale", 0.7, 1.4)
		_slider(list, "SET_TOUCH_OPACITY", "touch_opacity", 0.2, 1.0)
		_toggle(list, "SET_VIBRATION", "vibration")
	if not Settings.is_mobile:
		_section(list, "SET_DISPLAY")
		_fullscreen = _toggle(list, "SET_FULLSCREEN", "fullscreen")
		var sizes: Array = []
		for option in Settings.RESOLUTIONS:
			# The leading mark keeps width before height in Persian.
			sizes.append("\u200e%d × %d" % [option.x, option.y])
		_choice(list, "SET_RESOLUTION", "resolution", sizes)
		_toggle(list, "SET_VSYNC", "vsync")
		_section(list, "SET_CONTROLS")
		list.add_child(Kit.paragraph("SET_KEYS", 700, 18, UiTheme.DIM))

	body.add_child(Kit.button("UI_BACK", on_cancel, 240))


func _on_setting_changed(key: String) -> void:
	super(key)
	# F11 changes this from outside the menu.
	if key == "fullscreen" and is_instance_valid(_fullscreen):
		_fullscreen.set_pressed_no_signal(bool(Settings.get_value("fullscreen")))


func _section(parent: Control, key: String) -> void:
	parent.add_child(Kit.label(key, 24, UiTheme.ACCENT))


func _line(parent: Control, key: String) -> HBoxContainer:
	var line := Kit.row(16)
	line.alignment = BoxContainer.ALIGNMENT_BEGIN
	var name_label := Kit.label(key, 20)
	name_label.custom_minimum_size = Vector2(LABEL_WIDTH, 0)
	line.add_child(name_label)
	parent.add_child(line)
	return line


func _slider(parent: Control, key: String, setting: String, low := 0.0, high := 1.0) -> void:
	var slider := HSlider.new()
	slider.min_value = low
	slider.max_value = high
	slider.step = 0.05
	slider.value = float(Settings.get_value(setting))
	slider.custom_minimum_size = Vector2(360, 40)
	slider.value_changed.connect(func(value: float) -> void: Settings.set_value(setting, value))
	_line(parent, key).add_child(slider)


func _toggle(parent: Control, key: String, setting: String) -> CheckButton:
	var box := CheckButton.new()
	box.button_pressed = bool(Settings.get_value(setting))
	box.toggled.connect(func(value: bool) -> void: Settings.set_value(setting, value))
	_line(parent, key).add_child(box)
	return box


func _choice(parent: Control, key: String, setting: String, options: Array) -> void:
	var menu := OptionButton.new()
	for option in options:
		menu.add_item(option)
	menu.selected = clampi(int(Settings.get_value(setting)), 0, options.size() - 1)
	menu.custom_minimum_size = Vector2(360, 44)
	menu.item_selected.connect(func(index: int) -> void: Settings.set_value(setting, index))
	_line(parent, key).add_child(menu)


func _language(parent: Control) -> void:
	var menu := OptionButton.new()
	for code in Loc.LANGUAGES:
		menu.add_item(Loc.NAMES[code])
	menu.selected = maxi(0, Loc.LANGUAGES.find(str(Settings.get_value("language"))))
	menu.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	menu.custom_minimum_size = Vector2(360, 44)
	menu.item_selected.connect(func(index: int) -> void: Settings.set_value("language", Loc.LANGUAGES[index]))
	_line(parent, "SET_LANGUAGE").add_child(menu)
