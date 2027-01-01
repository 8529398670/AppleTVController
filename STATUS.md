# AppleTVController status

Last updated: 2026-12-31

**Goal:** build our own Apple TV controller, starting from what we proved with pyatv.

**Now:** the app is built and running in Docker on the EliteDesk, at
`http://127.0.0.1:36920`, with both Apple TVs and all 5 HomePod entries added. It has no
public address yet and is not in git.

## The app

Python (our `python-webserver` template) with pyatv inside. Screens: Remote, Scenes,
Automations, Schedules, History and, for admins, Devices. Everything is also in the API and MCP.

```bash
scripts/login.sh --docker     # a login link for the owner
docker/run.sh                 # rebuild and restart after a change
scripts/run.sh                # or run it without Docker (its own, separate database)
```

- Any signed-in user can use the remote, scenes and history. Devices, automations and
  schedules are for admins. Viewers can only look.
- It is reachable only from this computer. For other people or a phone, put it behind
  cloudflared like the other apps and set `server.public_url` in `config/config.yaml`.
- Back up `data/` and `config/secret.key` together. The pairing keys are in there, encrypted.
- docker-autodeploy deploys every push once the repo has an `origin`.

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

### Not tried on a real device yet

- Panned sound of our own on a HomePod pair
- Volume buttons on a TV without AirPods: accepted, but the TV does not say its level
- Links for apps other than YouTube and Apple Music (YouTube sends no artwork)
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

Ideas for later: send history to Media Tracker, scenes from Apple Shortcuts, pick up on another
TV, a volume ceiling at night, announcements on HomePods, a guest
remote, other kinds of devices (TVs, lights, Wake-on-LAN) through `app/devices/driver.py`.

Also open:

- The Apple TV's address (192.168.5.18) is hardcoded in `probes/common.py` and could
  change. The app is not affected: it looks devices up by ID.
- Noise cancellation would need either reverse engineering tvOS or a USB Bluetooth adapter
  with LibrePods. Neither has been tried.

Device IDs, protocol details and gotchas are in [NOTES.md](NOTES.md).
