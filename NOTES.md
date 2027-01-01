# AppleTVController: what we know so far

Tested 2026-12-31 on the Family Room Apple TV 4K (gen 3), tvOS 27.3, with pyatv 0.18.0.

## Layout
- `original/` (EliteDesk) or `pyatv-src/` (Mac mini): the pyatv repo with its git history and four uncommitted edits
  (`asyncio.get_event_loop()` -> `new_event_loop()` in `pyatv/scripts/`)
- `app/`, `static/`, `config/`, `docker/`, `scripts/`: the app. `app/devices/` is what talks to devices
- `probes/`: our test scripts
- `captures/`: raw messages from the Apple TV without and with AirPods connected
- `pyatv.conf`: pairing key for the Apple TV. Private; ignored by git.

## Devices
- Apple TV: `Family Room (2)`, 192.168.5.18 (DHCP, may change), ID `0A:49:DB:8C:BF:32`
- AirPods: 636's AirPods Pro 3, ID `34:0E:22:C0:71:6F`, model `BTHeadphones76,8231`

## Works
- Detect AirPods: they are in `atv.audio.output_devices` only while connected.
  On the wire: `DEVICE_INFO(_UPDATE)_MESSAGE.groupedDevices`.
- Live connect/disconnect alerts: `AudioListener.outputdevices_update`
- Exact volume: `atv.audio.set_volume(30)`. With AirPods, volume capability goes
  from `Relative` to `Both`.

## Gotchas
- `audio.volume` reads 0.0 after connecting until the first volume update.
- pyatv's normal scan missed this Apple TV from the Linux box; scanning its IP works,
  though a single scan sometimes gets no answer (the probes retry).
- pyatv's `OutputDevice` has only name, ID and volume, not the model.
- pyatv keeps weak references to listeners, so hold your own reference.

## Not available or not known
- Noise cancellation: pyatv has no command and we found none documented.
  `currentBluetoothListeningMode` exists in the message format but was not sent.
- Battery level: not sent. Whether they are being worn: no signal found.
- Companion protocol (launching apps) needs a separate pairing, which the app does.

## Found while building the app
- **Docker:** devices cannot be discovered from the bridge network, only reached by a known
  address. The container uses `--network host` (`docker.network`) and listens on
  `docker.bind_address`, so it is not open to the network. The cost: code in it can reach
  every service on this machine's loopback.
- **Discovery:** the firewall drops the answers to pyatv's own scan. Zeroconf on port 5353 hears
  everything; each address is then scanned directly, with retries.
- **srptools must stay at 1.0.1.** 2.0.0 breaks pyatv 0.18.0: HomePods do not connect, and PIN
  pairing would fail. `.venv-probes` still has 2.0.0, so do not pair from the probes.
- **HomePods** need no PIN (transient pairing) if the Home lets people on the same network use
  them. They report their volume before a listener can be attached, and claim to support a
  remote's TV buttons, which the app leaves out. A stereo pair is shown as one device.
- Without AirPods, Family Room offers volume up and down but no exact volume, as above.
- YouTube sends a title, channel and position, but no artwork. Its app refuses https links and
  takes `youtube://` ones, so the app rewrites them (`tv_link` in `app/devices/apple.py`).
- Spotify's app refuses every link tried ("Open URL failed"), signed in or not, from Home or not:
  `spotify:`, `spotify://`, `spotify:album:ID`, `spotify:?uri=spotify:album:ID&play=true` and the web
  address. Its search page puts the kind that fits best right after All, and reorders the rest.
  Typing a playlist's id or `spotify:playlist:ID` there does not find it.
- Netflix takes its web links. Its profile list is vertical, so pressing down many times reaches the
  last one. It reports nothing about what it shows.
- Disney+ takes its web links and reports the title and state, some seconds after it starts. Its
  profiles are in a row: here 4, then "Link Profile" and "Add Profile".
- Prime Video refuses `www.primevideo.com/detail/ID` and takes `app.primevideo.com/detail?gti=ID`.
  Its profiles are a vertical list. It reports that it plays (a preview too), but no title.
