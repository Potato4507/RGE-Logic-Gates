# RGE Logic Gates

63 standalone builds for **Blackhawk Rescue Mission 5**. The collection covers Boolean gates, signal routing, binary arithmetic and code conversion using native RGE triggers and NPCs. No scripts are required.

Each file contains the complete build, including parts, NPC placement, initial settings, trigger groups and a truth table. Choose any build independently.

## RGE macro

The optional Windows macro submits setup commands and fills in executable rows for existing trigger groups. It reads plain-text command files. The gates run on their own once installed.

[Get the macro and see setup instructions, file formats and hotkeys](macro/)

## Build directory

| Family | Builds |
| --- | --- |
| One input | [BUFFER](builds/logic1/BUFFER.txt) · [NOT](builds/logic1/NOT.txt) |
| Two inputs | [All 16 Boolean functions](#two-input-truth-table) |
| Three inputs | [AND3](builds/logic3/AND3.txt) · [OR3](builds/logic3/OR3.txt) · [NAND3](builds/logic3/NAND3.txt) · [NOR3](builds/logic3/NOR3.txt) · [XOR3](builds/logic3/XOR3.txt) · [XNOR3](builds/logic3/XNOR3.txt) · [MAJORITY3](builds/logic3/MAJORITY3.txt) · [MINORITY3](builds/logic3/MINORITY3.txt) · [ALL EQUAL3](builds/logic3/ALL_EQUAL3.txt) · [MIXED3](builds/logic3/MIXED3.txt) · [EXACTLY 1 OF 3](builds/logic3/EXACTLY_1_OF_3.txt) · [EXACTLY 2 OF 3](builds/logic3/EXACTLY_2_OF_3.txt) |
| Four inputs | [AND4](builds/logic4/AND4.txt) · [OR4](builds/logic4/OR4.txt) · [NAND4](builds/logic4/NAND4.txt) · [NOR4](builds/logic4/NOR4.txt) · [XOR4](builds/logic4/XOR4.txt) · [XNOR4](builds/logic4/XNOR4.txt) · [MAJORITY4](builds/logic4/MAJORITY4.txt) · [MINORITY4](builds/logic4/MINORITY4.txt) · [ALL EQUAL4](builds/logic4/ALL_EQUAL4.txt) · [MIXED4](builds/logic4/MIXED4.txt) · [EXACTLY 1 OF 4](builds/logic4/EXACTLY_1_OF_4.txt) · [EXACTLY 2 OF 4](builds/logic4/EXACTLY_2_OF_4.txt) · [EXACTLY 3 OF 4](builds/logic4/EXACTLY_3_OF_4.txt) |
| Routing and conversion | [MUX 2 TO 1](builds/routing/MUX_2_TO_1.txt) · [DEMUX 1 TO 2](builds/routing/DEMUX_1_TO_2.txt) · [DECODER 2 TO 4](builds/routing/DECODER_2_TO_4.txt) · [DECODER 3 TO 8](builds/routing/DECODER_3_TO_8.txt) · [PRIORITY ENCODER](builds/routing/PRIORITY_ENCODER.txt) · [BINARY TO GRAY](builds/routing/BINARY_TO_GRAY.txt) · [GRAY TO BINARY](builds/routing/GRAY_TO_BINARY.txt) |
| Arithmetic and comparison | [HALF ADDER](builds/arithmetic/HALF_ADDER.txt) · [HALF SUBTRACTOR](builds/arithmetic/HALF_SUBTRACTOR.txt) · [FULL ADDER](builds/arithmetic/FULL_ADDER.txt) · [FULL SUBTRACTOR](builds/arithmetic/FULL_SUBTRACTOR.txt) · [COMPARE 1 BIT](builds/arithmetic/COMPARE_1_BIT.txt) · [COMPARE 2 BIT](builds/arithmetic/COMPARE_2_BIT.txt) · [ADD 2 BIT](builds/arithmetic/ADD_2_BIT.txt) · [MULTIPLY 2 BIT](builds/arithmetic/MULTIPLY_2_BIT.txt) · [POPCOUNT 4](builds/arithmetic/POPCOUNT_4.txt) |
| Compound gates | [AOI21](builds/compound/AOI21.txt) · [OAI21](builds/compound/OAI21.txt) · [AOI22](builds/compound/AOI22.txt) · [OAI22](builds/compound/OAI22.txt) |
| Custom logic | [All 256 three-input output patterns](LUT3.md) |

## How it works

**SET stores a bit. RUN reads it.** Each SET button changes which sensors accept bots. The input stays stored until another SET button changes it. The displays hold the last result between reads.

RUN moves the first sensor pair over a stationary NPC. The enabled sensor selects the next pair. Each stage adds one bit to the path, so the final sensor name records the complete input. For example, `C101` means A = 1, B = 0 and C = 1. That group writes every output for the row. Green represents 1 and red represents 0.

## Reading a build file

- **Inputs and outputs** give the signal order. Read multi-bit results left to right in the order printed above the truth table.
- **Parts and cages** use studs. Replace UUID placeholders with your map's references. Prefix names when combining copies.
- **Initial state and trigger groups** define the whitelists, destinations and delays. Keep inputs stable during a read and let the sensors park and rearm before the next one.

The 45 builds in [builds](builds/) were checked offline against their truth tables across 500 input combinations. Their placement and timing have yet to be verified in game.

## Two-input truth table

Columns show A followed by B. Each gate name links to the complete build.

| Gate | Green when | 00 | 01 | 10 | 11 |
| --- | --- | :---: | :---: | :---: | :---: |
| [AND](builds/logic2/AND.txt) | Both inputs are on | 0 | 0 | 0 | 1 |
| [OR](builds/logic2/OR.txt) | At least one is on | 0 | 1 | 1 | 1 |
| [XOR](builds/logic2/XOR.txt) | Exactly one is on | 0 | 1 | 1 | 0 |
| [NAND](builds/logic2/NAND.txt) | At least one is off | 1 | 1 | 1 | 0 |
| [NOR](builds/logic2/NOR.txt) | Both are off | 1 | 0 | 0 | 0 |
| [XNOR](builds/logic2/XNOR.txt) | The inputs match | 1 | 0 | 0 | 1 |
| [A AND NOT B](builds/logic2/A_AND_NOT_B.txt) | Only A is on | 0 | 0 | 1 | 0 |
| [A IMPLIES B](builds/logic2/A_IMPLIES_B.txt) | A is off or B is on | 1 | 1 | 0 | 1 |
| [B IMPLIES A](builds/logic2/B_IMPLIES_A.txt) | B is off or A is on | 1 | 0 | 1 | 1 |
| [FALSE](builds/logic2/FALSE.txt) | Never | 0 | 0 | 0 | 0 |
| [NOT A](builds/logic2/NOT_A.txt) | A is off | 1 | 1 | 0 | 0 |
| [NOT A AND B](builds/logic2/NOT_A_AND_B.txt) | Only B is on | 0 | 1 | 0 | 0 |
| [NOT B](builds/logic2/NOT_B.txt) | B is off | 1 | 0 | 1 | 0 |
| [PASS A](builds/logic2/PASS_A.txt) | A is on | 0 | 0 | 1 | 1 |
| [PASS B](builds/logic2/PASS_B.txt) | B is on | 0 | 1 | 0 | 1 |
| [TRUE](builds/logic2/TRUE.txt) | Always | 1 | 1 | 1 | 1 |
