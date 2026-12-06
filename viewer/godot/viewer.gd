extends Control

const EXPECTED_SHA := "7abe37769efd2e32c311af84bbf93ac5eb3e280e16590456653b7fd471a652d4"
const OUTCOMES := ["Home", "Draw", "Away"]
const MODELS := ["elo", "poisson", "ensemble"]
var rows: Array
var picker := OptionButton.new()
var detail := Label.new()
var result := Label.new()
var reveal := CheckButton.new()
var grid := GridContainer.new()
var cells: Dictionary = {}

func label_for(value: String, size: int) -> Label:
	var item := Label.new()
	item.text = value
	item.add_theme_font_size_override("font_size", size)
	return item

func _ready() -> void:
	var path := ProjectSettings.globalize_path("res://").path_join("../../research/bundesliga/v1/observatory.json").simplify_path()
	var probe := "--verify" in OS.get_cmdline_user_args()
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--view="):
			path = argument.trim_prefix("--view=")
	if FileAccess.get_sha256(path) != EXPECTED_SHA:
		fail("Frozen Observatory JSON hash mismatch")
		return
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary or int(parsed.get("schema", 0)) != 1:
		fail("Unsupported receipt schema")
		return
	rows = parsed["forecasts"]
	if rows.is_empty():
		fail("No fixture receipts")
		return
	var margin := MarginContainer.new()
	add_child(margin)
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["top", "bottom", "left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 32)
	var body := VBoxContainer.new()
	margin.add_child(body)
	body.add_theme_constant_override("separation", 14)
	body.add_child(label_for("Bundesliga disagreement observatory", 30))
	body.add_child(label_for("2018–19 Bundesliga  ·  Retrospective next-day clock", 17))
	body.add_child(picker)
	for row in rows:
		picker.add_item("%s   %s  /  %s" % [row["cutoff"], row["home"], row["away"]])
	picker.item_selected.connect(select_fixture)
	body.add_child(detail)
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 24)
	grid.add_theme_constant_override("v_separation", 10)
	body.add_child(grid)
	for column in ["Outcome", "Elo", "Poisson", "Ensemble"]:
		grid.add_child(label_for(column, 17))
	for outcome in OUTCOMES:
		grid.add_child(label_for(outcome, 19))
		for model in MODELS:
			var value := label_for("", 19)
			value.custom_minimum_size.x = 95
			grid.add_child(value)
			cells[outcome + "/" + model] = value
	body.add_child(HSeparator.new())
	reveal.text = "Show final score"
	body.add_child(reveal)
	body.add_child(result)
	reveal.toggled.connect(func(_value: bool): select_fixture(picker.selected))
	select_fixture(0)
	if probe:
		verify_view()

func select_fixture(index: int) -> void:
	var row: Dictionary = rows[index]
	detail.text = "%s  ·  disagreement %.3f  ·  %d prior scores" % [row["gate"], row["total_variation"], row["training_n"]]
	for outcome in OUTCOMES:
		for model in MODELS:
			cells[outcome + "/" + model].text = "%.2f%%" % (100.0 * float(row["probabilities"][model][outcome]))
	result.visible = reveal.button_pressed
	result.text = "Final score  %d – %d  ·  %s" % [row["ft"][0], row["ft"][1], row["truth"]]

func verify_view() -> void:
	var issued := 0
	var checked := 0
	for i in range(rows.size()):
		select_fixture(i)
		var row: Dictionary = rows[i]
		var keep := float(row["total_variation"]) <= 0.10
		if (row["gate"] == "ISSUED") != keep or result.visible:
			fail("Gate or hidden outcome mismatch")
			return
		if keep:
			issued += 1
		for model in MODELS:
			var total := 0.0
			for outcome in OUTCOMES:
				var p := float(row["probabilities"][model][outcome])
				total += p
				var display: Label = cells[outcome + "/" + model]
				if absf(float(display.text.trim_suffix("%")) - p*100.0) > 0.00501:
					fail("Outcome-associated display mismatch")
					return
				checked += 1
			if absf(total - 1.0) > 0.000001:
				fail("Probability normalization mismatch")
				return
	if rows.size() != 153 or issued != 96:
		fail("Cohort counts differ")
		return
	reveal.button_pressed = true
	if not result.visible:
		fail("Final score toggle failed")
		return
	print("VERIFIED fixtures=%d issued=%d withheld=%d display_cells=%d" % [rows.size(),issued,rows.size()-issued,checked])
	get_tree().quit(0)

func fail(message: String) -> void:
	add_child(label_for(message, 20))
	push_error(message)
	get_tree().quit(2)
