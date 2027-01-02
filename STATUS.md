# AppleTVController status

Last updated: 2027-01-01

**Goal:** build our own Apple TV controller, starting from what we proved with pyatv.

**Now:** the app is built and running in Docker on the EliteDesk, at
`https://apple-tv-7291-3a75301fe.34353.org`, with both Apple TVs and all 5 HomePod entries
added. Code is written on the dev machines; a push deploys it.

## The app

Python (our `python-webserver` template) with pyatv inside. Screens: Remote, Scenes,
Automations, Schedules, History and Devices. Everything is also in the API and MCP.

```bash
scripts/login.sh --docker     # a login link for the owner
docker/run.sh                 # rebuild and restart after a change
scripts/run.sh                # or run it without Docker (its own, separate database)
```

- Any signed-in user, in any instance, can use and change everything about the house. Viewers can only look.
- The Remote screen lists what plays anywhere in the house, and follows it when nobody has
  touched the remote for a minute. It shows the playlist, album or station, the place in the
  queue, and (from an Apple TV) the next songs. It also opens a pasted link on a TV, with the
  sound on every HomePod and TV unless another choice is made (a HomePod cannot open links
  itself). Links start on the newest Apple TV, or on the one a person starred.
- The Remote screen shows who is in the scene and which song plays, with pictures and links, and every song of the title with its time.
  Only for titles in Apple's TV app that Apple has this for. Read from the TV 2027-01-02.
- Fast forward and rewind at 8, 24, 48 and 96 times, the audio language, and which app is on the screen, also as a trigger of automations
  ("An app comes onto the screen"). In the API and in MCP. Tried on Family Room 2027-01-02.
- The Remote screen shows an Apple TV's Up Next list, with pictures, the time left, and a button that plays each one.
- An Apple TV in another house can be added by its Tailscale address (README.md).
- A Twitch channel link (`https://www.twitch.tv/name`) works by pressing buttons, because
  Twitch's Apple TV app refuses every link: the app opens Twitch, goes to Search, types the name
  and opens the first result. It takes about 40 seconds, and the TV's remote must be left alone
  meanwhile. It also works as an app step in a scene. The steps, and what to change when Twitch
  moves its menu, are at the top of `app/devices/twitch.py`. A stream's sound stays on its TV
  unless a sound was chosen, so music on the HomePods goes on.
- A Spotify link (album, artist, track, playlist, show or episode) works the same way, because
  Spotify's Apple TV app refuses every link too: its name is looked up on Spotify's public pages,
  typed into Spotify's search, and the first result played. It takes about 40 to 50 seconds. The TV
  cannot be given the exact id, so a playlist with a common name can turn out to be another one,
  one named with only an emoji is not found, and a private playlist cannot be looked up. The steps are at the top of `app/devices/spotify.py`.
- A Netflix link (`https://www.netflix.com/title/ID`) is handed to the TV as it is. When Netflix
  asks who is watching, the profile is chosen with the remote: the app does not do that yet.
- A Disney+ link (`https://www.disneyplus.com/browse/entity-ID`) is handed over as it is too. Its
  list of profiles starts on the first one, so OK is enough when that is the one wanted.
- A Prime Video link works as copied from a browser or shared from its phone app. Its Apple TV app
  takes only the second kind, so the app reads the long id off the title's web page
  (`app/devices/prime.py`). It opens the title's page, after the profile: OK on Play starts it.
- A Hulu link is turned into the `hulu://` one its app takes. The TV asks "Open or Cancel" the first
  time; after that and the profile, the title's page opens, and OK on Play starts it.
- A Peacock link to a movie or an episode is turned into the one its app takes, which plays it after
  the profile is chosen. Links to a whole series are sent as they are, which has not been tried.
- The films on Watch TCM now are at `GET /api/tcm/films` and the MCP tool `tcm_films`, for anything with
  an API key. See [docs/tv/TCM.md](docs/tv/TCM.md).
- A TCM link (`https://www.tcm.com/watchtcm/titles/ID`) works by pressing buttons too, as no link opens a
  film in TCM's app: the film's place is looked up in the current list, and the remote goes there and plays
  it. It takes up to a minute and a half, and closes TCM first. The steps are at the top of `app/devices/tcm.py`.
