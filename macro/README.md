# RGE macro

The command runner submits setup commands to the RGE command bar. The trigger loader writes executable rows into existing trigger groups. Once installed, the triggers run inside RGE without Python.

**Windows only.** The macro controls your mouse, keyboard and clipboard. Use it in a world you can edit, save a backup first and inspect every command. The trigger loader uses a new Tesseract reader that hasn't been tested in a live Roblox session yet.

## Installation

Download the repo from **Code → Download ZIP**, extract it and open a terminal in the `macro` folder. Use 64-bit Python 3.11 with Tkinter. For the trigger editor, install Tesseract 5 with English in `C:\Program Files\Tesseract-OCR` or put tesseract.exe on PATH.

```powershell
py -m pip install -r requirements.txt
```

## File formats

Save both files as UTF-8 plain text. Blank lines are fine. Leave out comments, Markdown fences and descriptions. The filenames below are optional.

**setup.txt** stores one command per line in execution order. The runner submits every nonblank line.

**triggers.txt** stores one section per existing trigger group. Replace the placeholders below with your own values.

```text
=== <group number> | <group name> | <row count> commands ===
<group number>.<row number> | <RGE command>
```

- Give each group a unique name using letters, digits and underscores. Avoid names that look alike on screen, especially O/0 and I/1/L.
- Repeat the header’s group number on each row. Start at row 01 in each group and number consecutively. The header count must match the number of rows.
- Only the command after the row separator goes into the executable field. The macro passes `%Name` references through unchanged. Make sure each referenced object exists.
- Keep [build guides](../builds/), CSV inventories and UUID placeholders out of both files.

## Check your files

Run these commands from the macro folder, replacing the filenames with your paths. The checker validates file structure offline. It cannot verify RGE syntax or world objects.

```powershell
py formats.py setup setup.txt
py formats.py triggers triggers.txt
```

## Run the macro

Open one Roblox window. Run one tool at a time and select your file with **Choose TXT**.

**Command bar** — Run `py command_runner.py`. Focus Roblox, hover over the command input and press **F6** to save its position. Press **F7** to start. Check the result in RGE. The runner logs submissions but cannot confirm acceptance.

**Trigger editor** — Run `py trigger_loader.py`. Use fullscreen 1920×1080 on the primary monitor with the default English layout, Properties and World visible. Focus Roblox. If the first group already has a first row, press **F10** to compare it with the file without making a replacement. Check any mismatch before continuing.

Press **F9** to start. The loader skips matching rows, adds missing rows and can overwrite different rows at the same position. It reads changed text back after saving. Extra rows beyond the file stay in place.

| Action | Command bar | Trigger editor |
| --- | --- | --- |
| Start, pause or resume | F7 | F9 |
| Stop | Esc | Esc |
| Check location or text | F6 calibrates | F10 reads an existing first row |

Keep Roblox focused while running. Stopping leaves completed edits in place. Check the last submission before retrying setup, especially for commands that create objects. For triggers, inspect the log and reopen the file to recheck from the beginning. Logs and screenshots in `command-runs/` and `trigger-runs/` can contain private world details. Keep them local.