- **Every new link pattern:** the TV asks "Open or Cancel" once for each scheme such as `hulu://`.
  Press OK on it before anything else. Once confirmed, it is not asked again for that scheme on that
  Apple TV and account; a new Apple TV or account probably asks again. Until it is confirmed, every
  link sent adds another question.
- The screensaver takes the first press. Wake the TV before counting presses.
- TCM (`com.tcm.tcm`) refuses every `tcm.com` web address. It takes anything starting with `tcm://`, but
  no form tried opened a film, with the app closed first for `titles/ID`, `watchtcm/titles/ID` and `title/ID`.
  `https://www.tcm.com/watchtcm/films` lists the current films (156 on 2027-01-01), and its first ones
  are in the same order as on the TV, in rows that look five wide. tcm.com answers scripts with 403.
  `https://wme-gep-graphql-prod.wme-digital.com/graphql` answers them, and has the TV schedule; whether
  it has the film list is not known.
- Tubi takes its web address as it is: `https://tubitv.com/movies/ID/name` opens the title's page.
- Peacock takes `https://www.peacocktv.com/deeplink?deeplinkData=` and url-encoded JSON:
  `{"pvid":"ID","type":"PROGRAMME","action":"PLAY"}`. The ID ends the web address of a movie or an
  episode. A title that is not in the plan is refused by the app, after the profile.
- Peacock sometimes asks to subscribe when it opens: right once, then OK on "Not right now", before
  the profile. Nothing on the remote side says that it is showing.
- The TV does not say which apps are running, only which are installed and what is playing.
- Closing apps: press Home twice, wait 2.5 s, left once, wait 2 s, then swipe up
  ( 500 , 900 ) to ( 500 , 100 ) in 250 ms, 1.5 s apart. The up button closes nothing.
- Hulu refuses `https://www.hulu.com/series/ID` and takes `hulu://series/ID`, which opens the
  title's page after its profiles (a vertical list).
- The TV asks "Open or Cancel" for a link; OK opens it, Back cancels. Two links in a row stack two prompts.
- A wrong PIN ends the pairing, so the app asks the TV for a new one.
- **language.yaml:** a key named `on` or `off` has to be quoted, or YAML reads it as true or false.
- A HomePod accepts volume up and down and does nothing, so the app sets an exact level 5 higher
  or lower instead.
- pyatv cannot take a screenshot of the TV.

## HomePods as a TV's speakers
- **Joining:** `atv.audio.set_output_devices( ids )` on the Apple TV, with each HomePod's `psi` from its
  AirPlay announcement. A stereo pair needs both halves' ids.
- **Who is joined:** devices playing together announce the same `gid`. The TV's own list of outputs
  does not show it reliably.
- **They drop off** when something else streams to them (`stream_file` did), and do not come back by
  themselves: the TV plays on and the HomePods say "paused".
- **Getting them back by hand:** Remote, pick the TV, Speakers, tick the HomePods.
- **Getting them back automatically:** Automations, New automation, When "It turns on" (or "Playback
  starts"), On the TV, step "Choose the speakers" with the HomePods ticked. Add a "Set the volume"
  step on the HomePods with a fade if it should come up softly. The same step works in a scene or
  a schedule. API: `POST /api/devices/{id}/speakers` with `{"speakers": [...]}`, ids from the GET.
- **Fade:** the app sends a new level every quarter second (`fade`, up to 60 s). There is no
  fade command.
- **Left and right:** a pair shares one volume, so turning one half down turns both down. Panning
  has to be in the sound itself. Our own panned test sound was sent once; what it sounded like was
  not confirmed, and a second try straight after was refused (the first had not hung up).
- **Artwork:** ask pyatv for width and height. With width alone it asks Apple for a height of
  999999 and gets an error.
- **Dolby:** every HomePod here is a mini (`AudioAccessory5,1`), which plays stereo and no Dolby
  Atmos. The Apple TV picks the sound format; pyatv can neither read nor set it.
- **Whole house:** all 5 HomePod entries (7 speakers) joined one TV in 3.4 s and followed play, pause
  and next. Their reported positions were within about a second of each other, which is as fine as
  they report; they share one AirPlay group, which does the syncing.