- Captions can be set to on, off or automatic, on the Remote screen of an Apple TV, in the API and in MCP.
  It changes the TV's setting and the film that plays. Seen on screen in Tubi only; other apps are not tried.
  pyatv cannot do this: see "Captions" in [NOTES.md](NOTES.md).
- Reduce Loud Sounds can be turned on and off on the Remote screen of an Apple TV, in the API and in MCP. The TV never says whether it
  is on, so neither is marked. Seen on Family Room in Apple's TV app, and in
  Disney+ and Peacock, whose players show no such option. Other apps are not tried.
- Light and dark mode, on the Remote screen of an Apple TV, as a step in scenes, schedules and automations, in the API and in MCP. Filmed
  on Family Room, by script. The TV never says which one is set, so neither is marked.
- The sleep timer can fade the sound out before it turns an Apple TV off: "Sleep timer ending" on the Devices screen, per TV, off at
  first. The fade is the TV's own and takes about a second. Only while something plays.
- Enhance Dialogue (Enhance More, Enhance, Off) is on the Remote screen while a film plays in Apple's TV app or Tubi, and Dialogue Boost (High, Medium, Off) in Prime Video, in the API and in MCP. The
  server presses through the TV's sound menu, which takes 10 to 17 seconds. It cannot tell a film that has no Enhance Dialogue.
- AirPods noise control (Noise Cancellation, Transparency, Automatic, Off) is on the Remote screen while AirPods are
  connected to that Apple TV, in the API and in MCP. The TV never says which mode is on, so none is marked.
- Mute is a button on the Remote screen of an Apple TV, the M key, a step in scenes, and `mute` in the API and in MCP.
  Pressing it again brings the sound back. The TV's own sound without AirPods is not tried.
- Siri of an Apple TV can be asked for something, typed or spoken, on the Remote screen, in the API and in MCP. With Type to
  Siri on in the TV's settings the words are typed there; otherwise the server speaks them. Both played songs on Family Room. The
  page's microphone button is not tried with a real voice, and the TV takes none while Type to Siri is on.
- Asking Siri is also a step in scenes, schedules and automations. The step after it waits 5 seconds, for Siri to answer.
- Every app on an Apple TV can be closed at once, from the Apps card, the API and MCP. It stops by itself when none is left.
- What is particular to each TV app is in [docs/tv](docs/tv/README.md), one page for each.
- Back up `data/` and `config/secret.key` together. The pairing keys are in there, encrypted.
- docker-autodeploy deploys every push. After a change to the `docker:` settings or
  `server.public_url`, it stops until `docker/run.sh --accept-docker-changes` is run once in
  its worktree.

### Confirmed on real devices

- Finding all 7 from inside the container (2 Apple TVs, 5 HomePod entries, 2 of them stereo pairs)
- Family Room: connects with the key from `pyatv.conf`, reconnects after a restart, shows
  title, app, position and power, and what played is saved in History
- HomePods: connect without a PIN and report their volume
- PIN pairing, both kinds, on both Apple TVs (2026-12-31)
- Family Room: play, pause, skip, seek, OK, Back, Home, arrows, power off and on, opening apps,
  typing (add, replace, clear, emoji), YouTube links
- AirPods: connecting and disconnecting are seen at once, the 30% automation runs in the same
  second, exact volume and the volume buttons work. That automation is now switched on
- Master Bedroom TV: list of apps, opening Search, typing. Buttons were accepted
- Master Bedroom HomePods: exact volume, the volume buttons, fades, pause, play, next, previous
- Choosing a TV's speakers: the HomePods joined, left and came back, also from a scene
- The automation "Bedroom HomePods with the TV": joined them about a second after the TV woke
- Every HomePod in the house at once from one TV: play, pause, next, volume up to 100%
- Artwork from Apple Music; opening an Apple Music link
- An album link on every HomePod and both TVs, started with OK and shuffled (2027-01-01). Play
  starts a station instead of the album
