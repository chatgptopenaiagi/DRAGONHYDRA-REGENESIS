extends SceneTree
var forecast: HSlider
var rate: HSlider
var output: Label
var excess: ProgressBar

func slider(box: VBoxContainer, title: String, initial: float) -> HSlider:
    var label = Label.new()
    label.text = title
    box.add_child(label)
    var s = HSlider.new()
    s.min_value = 0.0
    s.max_value = 1.0
    s.step = 0.001
    s.value = initial
    s.custom_minimum_size = Vector2(560, 36)
    box.add_child(s)
    return s

func refresh(_value: float = 0.0):
    var p = forecast.value
    var q = rate.value
    var loss = q*(1-p)*(1-p)+(1-q)*p*p
    excess.value = (p-q)*(p-q)
    output.text = "Forecast %.3f       Event rate %.3f\nExpected Brier loss %.5f       Excess loss %.5f" % [p,q,loss,excess.value]

func _initialize():
    root.title = "REGENESIS | Synthetic probability and calibration"
    root.size = Vector2i(700,390)
    var box = VBoxContainer.new()
    box.position = Vector2(35,28)
    root.add_child(box)
    var heading = Label.new()
    heading.text = "Expected loss on a synthetic Bernoulli event"
    heading.add_theme_font_size_override("font_size",24)
    box.add_child(heading)
    forecast = slider(box,"Forecast probability",0.7)
    rate = slider(box,"Event rate",0.5)
    excess = ProgressBar.new()
    excess.max_value = 1.0
    excess.step = 0.000001
    excess.show_percentage = false
    output = Label.new()
    box.add_child(output)
    box.add_child(excess)
    forecast.value_changed.connect(refresh)
    rate.value_changed.connect(refresh)
    refresh()
    if "--smoke" in OS.get_cmdline_user_args():
        forecast.value = 0.875
        rate.value = 0.375
        refresh()
        if abs(excess.value-0.25)>0.0000001 or not output.text.contains("0.25000"):
            quit(2)
        else:
            print("FUSION_INTERACTION excess=0.25")
            quit(0)
