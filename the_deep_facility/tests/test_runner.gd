extends Node
## Runs every suite, prints a report and quits with 0 only if everything passed.
##     godot --headless --path . res://tests/test_runner.tscn
## Add "-- --only=movement" to run a single suite.

const TestCase := preload("res://tests/test_case.gd")
const SUITES := [
	"res://tests/test_project.gd",
	"res://tests/test_rules.gd",
	"res://tests/test_movement.gd",
	"res://tests/test_interactions.gd",
	"res://tests/test_input.gd",
	"res://tests/test_save.gd",
	"res://tests/test_ui.gd",
	"res://tests/test_playthrough.gd",
]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	_use_test_files()
	get_tree().root.size = Vector2i(1280, 720)
	await get_tree().process_frame
	var only := ""
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--only="):
			only = argument.trim_prefix("--only=")
	var failures: Array[String] = []
	var tests := 0
	var checks := 0
	for path: String in SUITES:
		if only != "" and not path.contains(only):
			continue
		var script: GDScript = load(path)
		if script == null or not script.can_instantiate():
			failures.append(path + ": the suite does not compile")
			continue
		var suite: TestCase = script.new()
		suite.tree = get_tree()
		suite.host = self
		print("== ", path.get_file())
		for method in suite.get_method_list():
			var method_name: String = method["name"]
			if not method_name.begins_with("test_"):
				continue
			tests += 1
			suite.current = "%s.%s" % [path.get_file().get_basename(), method_name]
			print("   ", method_name)
			await suite.call(method_name)
			if not suite.finished.has(suite.current):
				suite.failures.append(suite.current + ": did not run to the end (see the errors above)")
			suite.cleanup()
			await get_tree().process_frame
			await get_tree().process_frame
		failures.append_array(suite.failures)
		checks += suite.checks
	for line in failures:
		print("FAIL ", line)
	print("%d tests, %d checks, %d failures" % [tests, checks, failures.size()])
	var passed := failures.is_empty() and tests > 0
	if passed:
		print("ALL TESTS PASSED")
	get_tree().quit(0 if passed else 1)


## The player's own saves and settings stay untouched.
func _use_test_files() -> void:
	SaveSystem.folder = "user://test_saves"
	Settings.path = "user://test_settings.cfg"
	if FileAccess.file_exists(Settings.path):
		DirAccess.remove_absolute(Settings.path)
