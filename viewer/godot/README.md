# Optional Godot receipt viewer

The viewer opens the frozen Bundesliga JSON by its SHA-256. Select a dated fixture to inspect the Elo, Poisson and ensemble percentages on fixed Home, Draw and Away rows. The display shows the gate decision and prior-history size. The final score is hidden until selected.

From the Regenesis project root:

~~~powershell
& 'C:\Python315\python.exe' -I -B -X utf8 viewer/godot/probe.py
~~~

The headless probe checks all 153 fixtures and all 1,377 probability display cells. It also checks gate membership and the score toggle. It uses a temporary copy of the viewer and an isolated runtime directory under the project.

To open the optional viewer manually:

~~~powershell
& 'C:\GODOT\Godot_v4.7.2-stable_win64.exe' --path .\viewer\godot
~~~

Python owns the forecasts and receipts. The Godot project reads only the frozen public experiment view. The headless check does not establish a rendered frame, GPU performance or export support. The original viewer probe used the locally identified Godot 4.7.2 executable. [Godot command-line documentation](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html)
