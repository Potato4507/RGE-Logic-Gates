# RGE macro

I split the import into two passes. Setup commands run once in the command bar. Executables go into the trigger editor so they run when someone activates that group. Putting the same color command in each file gives you two different results. Setup changes the light now. An executable changes it when you press a button.

**Windows only.** The macro controls your mouse, keyboard and clipboard. Use it in a world you can edit, save a backup first and inspect every command. The trigger loader uses a new Tesseract reader that hasn't been tested in a live Roblox session yet.

## Try it with one light

Download the repo from **Code → Download ZIP**, extract it and open a terminal in the `macro` folder. Use 64-bit Python 3.11 with Tkinter. For the trigger editor, install Tesseract 5 with English in `C:\Program Files\Tesseract-OCR` or put tesseract.exe on PATH.

```powershell
py -m pip install -r requirements.txt
py formats.py setup examples/setup.txt
py formats.py triggers examples/triggers.txt
```

You should see one setup command and two groups with two rows total. The checks run offline with Python alone. They check file structure only. RGE still has to recognize your commands and names.

1. Open one Roblox window. In RGE, create a visible part named **Y** and two interaction buttons with trigger groups **ON** and **OFF**. Use unique names. The macro expects those objects to exist.
2. Run `py command_runner.py examples/setup.txt`. Focus Roblox, hover over the command input and press **F6** to save its position. Press **F7**. Check that Y turns red. The runner records submissions and cannot confirm the game accepted them.
3. Close the runner. In ON, manually enter `color 1 %Y 0 255 0` as executable row 1. This gives the reader a known value to check.
4. Run `py trigger_loader.py examples/triggers.txt`. Use fullscreen 1920×1080 on the primary monitor with the default English editor layout, Properties and World visible. Focus Roblox and press **F10**. It reads the first row without pasting a replacement. If it fails, stop and check the panel layout, spelling and existing text.
5. After a successful read, press **F9**. The loader skips matching rows, adds missing rows and can overwrite different rows at the same position. It reads changed text back after saving. Extra rows beyond the file stay in place. Test ON for green and OFF for red before saving.

| Action | Command bar | Trigger editor |
| --- | --- | --- |
| Start, pause or resume | F7 | F9 |
| Stop | Esc | Esc |
| Check location or text | F6 calibrates | F10 reads an existing first row |

Keep Roblox focused while running. Stopping leaves completed edits in place. Check the last submission before retrying setup, especially for commands that create objects. For triggers, inspect the log and reopen the file to recheck from the beginning. Logs and screenshots in `command-runs/` and `trigger-runs/` can contain private world details. Keep them local.

## Make your own files

Save as UTF-8 plain text. Blank lines are fine. Leave out notes and Markdown fences.

**[setup.txt](examples/setup.txt)** takes one command per line in execution order. Every nonblank command gets submitted.

```text
color 1 %Y 220 40 40
```

**[triggers.txt](examples/triggers.txt)** uses a header for each existing trigger group. Here one button changes two parts. Create Y and Z before using this variation.

```text
=== 0001 | ON | 2 commands ===
0001.01 | color 1 %Y 0 255 0
0001.02 | color 1 %Z 220 40 40
```

- ON is the group name. Use letters, digits and underscores. Avoid names that look alike on screen, especially O/0 and I/1/L.
- 0001 links each row to its header. Restart row numbers at 01 for each group. The count must match. Use a new header for each distinct group.
- Only the text after the row separator goes into the executable field. %Y refers to the part named Y. The macro passes that reference through unchanged.
- The [build guides](../builds/) describe parts, NPCs, inputs and wiring. UUID_001 is a placeholder. Never paste a full guide, CSV inventory or placeholder into the runner. Create the objects first, then write the commands with your actual references.

For your own files, replace the example paths above or launch either script without a path and use **Choose TXT**.
