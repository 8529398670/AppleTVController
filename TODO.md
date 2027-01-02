# To do

## Replace pyatv with our own Python

**Goal:** our own code that speaks Apple's protocols the way Apple's own devices do, and everything they can do
that we can work out, not only what pyatv does. pyatv is itself an emulation of an Apple remote, made by working
out the protocols, and it covers only part of them. It is where we start, not the limit. In the end neither pyatv
nor srptools is used.

**Why:** pyatv 0.18.0 asks for `srptools>=0.2.0`, with no upper limit, and srptools 2.0.0 breaks it: HomePods do
not connect, and PIN pairing would fail. So srptools has to stay at 1.0.1, and nothing but a comment in
`app/requirements.txt` says so. `.venv-probes` still has 2.0.0, so do not pair from the probes. Another
package's update can do the same again.

### First: what the app uses now

Only `app/devices/apple.py` imports pyatv, behind the `Driver` and `Connection` classes of
`app/devices/driver.py`. A driver of our own can take its place without changing the rest.

| Needed | Protocol |
|---|---|
| Pairing with a PIN, and HomePods without one | HomeKit pairing (SRP), for AirPlay and Companion |
| Encrypted connections from the saved keys | AirPlay and Companion |
| What plays, the queue, artwork, position, shuffle | MRP, inside AirPlay |
| Volume, and choosing speakers | MRP, inside AirPlay |
| Buttons, including double press and hold | MRP or Companion |
| Apps: listing them, opening one or a link | Companion |
| Keyboard, swipes, power on and off | Companion |
| Asking one address what it is | mDNS, sent to that address |

Which protocol pyatv uses for each is to be checked while building it. Streaming sound to a device (RAOP) and old
Apple TVs (DMAP) can wait, as the app uses neither.

### Then: what pyatv does not do

Found by reading pyatv 0.18.0's files: the protocols have names for these, and pyatv offers no way to use them.
Tries so far are in the table, with more in [NOTES.md](NOTES.md). A name does not prove that the TV answers. Captions were the first one
done (2027-01-01): see "Captions" in [NOTES.md](NOTES.md), which also says how the missing names were found.

| Wanted | Lead |
|---|---|
| Choosing the audio or subtitle language | Needs a title with more than one language, while it plays. MRP `availableLanguageOptions`, `EnableLanguageOption`, `DisableLanguageOption` |
| Conversation awareness | MRP `SetConversationDetectionEnabled` (130). Refused with every output ID tried |
| Playback speed | MRP `ChangePlaybackRate`. Tubi offers only 8 to 96 times, both ways. 1.5 is still to be tried while something plays |
| Next episode | MRP `NextInContext`, which Tubi offers. Untried: to be tried in a series, as it leaves what plays |
| AirPods and an iPad that wants them too | At 6105, planned for 2027-01-02, with the iPad and the AirPods Pro 3 there. "Headphones start quiet" is off there: switch it on for the test. 1. As it is, and read the log. 2. The TV's automatic pairing of AirPods off: does it stop, and does connecting by address still work? 3. "Bring them back" on: does it give up after 3. Taking AirPods from an iPad by address works (Family Room, 2027-01-01) |
| A TV without a server in its house | Built: Add by address takes a Tailscale address ("Through Tailscale" in NOTES.md). Still to try: from outside the house, a whole pairing, and a night asleep |
| The DeepLink app | Use it from this app when it is installed: launch it, wait, then send the link. It would play video addresses, which no app here takes. See [docs/tv/DeepLink.md](docs/tv/DeepLink.md) |
| AirPods battery | MRP `batteryLevel`. Not sent when looked for (NOTES.md) |
| What Siri can do | Plays songs and opens apps. To be tried while something plays: skipping by a time, from the beginning, "What did she say?", captions |
| Up Next, more | Add, remove and mark as watched: Companion names them, untried (docs/COMMANDS.md) |
| Up Next | Built: the card on the Remote, with a button that plays each one ("Up Next" in NOTES.md) |
| Switching profile | The TV's profiles can be read. Switching is untried |
| Reduce loud sounds, enhance dialogue | Asked for 2027-01-02, as options for each TV, shown where it has them. Companion `ToggleReduceLoudSounds` is accepted, and Siri answers about it. The player's audio menu has Reduce Loud Sounds and Enhance Dialogue (Enhance, Enhance More), not for every video. Pirates of the Caribbean, bought in Apple's app, has all of them: use it to test. What was found is under "Sound options" in [docs/COMMANDS.md](docs/COMMANDS.md). Next: see whether `ToggleReduceLoudSounds` switches, and ask Siri for enhance dialogue, with somebody at the TV. Apps with a player of their own need their own way |
| Light or dark | The switch is accepted. To be seen at the TV |
| The app in front | `TopShelfItems` names it at any time, also when nothing plays. To be shown on the Remote screen and used in automations; for now only closing apps uses it |
| Page up | Companion button 18, `PageUp`. Page down, 19, is used by pyatv |
| Anything else | Listed from Apple's own code: see "MRP messages pyatv never sends" in [NOTES.md](NOTES.md) |

To find what no one has written down: record what an iPhone's own Apple TV remote and the Home app send to our
own TV, and compare. Their connections are encrypted, so how to read them has to be worked out first.

### What it can be built from

- SRP and HKDF: written in this repo with Python's own `hashlib`, `hmac` and `pow`. It does everything srptools
  does for us, so srptools is removed and never needed again.
- X25519, Ed25519 and ChaCha20-Poly1305: PyNaCl, which the app already has. Do not write these ourselves.
- MRP's messages are protobuf. Either keep `protobuf`, or read and write the few that are used.
- `zeroconf` is used by `app/devices/discovery.py` itself, so it stays for now.

### Steps

Each one is tried on a real Apple TV and a HomePod, with pyatv still there to compare with and go back to.

- [ ] Record what pyatv sends and receives for each row above, as test data without any keys in it
- [ ] SRP of our own, in this repo. Its tests use fixed values (published ones, and some recorded once from
      srptools 1.0.1), so they do not need srptools either
- [ ] Encrypted connection with the saved pairings, so that nothing has to be paired again
- [ ] Companion: apps, links, keyboard, swipes, power
- [ ] AirPlay and MRP: what plays, buttons, volume, speakers, artwork, queue
- [ ] HomePods, which connect without a PIN
- [ ] Pairing with a PIN
- [ ] Run on the new driver for a while, then take pyatv, srptools and what else they brought out of
      `app/requirements.txt`
- [ ] The list of what pyatv does not do, one at a time

pyatv itself imports srptools, so the package can only go when pyatv does, or when pyatv is given our SRP in its
place. Until then it stays at 1.0.1.
