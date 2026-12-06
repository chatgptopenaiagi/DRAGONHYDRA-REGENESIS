extends SceneTree
func _initialize():
    var src=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.READ)
    if src==null:
        quit(2)
        return
    src.get_line()
    var total=0.0
    var rows=0
    var layout=VBoxContainer.new()
    root.add_child(layout)
    while not src.eof_reached():
        var line=src.get_line().strip_edges()
        if line.is_empty():continue
        var f=line.split(",")
        if f.size()!=2:
            quit(2)
            return
        var p=f[0].to_float()
        var y=f[1].to_int()
        var bar=ProgressBar.new()
        bar.max_value=1;bar.step=0.001;bar.value=p;layout.add_child(bar)
        total+=pow(bar.value-y,2);rows+=1
    if rows!=8 or abs(total/rows-0.2)>0.0000000001:
        quit(3)
        return
    print("FUSION_GODOT rows=8 brier=0.2")
    quit(0)
