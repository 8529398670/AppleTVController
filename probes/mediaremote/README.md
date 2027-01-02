# Apple's side of MRP, read from macOS

These scripts ask Apple's `MediaRemote.framework` what messages it knows. They run on a Mac, only look at its own
frameworks, and send nothing to any device. What was learned from them is in "MRP messages pyatv never sends" in
[NOTES.md](../../NOTES.md).

Everything in `output/` came from **macOS 15.8.4 (24H326)** on an Intel Mac, 2027-01-01. The framework is private and
changes between versions, so run them again after an update and compare. `output/macos26/` is the same from **macOS 26.2
(25C56)** on an M1, 2027-01-02, for `names.m` and `commands.m`. It adds the commands 147 and 149 and the messages 78, 137 and 138.

## Running them

Xcode's command line tools are needed. From the top of the repo, for any of the scripts:

```bash
clang -w -framework Foundation probes/mediaremote/encode.m -o /tmp/encode && /tmp/encode
```

`names.m`, `commands.m` and `decode.m` also need `-fobjc-arc`.

| Script | Prints | Saved as |
|---|---|---|
| `names.m` | Message types with their numbers (`MSG`), the commands as sent (`ENUM`), and the fields of each message (`CLASS`). Saved through `sort -u` | `output/names.txt` |
| `commands.m` | Commands with the framework's own numbers. Many differ from the ones sent: use `ENUM` in `names.txt` for those | `output/commands.txt` |
| `methods.m` | The methods of the classes given as arguments | `output/methods.txt` |
| `encode.m` | The bytes of the promising messages. `UID` and `MODE` stand in for real values, and the identifiers are new each time | `output/encode.txt` |
| `listening_modes.m` | The names of the AirPods listening modes. `(none)` means that there is no such name | `output/listening_modes.txt` |
| `decode.m` | The `HEX` lines of a capture with Apple's names | not saved |
| `constants.m` | A disassembly with its text constants and method names filled in, for any framework. See below | not saved |

`output/methods.txt` is for the classes whose names follow `==` in it.

`decode.m` reads what `probes/raw_dump.py` and `probes/mrp_ask.py` write:

```bash
/tmp/decode < captures/with_airpods.txt
```

Its output is not kept here, as it has device IDs and what was playing.

`constants.m` needs `-fobjc-arc`, and takes the framework, one of its classes, a method of that class, and the address of that
method's first instruction in the disassembly:

```bash
F=/System/Library/PrivateFrameworks/Rapport.framework/Rapport
dyld_info -disassemble $F > /tmp/rapport.txt
A=$(grep -A1 '^-\[RPSiriSession description\]:' /tmp/rapport.txt | tail -1 | awk '{print $1}')
/tmp/constants $F RPSiriSession description $A < /tmp/rapport.txt > /tmp/rapport_named.txt
```
