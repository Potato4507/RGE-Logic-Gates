# RGE Logic Gates

I built seven working logic gates in Blackhawk Rescue Mission 5 using only native RGE triggers and NPCs. Each gate stores its inputs in bot whitelists. Pressing RUN moves sensors over stationary bots, and the trigger that fires sets the output display to red (0) or green (1). No scripts are required.

**Start with [NOT](NOT.txt).** It takes one bot and five trigger groups to see how a stored bit becomes a color on a display. Once that works, try [XOR](XOR.txt) to see how a second input selects the result.

**Building on your map** — Each file lists the parts, trigger groups and settings for one gate. Substitute your own UUIDs and cage coordinates. Use the listed dimensions and delays as starting values, then check that the sensors overlap and rearm reliably on your server.

## Pick a gate

Click a gate for its parts, cage layout, NPC placement, initial settings and trigger groups. **Green means 1. Red means 0.** The column headings give the inputs in A, B order.

| Gate | Green when | 00 | 01 | 10 | 11 |
| --- | --- | :---: | :---: | :---: | :---: |
| [AND](AND.txt) | Both inputs are on | 0 | 0 | 0 | 1 |
| [OR](OR.txt) | At least one is on | 0 | 1 | 1 | 1 |
| [XOR](XOR.txt) | Exactly one is on | 0 | 1 | 1 | 0 |
| [NAND](NAND.txt) | At least one is off | 1 | 1 | 1 | 0 |
| [NOR](NOR.txt) | Both are off | 1 | 0 | 0 | 0 |
| [XNOR](XNOR.txt) | The inputs match | 1 | 0 | 0 | 1 |

[NOT](NOT.txt) has one input. A = 0 gives green and A = 1 gives red.

| Build | Parts | Trigger groups | NPCs |
| --- | ---: | ---: | ---: |
| NOT | 11 | 5 | 1 |
| Each two-input gate | 22 | 11 | 2 |

## Build and test NOT

1. **Place the bot.** Use the floor and four walls in [NOT.txt](NOT.txt) to make an open cage. Keep `BOT_A` alive and stationary at its center. Record the center coordinates.
2. **Add the controls.** Make three E-interaction buttons named `SET_A0`, `SET_A1` and `RUN`. Add the output display `Y` and set it to green.
3. **Set up the sensors.** Park two non-solid 8 × 8 × 8 sensors away from NPC paths. Exclude players from both. Enable Bots on `A0` only. This stores zero.
4. **Wire the five groups.** Follow groups 0001–0005 in the file. Each SET button enables Bots on its matching sensor and disables Bots on the other. RUN moves both sensors onto the bot. Only the enabled sensor should fire. Have `A0` turn Y green and `A1` turn it red.
5. **Configure cleanup.** RUN parks both sensors after 2 seconds and rearms after 4 seconds. Each sensor rearms 3 seconds after overlap. Preserve the whitelist settings through rearming.

### First test

Press E on `SET_A1`. **Y should stay green** because SET only changes the stored input. Press E on `RUN` and watch Y turn red. Leave the input alone during the read.

Once RUN and the sensors have rearmed, press RUN again. Y should stay red. Then set A to 0 and run again after rearming. Y should turn green. Starting with A = 1 makes a failed first read easy to spot because the display starts green.

## How two inputs work

Every two-input gate uses the same selection process. The four final trigger groups determine which truth table it implements.

Take [XOR](XOR.txt) with **A = 1 and B = 0**.

1. `SET_A1` enables `A1` and disables `A0`.
2. `SET_B0` enables `B00` and `B10`. It disables `B01` and `B11`. The first digit identifies the A branch and the second stores B.
3. RUN moves both A sensors onto `BOT_A`. Only `A1` fires, so only `B10` and `B11` move onto `BOT_B`.
4. Of that pair, only `B10` accepts bots. It writes green to Y because the inputs differ.

Now change B to 1 and run again after rearming. The same A branch moves the same pair, but this time `B11` fires and writes red.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Y never changes | Try an input that should flip the current color. Check that RUN moves the sensors to the actual cage center and that the bot is alive. |
| Two groups write conflicting colors | Allow Bots on exactly one A sensor and one B sensor per branch. Keep cage centers at least 12 studs apart. |
| The first read works and the next fails | Check that RUN parks every sensor, including the B sensors. Allow the last sensor to rearm before reading again. |
| A second gate changes the first | Give each copy a unique prefix and update every linked reference. The files reuse standalone names and UUID placeholders. |

When reporting a problem, include the gate, the buttons pressed in order, the expected and observed colors, and the last trigger group that fired.
