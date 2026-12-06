extends SceneTree

var fixtures: Array
var picker := OptionButton.new()
var instrument := OptionButton.new()
var lanes: Array[ProgressBar] = []
var status := Label.new()

func _initialize() -> void:
    call_deferred("start")

func start() -> void:
    var args := OS.get_cmdline_user_args()
    if args.size() < 1:
        quit(2)
        return
    var data = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    if not data is Dictionary or data.get("study") != "DHR-PFO-001":
        quit(2)
        return
    fixtures = data.forecasts
    if fixtures.is_empty():
        quit(2)
        return
    var layout := VBoxContainer.new()
    root.add_child(layout)
    layout.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 16)
    layout.add_child(picker)
    layout.add_child(instrument)
    for f in fixtures:
        picker.add_item(" – ".join(f.names))
    for k in ["ensemble","frequency","elo","davidson","static_poisson","dynamic_poisson","dynamic_dc","bayes_team","monte_carlo","uniform"]:
        instrument.add_item(k)
    for k in ["Home","Draw","Away"]:
        var label := Label.new()
        label.text = k
        layout.add_child(label)
        var bar := ProgressBar.new()
        bar.max_value = 1.0
        bar.step = 0.000001
        layout.add_child(bar)
        lanes.append(bar)
    layout.add_child(status)
    picker.item_selected.connect(refresh)
    instrument.item_selected.connect(refresh)
    refresh(0)
    if "--check" in args:
        var cells := 0
        for i in range(fixtures.size()):
            picker.select(i)
            for m in range(instrument.item_count):
                instrument.select(m)
                refresh(0)
                var p: Dictionary = fixtures[i].models[instrument.get_item_text(m)].p
                for n in range(3):
                    var k: String = ["Home","Draw","Away"][n]
                    if abs(lanes[n].value - float(p[k])) > 0.000002:
                        quit(3)
                        return
                    cells += 1
        print("PFO verified displayed cells=", cells)
        quit(0)

func refresh(_index: int) -> void:
    var f: Dictionary = fixtures[picker.selected]
    var m: Dictionary = f.models[instrument.get_item_text(instrument.selected)]
    for i in range(3):
        lanes[i].value = m.p[["Home","Draw","Away"][i]]
    status.text = "%s   •   %s UTC\n%s\nData from OpenLigaDB (www.openligadb.de), ODbL 1.0" % [m.decision, f.generated_utc, f.receipt]
