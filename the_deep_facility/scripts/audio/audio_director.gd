extends Node
## Owns the audio buses, music and ambience crossfades, and one-shot sounds.

const ROOT := "res://assets/audio/"
const BUSES := {"Music": "music", "SFX": "sfx", "Ambience": "ambience", "Voice": "voice"}
const LOOPING_MUSIC := ["menu", "tension", "chase", "deep_theme"]
const POOL_SIZE := 12
const SILENT := -60.0

var current_music := ""
var current_ambience := ""

var _music: Array[AudioStreamPlayer] = []
var _ambience: Array[AudioStreamPlayer] = []
var _pool: Array[AudioStreamPlayer] = []
var _ui: AudioStreamPlayer
var _voice: AudioStreamPlayer
var _heart: AudioStreamPlayer
var _loop: AudioStreamPlayer
var _cache: Dictionary = {}
var _fades: Dictionary = {}
var _next := 0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rng.randomize()
	for bus_name in BUSES:
		if AudioServer.get_bus_index(bus_name) == -1:
			AudioServer.add_bus()
			var index := AudioServer.bus_count - 1
			AudioServer.set_bus_name(index, bus_name)
			AudioServer.set_bus_send(index, "Master")
	for i in 2:
		_music.append(_make_player("Music", true))
		_ambience.append(_make_player("Ambience", true))
	for i in POOL_SIZE:
		_pool.append(_make_player("SFX", false))
	_ui = _make_player("SFX", true)
	_voice = _make_player("Voice", true)
	_heart = _make_player("SFX", false)
	_loop = _make_player("SFX", false)
	Settings.changed.connect(_on_setting_changed)
	apply_volumes()


func _make_player(bus_name: String, keep_playing: bool) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.bus = bus_name
	player.process_mode = Node.PROCESS_MODE_ALWAYS if keep_playing else Node.PROCESS_MODE_PAUSABLE
	add_child(player)
	return player


func apply_volumes() -> void:
	_set_bus("Master", float(Settings.get_value("master")))
	for bus_name in BUSES:
		_set_bus(bus_name, float(Settings.get_value(BUSES[bus_name])))


func _set_bus(bus_name: String, linear: float) -> void:
	var index := AudioServer.get_bus_index(bus_name)
	if index == -1:
		return
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(linear, 0.0001)))
	AudioServer.set_bus_mute(index, linear <= 0.001)


func _on_setting_changed(key: String) -> void:
	if key == "master" or BUSES.values().has(key):
		apply_volumes()


func stream(rel_path: String, looping := false) -> AudioStream:
	if not _cache.has(rel_path):
		var full_path := ROOT + rel_path + ".ogg"
		if not ResourceLoader.exists(full_path):
			push_warning("Missing audio: " + full_path)
			return null
		var loaded: AudioStream = load(full_path)
		if loaded is AudioStreamOggVorbis:
			loaded.loop = looping
		_cache[rel_path] = loaded
	return _cache[rel_path]


func play_music(track: String, fade := 1.6) -> void:
	if track == current_music:
		return
	current_music = track
	var wanted: AudioStream = null
	if track != "":
		wanted = stream("music/" + track, LOOPING_MUSIC.has(track))
	_crossfade(_music, wanted, fade, 0.0)


func play_ambience(track: String, fade := 2.0) -> void:
	if track == current_ambience:
		return
	current_ambience = track
	var wanted: AudioStream = null
	if track != "":
		wanted = stream("ambience/" + track, true)
	_crossfade(_ambience, wanted, fade, -4.0)


func _crossfade(pair: Array[AudioStreamPlayer], wanted: AudioStream, fade: float, volume: float) -> void:
	var old: AudioStreamPlayer = pair[0]
	var fresh: AudioStreamPlayer = pair[1]
	pair[0] = fresh
	pair[1] = old
	_stop_fade(old)
	_stop_fade(fresh)
	if old.playing:
		var out := create_tween()
		out.tween_property(old, "volume_db", SILENT, fade)
		out.tween_callback(old.stop)
		_fades[old] = out
	if wanted != null:
		fresh.stream = wanted
		fresh.volume_db = SILENT
		fresh.play()
		var into := create_tween()
		into.tween_property(fresh, "volume_db", volume, fade)
		_fades[fresh] = into
	else:
		fresh.stop()


func _stop_fade(player: AudioStreamPlayer) -> void:
	if _fades.has(player):
		var running: Tween = _fades[player]
		running.kill()
		_fades.erase(player)


func sfx(sound: String, volume := 0.0, pitch := 1.0) -> void:
	var wanted := stream("sfx/" + sound)
	if wanted == null:
		return
	var player: AudioStreamPlayer = _pool[_next]
	for i in POOL_SIZE:
		var candidate: AudioStreamPlayer = _pool[(_next + i) % POOL_SIZE]
		if not candidate.playing:
			player = candidate
			break
	_next = (_next + 1) % POOL_SIZE
	player.stream = wanted
	player.volume_db = volume
	player.pitch_scale = pitch
	player.play()


func sfx_variant(prefix: String, count: int, volume := 0.0) -> void:
	sfx("%s_%d" % [prefix, _rng.randi_range(1, count)], volume, _rng.randf_range(0.94, 1.06))


func ui(sound: String) -> void:
	var wanted := stream("sfx/" + sound)
	if wanted != null:
		_ui.stream = wanted
		_ui.play()


func voice(speaker: String) -> void:
	var wanted := stream("voice/%s_%d" % [speaker, _rng.randi_range(1, 3)])
	if wanted != null:
		_voice.stream = wanted
		_voice.play()


func stop_voice() -> void:
	_voice.stop()


## A looping effect such as static or a generator; "" stops it.
func effect_loop(sound: String, volume := -6.0) -> void:
	if sound == "":
		_loop.stop()
		return
	var wanted := stream("sfx/" + sound, true)
	if wanted != null:
		_loop.stream = wanted
		_loop.volume_db = volume
		_loop.play()


func heartbeat(intensity: float) -> void:
	if intensity <= 0.05:
		_heart.stop()
		return
	var wanted := stream("sfx/heartbeat")
	if wanted == null:
		return
	_heart.volume_db = lerpf(-18.0, -2.0, clampf(intensity, 0.0, 1.0))
	if not _heart.playing:
		_heart.stream = wanted
		_heart.pitch_scale = lerpf(0.9, 1.35, clampf(intensity, 0.0, 1.0))
		_heart.play()


func stop_effects() -> void:
	for player in _pool:
		player.stop()
	_heart.stop()
	_loop.stop()
	_voice.stop()
