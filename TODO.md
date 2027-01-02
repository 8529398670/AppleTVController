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
| Sending AirPods back to an iPad | The TV can take them and let them go (built). The iPad is not paired with the app, so it has to fetch them itself. To try at 6105: a Shortcut on the iPad that sets its playback destination to the AirPods, and how it could be started from here |
| Conversation awareness | MRP `SetConversationDetectionEnabled` (130). Refused with every output ID tried |
| AirPods and an iPad that wants them too | At 6105, planned for 2027-01-02, with the iPad and the AirPods Pro 3 there. "Headphones start quiet" is off there: switch it on for the test. 1. As it is, and read the log. 2. The TV's automatic pairing of AirPods off: does it stop, and does connecting by address still work? 3. "Bring them back" on: does it give up after 3. Taking AirPods from an iPad by address works (Family Room, 2027-01-01) |
| A TV without a server in its house | Built: Add by address takes a Tailscale address ("Through Tailscale" in NOTES.md). Still to try: from outside the house, a whole pairing, and a night asleep |
| The DeepLink app | Use it from this app when it is installed: launch it, wait, then send the link. It would play video addresses, which no app here takes. See [docs/tv/DeepLink.md](docs/tv/DeepLink.md) |
| AirPods battery | MRP `batteryLevel`. Not sent when looked for (NOTES.md) |
| What Siri can do | Plays songs and opens apps. To be tried while something plays: skipping by a time, from the beginning, "What did she say?", captions |
| Up Next | Built: the card on the Remote, with a button that plays each one ("Up Next" in NOTES.md) |
| Enhance Dialogue, more | Built for Apple's TV app, Tubi and Prime Video (Dialogue Boost), with the remote's buttons. To do: a way to know whether a film has it ("What Enhance Dialogue needs" there has what Apple's code looks at), and Netflix, once it is signed in. Hulu waits for a film that has the option. Paused 2027-01-02. See "Sound options" in [docs/COMMANDS.md](docs/COMMANDS.md) |
| YouTube's Stable Volume and Voice Boost | Last of the sound options, if at all: nothing says which one is on, short of a picture of the screen. See [docs/tv/YouTube.md](docs/tv/YouTube.md) |
| Anything else | Listed from Apple's own code: see "MRP messages pyatv never sends" in [NOTES.md](NOTES.md) |

To find what no one has written down: record what an iPhone's own Apple TV remote and the Home app send to our
own TV, and compare. Their connections are encrypted, so how to read them has to be worked out first.

### Next: the quick tries

Listed 2027-01-02. Each is a small script first, then the app. Nothing here has been seen to work unless it says so.
The names and numbers are in [docs/COMMANDS.md](docs/COMMANDS.md).

**1. Seen at once, with somebody at the TV**

- [x] Light and dark: Companion `ToggleSystemAppearance` with `SystemAppearanceLight`. Works, on video 2027-01-02. In the app
- [x] Page up: Companion button 18. It is mute, and 19 is Control Center. No page moves, on video 2027-01-02
- [ ] Volume by a step: MRP `AdjustVolume` (125). Refused over HDMI 2027-01-02. To be tried with a HomePod or AirPods
- [x] Fading the sound: MRP `AudioFade` (106). Fades out over a second and pauses, 2027-01-02. In the app for the sleep timer, per TV.
      It could also be a softer pause. Fade in is not needed

**2. While a series or film plays**

Tried 2027-01-02 in Apple's TV app and Peacock.

- [ ] Next and previous episode (34, 35): no answer in Apple's player, refused by Peacock, and asking Siri changed nothing. Left: Tubi with a
      series, and seeing what Siri says
- [x] Speed: 8, 24, 48 and 96 times, both ways. In the app. 1.5 is not possible
- [x] Fast forward and rewind, begin and end: work in Apple's player. Chapters do nothing
- [x] Audio language. In the app
- [x] What can be controlled: 256 is the volume alone. `NowPlayingInfo` has to be registered for, and gives the people and songs

**3. The remote and the TV**

- [ ] Finding a lost remote: Companion `ToggleFindingMode` with `FindingModeEnabledKey`. The TV says whether Find My can find its remote. It says yes to on and off. What it does is to be seen
- [x] The app in front, on the Remote screen and in automations (`TopShelfItems`)
- [ ] The paired remote's firmware and whether it is connected, on the TV's page (`FetchSiriRemoteInfo` works)
- [ ] Opening a page of the TV's Settings by link. `App-prefs:root=VOLUME` opens Settings, and `prefs:` is refused. Which page shows is to be
      seen, then `WirelessAudioSync` and `ScreenSaver`.
      The level Isolate of Enhance Dialogue
      might be set there

- [ ] A game controller from the app, for games (`_gcStart`, `_hidGC`). Its values are to be worked out first
- [x] Actors and songs of the scene that plays. In the app, for titles that Apple has them for

**4. Music**

- [ ] The queue of Apple Music: add to it (52), play an entry (57), reorder (55), remove (56), clear (144), shuffle again (63)
- [ ] Like, dislike, add to the library (22, 23, 49). Changes the account, so ask first
- [ ] Repeat (46): pyatv sends it, and the app has no button for it
- [ ] Vocals down, Apple Music Sing (142, 143), and song transitions (149)

**5. Moving what plays**

- [ ] From one Apple TV or HomePod to another: MRP playback session messages (70 to 78)
- [ ] SharePlay: `RequestGroupSession` (132)

**6. Changes an account, so ask before each try**

- [ ] Add to Up Next, remove from it, and mark as watched. Companion names all three
- [ ] Switching the TV's profile. The profiles can be read

**7. In the app, with what works already**

- [ ] Reduce Loud Sounds and Enhance Dialogue as steps in scenes, schedules and automations, so that they can be set by themselves when a
      film starts or after a set hour. Kept per TV, and off until chosen
- [ ] Playing from Up Next as a step in scenes
- [ ] Dialogue Boost High, and the app's own button, seen once in Prime Video. Enhance Dialogue's button seen once since 52
- [ ] Reduce Loud Sounds listened to in Prime Video, Hulu and Watch TCM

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
