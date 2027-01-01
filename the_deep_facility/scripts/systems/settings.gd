extends Node
## Player preferences, stored in user://settings.cfg and applied as they change.

signal changed(key: String)

const PATH := "user://settings.cfg"
const DEFAULTS := {
	"master": 0.9, "music": 0.75, "sfx": 0.9, "ambience": 0.8, "voice": 0.85,
	"captions": true, "subtitle_size": 1, "subtitle_bg": 0.7,
	"language": "en",
	"fullscreen": false, "resolution": 0, "vsync": true, "quality": 2,
	"touch_scale": 1.0, "touch_opacity": 0.65, "vibration": true,
}
const RESOLUTIONS := [Vector2i(1280, 720), Vector2i(1600, 900), Vector2i(1920, 1080), Vector2i(2560, 1440)]
## Room a window needs above it for its title bar.
const TITLE_BAR := 40

var values: Dictionary = {}
var endings_seen: Array = []
var is_mobile := false
var path := PATH


func _ready() -> void:
	# F11 has to work while the game is paused.
	process_mode = Node.PROCESS_MODE_ALWAYS
	is_mobile = OS.has_feature("mobile")
	values = DEFAULTS.duplicate()
	if is_mobile:
		values["quality"] = 1
		values["fullscreen"] = true
	# Start in Persian on a Persian device; the settings menu can change it.
	if OS.get_locale_language() == "fa":
		values["language"] = "fa"
	load_file()
	apply_display()


func get_value(key: String) -> Variant:
	return values.get(key, DEFAULTS.get(key))


func set_value(key: String, value: Variant) -> void:
	if values.get(key) == value:
		return
	values[key] = value
	if key == "fullscreen" or key == "resolution":
		apply_display()
	elif key == "vsync":
		apply_vsync()
	changed.emit(key)
	save_file()


func record_ending(ending_id: String) -> void:
	if not endings_seen.has(ending_id):
		endings_seen.append(ending_id)
		save_file()


func load_file() -> void:
	var config := ConfigFile.new()
	if config.load(path) != OK:
		return
	for key in DEFAULTS:
		if config.has_section_key("settings", key):
			var stored: Variant = config.get_value("settings", key)
			if typeof(stored) == typeof(DEFAULTS[key]):
				values[key] = stored
	endings_seen = config.get_value("progress", "endings", [])


func save_file() -> void:
	var config := ConfigFile.new()
	for key in values:
		config.set_value("settings", key, values[key])
	config.set_value("progress", "endings", endings_seen)
	config.save(path)


## F11 or Alt+Enter switches between a window and the full screen.
func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if is_mobile or key == null or not key.pressed or key.echo:
		return
	var enter := key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER
	if key.keycode == KEY_F11 or (enter and key.alt_pressed):
		get_viewport().set_input_as_handled()
		set_value("fullscreen", not get_value("fullscreen"))


func apply_vsync() -> void:
	if is_mobile or DisplayServer.get_name() == "headless":
		return
	var vsync := DisplayServer.VSYNC_ENABLED if get_value("vsync") else DisplayServer.VSYNC_DISABLED
	DisplayServer.window_set_vsync_mode(vsync)


func apply_display() -> void:
	if is_mobile or DisplayServer.get_name() == "headless":
		return
	apply_vsync()
	if get_value("fullscreen"):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		return
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	var index := clampi(int(get_value("resolution")), 0, RESOLUTIONS.size() - 1)
	var wanted: Vector2i = RESOLUTIONS[index]
	# The part of the screen the taskbar leaves free.
	var area := DisplayServer.screen_get_usable_rect()
	if area.size.x <= 0 or area.size.y <= 0:
		DisplayServer.window_set_size(wanted)
		return
	wanted = fitted_size(wanted, area.size)
	DisplayServer.window_set_size(wanted)
	DisplayServer.window_set_position(area.position + (area.size - wanted + Vector2i(0, TITLE_BAR)) / 2)


## The largest window of the same shape that fits the screen with its title bar.
static func fitted_size(wanted: Vector2i, area: Vector2i) -> Vector2i:
	var room := area - Vector2i(16, TITLE_BAR + 8)
	var fit := minf(float(room.x) / wanted.x, float(room.y) / wanted.y)
	if fit >= 1.0:
		return wanted
	return Vector2i((Vector2(wanted) * fit).floor())