- A second TV joining the music: about 0.7 s apart and no drift. Lyrics showed on both TVs once
  Music had played on Family Room; before that the one that joined showed album art
- Spotify on Family Room: a playlist link and a track link, each searched for and played (2027-01-01)
- Netflix on Family Room: opening a title link, with the profile chosen after it (2027-01-01)
- Disney+ on Family Room: a movie link, then OK for the first profile, and it played (2027-01-01)
- Prime Video on Family Room: a link opened the show, after OK for the first profile (2027-01-01)
- TCM on Family Room: four films walked to and played, three of them found by sorting A to Z or Z to A (2027-01-01)
- Tubi on Family Room: a movie's web link opened its page with no profile to choose, and OK on Play
  started it (2027-01-01)
- Peacock on Family Room: a free movie and a free episode played after the first profile (2027-01-01)
- Hulu on Family Room: a series link opened the series' page, after Open and the first profile (2027-01-01)
- Twitch on Family Room: searching for a channel and opening its stream (2027-01-01)

### Not tried on a real device yet

- Panned sound of our own on a HomePod pair
- Volume buttons on a TV without AirPods: accepted, but the TV does not say its level
- Links for apps other than YouTube, Netflix, Disney+, Prime Video, Hulu, Peacock, Tubi, TCM, Apple Music, Twitch and Spotify (YouTube sends no artwork)
- Twitch, Spotify and TCM on Master Bedroom
- Hulu links to a movie or an episode
- Peacock links to a whole series
- Tubi links to a series or an episode
- Spotify links to an artist, a show or an episode
- Double press and hold, screensaver, guide and channel buttons
- Webhooks, and schedules on a real device

## Results of the experiments

Tested on the Family Room Apple TV 4K (gen 3, tvOS 27.3) with 636's AirPods Pro 3.

| Feature | Status |
|---|---|
| Pair with the Apple TV (AirPlay) | Works |
| See whether the AirPods are connected | Works, from both the EliteDesk and the Mac mini |
| Live alerts when they connect or disconnect | Works, tested both ways |
| Set an exact volume | Works, tested at 30% |
| Change noise cancellation | No known way through pyatv |
| AirPods battery level | Not sent by the Apple TV |
| Whether the AirPods are being worn | No signal found |
| Play, pause, skip, power | Works, through the app |
| Launch apps | Works, through the app, after the second pairing (Companion) |

## Where things are

| Machine | Project folder | pyatv repo |
|---|---|---|
| EliteDesk | `~/PROJECTS/AppleTVController` | `original/` |
| Mac mini | `~/WORKSPACE/PROJECTS/AppleTVController` | `pyatv-src/` |

- The two copies do not sync. This file is only on the EliteDesk.
- The project folder is not a git repo yet. `original/` is pyatv 0.18.0 with its own
  git history and four uncommitted edits in `pyatv/scripts/` (an asyncio event loop fix).
- `pyatv.conf` holds the pairing key. Keep it private and out of git.

## Try it

Run from the project folder:

```bash
.venv-probes/bin/python probes/watch.py 60     # print AirPods and volume alerts for 60 seconds
.venv-probes/bin/python probes/volume.py 40    # set volume to 40%, only if AirPods are connected
```

`watch.py` has been run on both machines. `volume.py` has not been run yet; the same
pyatv call worked in an earlier one-off test.

## Next

1. Try what is left in the "not tried" list above.
2. Give it a public address, and decide about git.
3. Replace pyatv with our own code: [TODO.md](TODO.md).

Ideas for later: send history to Media Tracker, scenes from Apple Shortcuts, pick up on another
TV, a volume ceiling at night, announcements on HomePods, a guest
remote, other kinds of devices (TVs, lights, Wake-on-LAN) through `app/devices/driver.py`.

Also open:

- The Apple TV's address (192.168.5.18) is hardcoded in `probes/common.py` and could
  change. The app is not affected: it looks devices up by ID.
- Noise cancellation would need either reverse engineering tvOS or a USB Bluetooth adapter
  with LibrePods. Neither has been tried.

Device IDs, protocol details and gotchas are in [NOTES.md](NOTES.md), and the TV apps in [docs/tv](docs/tv/README.md).
