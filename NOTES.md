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
  Replacing pyatv, so that this cannot happen, is in [TODO.md](TODO.md).
- **HomePods** need no PIN (transient pairing) if the Home lets people on the same network use
  them. They report their volume before a listener can be attached, and claim to support a
  remote's TV buttons, which the app leaves out. A stereo pair is shown as one device.
- Without AirPods, Family Room offers volume up and down but no exact volume, as above.
- **Streaming apps:** what each one does with a link, Open or Cancel, the screensaver and how to close an
  app are in [docs/tv](docs/tv/README.md).
- A wrong PIN ends the pairing, so the app asks the TV for a new one.
- **language.yaml:** a key named `on` or `off` has to be quoted, or YAML reads it as true or false.
- A HomePod accepts volume up and down and does nothing, so the app sets an exact level 5 higher
  or lower instead.
- pyatv cannot take a screenshot of the TV.

## Captions
- Companion `_mcc` command 12 asks and 13 sets, with the setting as a number in `_mcs`, beside `_mcc`:
  1 automatic, 2 always on, 3 forced only (off), 4 switches between 2 and 3. 0 is refused.
  Tried on Family Room (tvOS 27.3), 2027-01-01. It answers with nothing playing too.
- It is the TV's own setting, and not enough by itself: with it on, a film already playing in Tubi showed no
  captions and kept its track on `__AUTO__`.
- **The track of what plays** is chosen with MRP commands `EnableLanguageOption` and `DisableLanguageOption`. The
  tracks are in a playback queue request with `includeLanguageOptions`: `availableLanguageOptions`, type 1 for
  captions. `languageOption` in the command's options has to be an `NSKeyedArchiver` archive of an
  `MRLanguageOption`, as `MRLanguageOptionCreateExternalRepresentation` in `MediaRemote.framework` makes. The
  plain protobuf bytes answer `CommandFailed`, and so does asking for a track that is already on.
- **The list can be out of date.** While a film loads, Tubi's offers "CC" and "Transcribed". Later the real
  track is "English" (`eng`), and the first two are refused, though the TV can go on listing them. The app keeps
  the track it last saw on and tries that too.
- On, off and automatic in the app (`app/devices/caption_track.py`) change both the setting and the track.
  Captions seen on screen in Tubi on Family Room, 2027-01-01. `__AUTO__` is refused once a film plays, which
  leaves its track as it was.
- During Tubi's ads the film says it is paused, and Play does nothing until they end. OK closed the film.
- pyatv names both commands and never sends them. The app sends them through pyatv's connection
  (`captions` in `app/devices/apple.py`). `probes/captions.py` does it by hand.
- **Where the names came from:** macOS has Apple's own side of this protocol, so no traffic had to be
  recorded. `dyld_info -disassemble` on `Rapport.framework` (`RPMediaControlSession`) gave `_mcs` and its type,
  and `TVRemoteCore.framework` the names of the numbers. Both are in `/System/Library/PrivateFrameworks`. Look
  there first for anything else the Companion protocol does.

## MRP messages pyatv never sends
- **Apple's own list** is in `MediaRemote.framework` on macOS 15, as classes that can be asked for their number and
  fields: [probes/mediaremote](probes/mediaremote/README.md). Family Room says it takes types up to 139. macOS names up to 136, pyatv up to 120.
- **pyatv drops what it has no name for**, without a word. `probes/mediaremote/decode.m` shows a capture with Apple's names.
- Not in pyatv at all. The field is its number in `ProtocolMessage`; inside, `outputDeviceUID` is 2 and the value 1,
  except in 126, where `outputDeviceUID` is 1:

| Type | Message | Field | Value |
|---|---|---|---|
| 110 | SetListeningMode (AirPods noise control) | 92 | text, below |
| 125 | AdjustVolume | 97 | 1 number: 1 to 3 up (small, medium, large), 4 to 6 down; 2 id of the speaker |
| 126 / 127 | GetVolumeMuted and its answer | 98 | none |
| 128 | MuteVolume | 116 | true or false |
| 130 | SetConversationDetectionEnabled | 118 | true or false |

- Listening modes are `AVOutputDeviceBluetoothListeningMode` followed by `Normal`, `ActiveNoiseCancellation`,
  `AudioTransparency` or `Automatic`.
- **SetListeningMode works** on Family Room with AirPods Pro 3, 2027-01-01 (`probes/listening_mode.py`, and `app/devices/noise_control.py` in the app), sent with the
  AirPods' Bluetooth address as `outputDeviceUID`. Transparency was confirmed by ear. The other three got the same
  reply without an error, and have not been confirmed by ear. The reply does not name the mode, and the TV does not
  report it before or after, so the app cannot show which mode is on.
- **Asked on Family Room, 2027-01-01, without AirPods** (`probes/mrp_ask.py`): GetVolume (49) and
  GetVolumeControlCapabilities (62) are answered. GetVolumeMuted without a device is understood and refused: "Endpoint
  volume control is only possible if the endpoint is picked or remote controllable". With the TV's own ID it gets no
  answer. 125 is untried.
- **Mute works with a keyboard's mute key**, not with 128: `SendHIDEvent`, page 0x0C, usage 0xE2, down and up, with no
  reply to either. Family Room with AirPods, 2027-01-01: the volume went from 42.5 to 0, and the next press brought back
  42.5. The AirPods left the TV about a second later because of a phone call, not the key.
  Without AirPods the key was sent twice while a song played, and the TV reports no level then, so only the ear can tell.
  After `set_output_devices` had connected the AirPods, one press silenced them (confirmed by ear) while the TV went on
  reporting 30, and the next press brought the sound back. So the level does not say whether it is muted.
- **MuteVolume (128)** is refused on Family Room, with the AirPods' ID, the TV's or none, and on a HomePod with its own: the
  same "Endpoint volume control" error (36). GetVolumeMuted (126) with any of the IDs gets no answer.
- **SetConversationDetectionEnabled (130)** is refused with the AirPods' ID, the TV's and none: "Could not find the given
  outputDevice" (39), though the TV says it supports it and takes the same AirPods' ID for the listening mode.
- **Voice** works: see "Siri" below.
- With AirPods on, the TV's own entry said `supportsConversationDetection` and `supportsHeadTrackedSpatialAudio`.
  The AirPods' mode and battery were still not in it.
- **Commands an app offers** are in its `supportedCommands`. Tubi offers `ChangePlaybackRate`, `NextInContext` and
  `PreviousInContext`. Its `supportedRates` are 8, 24, 48 and 96, forwards and back, which is winding and not watching
  faster. A rate of 1.5 answered `Success` on a paused film and changed nothing. Apple Music offers
  `PrepareVocalsControl`. The others are untried. `SetSleepTimer` (124) exists, and no app
  seen offered it.

## Where Apple's own code is, for later
Every Mac has Apple's side of these protocols, in `/System/Library/PrivateFrameworks`. Look here before recording any
traffic. Seen on macOS 15.8.4; it can differ in other versions.

| Framework | Look at | What it has |
|---|---|---|
| `Rapport` | `RPSiriSession` | The voice for Siri, over Companion. Found so far is below |
| `Rapport` | `RPMediaControlSession` | The media commands of Companion, with captions. Used for the app's captions |
| `Rapport` | `RPCompanionLinkClient` | The Companion connection itself |
| `TVRemoteCore` | `TVRCRPCompanionLinkClientWrapper` | The iPhone's Apple TV remote: its buttons, and when it starts and ends Siri |
| `MediaRemote` | Scripts in [probes/mediaremote](probes/mediaremote/README.md) | Every MRP message, field and command |

- **How to read it:** `dyld_info -disassemble /System/Library/PrivateFrameworks/Rapport.framework/Rapport > out.txt`, then look
  for the class. Text constants are missing from that output: `probes/mediaremote/constants.m` adds them.
- **Siri, from `RPSiriSession`:** the iPhone holds Companion button 10 and sends the request `_siriStart`. The event `_siA` then
  carries each packet of Opus: 1 is the sound's bytes, 2 a number for its loudness, 3 a list with 4, the packet's size, and 5,
  its start. The request `_siriStop` ends it, and the TV's `_siriEndpoint` says to stop. All of it was accepted from us on
  Family Room without an error, and Siri did nothing that could be measured. The app uses MRP instead, which works.

## Through Tailscale
An Apple TV with the Tailscale app, driven by its Tailscale address alone. Family Room, tvOS 27.3, 2027-01-01.

- **Works**, with the pairing made at home: what plays, apps, buttons, play and pause, seeking, opening apps and links, artwork,
  and typing to Siri. Every connection went to the 100.x address. The Tailscale app need not be in front. It also connected 25 s
  after the TV was turned off, and play then worked.
- **Finding it** (`app/devices/direct.py`): `pyatv.scan` of the 100.x address finds nothing, as the TV announces itself only at home.
  `GET http://<address>:7000/info` gives its name and, in `txtAirPlay`, the whole AirPlay announcement. The Companion port (55264
  that day) is in no answer, so ports 49152 to 65535 are tried: the one that answers the empty frame `01 00 00 00` with the same is
  Companion. It took 6 s the first time and is then remembered. The result matches a scan at home: same services, 32 controls, 51 apps.
- **Pairing starts there too,** AirPlay and Companion. It was cancelled before a code was typed.
- **An exit node that is gone takes the TV's internet away.** Siri then opens apps, and songs and YouTube never load. Set Exit Node
  to None in the Tailscale app.
- Not tried: from outside the house (the server was on the same network, and Tailscale went straight to the TV), finishing a
  pairing this way, and a whole night asleep. Tailscale's own page wants the TV to be a home hub to stay reachable asleep.

## Siri
Spoken to over MRP (`app/devices/siri.py`, and `ask_siri` in `app/devices/apple.py`). Family Room, tvOS 27.3, 2027-01-01.

- **How:** offer a microphone with `RegisterVoiceInputDevice` (28), once per connection. Press the microphone button with
  `SendHIDEvent`, page 0x0C, usage 0x04. The TV sends `SetRecordingState` (30), 1 for recording. Send the sound in
  `SendVoiceInput` (31), a packet each 20 ms, then let the button go. Usages 0x221 and 0xCF, and Companion's button 10, do
  not make it record.
- **Typed, with Type to Siri on** (Settings, Accessibility, Siri): the same button opens a keyboard after 0.3 to 0.6 s, seen as the
  keyboard focus of Companion. Set the text, press down once to Done, and OK. "Open Photos" opened it after 0.3 s, and "Play
  Yesterday by The Beatles" played. Return, a newline, Play and OK without going down do not send it.
- **The TV's setting decides:** with it on, recording starts and stops again within 0.3 s, so nothing can be said. `ask_siri` holds
  the button, types if a keyboard opens, and speaks if not. Speaking has not been tried again since typing was added.
- **The sound** is Opus, 16 kHz, mono, 320 samples to a packet. The format is a property list of the `AVFormatIDKey` family.
  Plain PCM is accepted as a format, and the TV closes the connection when it is sent.
- **Understood:** "Play Bohemian Rhapsody by Queen", "Play Yesterday by The Beatles" and "Play Here Comes the Sun by The
  Beatles" each played that song. The first was the voice of macOS, and the others espeak-ng's
  British one. With its American voice, which the app uses, "Play Penny Lane by The Beatles" played too.
- "Turn on reduce loud sounds" was answered on the screen with "Reduce Loud Sounds is already turned on."
- **Sent, with no change that the app could read:** volume to 35 percent, and closed captions on and off with nothing playing.
  What Siri answers is only on the screen.
- **Siri does not close apps.** "Close all apps" was answered with "To close an app, double press the TV button on the Siri
  remote. Then, swipe up on the app you want to close." "Close the Music app", in the British voice, was heard as "Luna music
  app".
- Closing them by remote instead works: see "Closing every app" below.
- A request about 5 seconds after another was once refused: the TV did not record. Typed, four in a row worked with 3 to 5 s between
  them: open Photos, play a song, "Pause", "Play".
- **Without AirPods** it works the same: "Play Here Comes the Sun by The Beatles" played with only the TV's own output. The
  microphone is the one the app offers, and no headphones are part of it.
- **Opens apps:** "Open Photos", "Open the App Store" and "Go to the home screen" each brought that to the front, by the name in
  `TopShelfItems`.
- **In Apple's guide**, so to be expected: pause, from the beginning, forward or back by a time, "What did she say?", captions
  and subtitles in a language, finding and playing shows, live channels, podcasts, music by taste, the queue, radio, home
  accessories and scenes, weather, sports scores, switching profile. The playback ones are from its tvOS 18 page. The pages
  read do not mention volume, audio language, enhance dialogue, reduce loud sounds, sleep, light or dark, or closing apps:
  https://support.apple.com/guide/tv/atvbb96a3e3f/tvos and https://support.apple.com/guide/tv/atvbd4af2c21/18.0/tvos/18.0
- The microphone button of the page needs HTTPS.

## Inside the Apple TV's own code
tvOS 26.5, from the simulator on the M1, read 2027-01-02. `xcrun otool -arch arm64 -tV` shows the code.

- `usr/libexec/tvremoted` answers the Companion requests. Each has a handler there, with the fields that it reads. Look there first
  when a request is accepted and nothing happens.
- It can take part in the actors and songs that Apple's player shows for a scene ("timed metadata", `TVRCTimedMetadata`). Which request
  hands it out is not found.
- `PineBoardServices` has the system's own actions: the control center's sound, sleep timer and speaker panels, the profile picker, Dolby
  Atmos, eARC, and matching the picture's range and frame rate. No request from outside was found that reaches them.

## Companion requests pyatv never sends
Every command, with its status, is in [docs/COMMANDS.md](docs/COMMANDS.md).

Named in `TVRemoteCore.framework`, and sent as `_send_command( name , fields )`. Family Room, tvOS 27.3, 2027-01-01.

| Request | Answer |
|---|---|
| `FetchUpNextInfoEvent` | Apple TV's Up Next: title, identifier, progress, time left and a link that plays it, in pages (`PaginationTokenKey`) |
| `FetchUserAccountsEvent` | The TV's profiles, as id and name |
| `FetchSiriStatus` | Whether Siri is there, with the room and the TV's own abilities |
| `FetchSiriRemoteInfo` | The remote that is paired: serial number, firmware, whether it is connected |
| `FetchSupportedActionsEvent` , `FetchCurrentNowPlayingInfoEvent` | Answered, empty while nothing played |
| `ToggleReduceLoudSounds` | Switches Reduce Loud Sounds, with the field `ReduceLoundSoundsEnabled`, Apple's spelling. Empty answer. See "Sound options" in [docs/COMMANDS.md](docs/COMMANDS.md) |
| `ToggleSystemAppearance` | Accepted with an empty answer, four times, and no event followed. It did nothing: the TV's code (`tvremoted`, tvOS 26.5) reads the field `SystemAppearanceLight`, true or false, and ignores a request without it. Sent with it on 2027-01-02, light and dark twice each, and it works: on video, the TV app turned light and dark each time within a second. The TV did not say which was set before |

Named there and not sent: `AddToUpNextEvent`, `RemoveFromUpNextEvent`, `MarkAsWatchedEvent`, `PlayMediaEvent` (the first takes
`IdentifierKey`), `SwitchUserAccountEvent`, `SwitchActiveUserAccountEvent` (`SwitchAccountID`), `ToggleCaptions` and
`ToggleFindingMode` (`FindingModeEnabledKey`), which helps to find the remote. The first six change what is watched or who is signed in, so they wait for a yes.

## Who and what is in a scene
`app/devices/scene.py`. Family Room, tvOS 27.3, 2027-01-02.

- **Registering for the Companion event `NowPlayingInfo` is the whole request.** pyatv never does. The TV then sends, with every change of
  what plays, one archived object (`TVRCNowPlayingInfo`) under `NowPlayingInfoKey`. Later messages can have only some of the fields.
- **`rawTimedMetadata`** is JSON for the whole title, sent once at its start: `entities`, each a `Person` (name, role, picture, page) or a
  `Song` (name, artist, album, cover, Apple Music address), and `occurrences` in milliseconds, `video.frames` for people and
  `audio.framesByLocales` for songs, by the language heard. Stick, episode 1: 16 people and 5 songs. 12 Days of Snoopy: 1 song.
- **`metadata`** has what MRP leaves out: season, episode and its title, rating, genre, `canonicalID`, `mainContentStartTime`.
  `imageData` is the poster as a JPEG, over 100 KB with every pause.
- Only seen for Apple's own titles in Apple's player. Others were not looked at.
- **In the app:** "In this scene" on the Remote, `GET /api/devices/{id}/scene`. Its `scene` in the device changes with the title.

## Speed, audio language and the app in front
Family Room, 2027-01-02. The numbers are in [docs/COMMANDS.md](docs/COMMANDS.md).

- **Speed** is 8, 24, 48 or 96 times, in both directions, and nothing between. Play ends it after a second or two.
- **Audio language:** That '70s Show in Peacock went from English to Spanish and back with `EnableLanguageOption`.
- **Next episode** has no command that works yet. Asking Siri for it changed nothing either, and why was not seen.
- **The app in front** is not always the one that plays. It is said only when it changes, so after a restart of the app it is
  empty until then. While the TV is off the app shows none.
- **Opening an episode while a film played** once left Apple's TV app playing but deaf: no news and no answers. Closing the app and
  opening it again cured it. Ending the film first avoids it.
- A new connection made just as the TV wakes is dropped. Connect again after that.

## Up Next
`app/devices/up_next.py`, from `FetchUpNextInfoEvent`. Family Room, tvOS 27.3, and Master Bedroom, tvOS 26.6.1, 2027-01-02.

- 15 entries a page, each an archived object: title, season and episode, reason (Continue, Next Episode, Watch Next, In Watchlist,
  Purchased), progress, time left, a picture address with `{w}`, `{h}` and `{f}` to fill in, and `actionURL`. This house had more
  than 180. A TV that is off answers too, and stays off.
- **`actionURL` plays it, from where it was left,** when it ends in `action=play`: 12 Days of Snoopy, in Apple's app, after 5.4 s at
  11:32. Without `action=play` it is the address of the entry's page:
  The Brady Bunch's brought Apple's app to the front and nothing played.
- **Another app opens by itself:** Moana's link opened Disney+ after 2.5 s. It asked who is watching, and one OK played it at 0:56.
- Pictures go through the server, as the page may load nothing from elsewhere, and only for what a TV has listed.
- On the Mac, Little Snitch held Python's requests to Apple until it was allowed.

## Apple's 97 message types, sorted
macOS has 97 MRP types and pyatv names 83.

- **Work, and pyatv never sends them:** listening mode (110), the microphone (28 to 31), volume and its abilities (49, 62).
- **Refused:** mute (128) and conversation awareness (130). **No answer:** whether it is muted (126).
- **Not tried, and may be of use:** SetHiliteMode (40), the playback session ones (70 to
  76), which move what plays to another device, RequestGroupSession (132), SetDiscoveryMode (101), and
  PromptForRouteAuthorization (59).
- **Not tried, and of no clear use here:** game controllers (18 to 22, 35), application connections (133 to 136), hosted
  endpoints (121, 122).
- The rest is what pyatv uses already, answers to the above, or news that the TV sends by itself.
- **Commands** inside SendCommand are a list of their own, and only those that an app offers can work: `supportedCommands`.

## Companion buttons 18 and 19
Family Room, tvOS 27.3, filmed 2027-01-02, in the TV app's library. pyatv names them page up and page down.

- **19** opened Control Center. Pressed again while it was open, nothing visible changed.
- **18** showed the mute sign. Pressed again 4 s later, it showed volume 24. So it mutes and brings the sound back.
- No page moved with either. Control Center stayed open, and the next press of Home only closed it.

## Sound fade and volume steps
Family Room, tvOS 27.3, sound over HDMI, a YouTube video, 2027-01-02.

- **AudioFade (106, field 88), `fadeType` 0:** answered by 107 with `fadeDuration` 1000. What plays pauses about a second later. Seen
  three times. Naming the app in `playerPath` makes no difference.
- **`fadeType` 1:** an empty answer. What it does is not known, and it is not needed: play after a fade out started the video
  again within a second, without it. Twice the connection that sent the fade went on saying paused, while a new one said playing.
- **AdjustVolume (125, field 97):** refused, with and without the speaker's id: error 37, "Output device volume control is only
  possible if the endpoint is picked or remote controllable", and 36, the same for the endpoint. The names of the steps are from
  MediaRemote in tvOS 26.5, in the order they are listed there.

## Closing every app
`close_all` in `app/devices/apple.py`. Family Room, tvOS 27.3, 2027-01-01.

- **The app in front has a name:** the Companion event `TopShelfItems` comes, without asking for it, when another app comes to
  the front. Its `TopShelfItemsKey` is a keyed archive whose first text is the app's id, and Home is `com.apple.HeadBoard`. In
  the app switcher it comes with no name. It says nothing when Home comes after Home.
- Nothing says how many apps are open, or that one behind the front one was closed.
- So: Home, the switcher, left, 3 swipes up, and OK on the card that is left. An app's name means another round, which starts
  on that app, so without the left. Home means that none is left. A swipe too many bumps against Home's card and does nothing.
- A swipe of 150, 250, 400 or 600 ms closes one app each time. With 0.6 seconds between them one of 3 was lost in two runs
  that began at Home, and the next round closed that app.
- Checked with 0, 1, 2, 4 and 5 apps open: 9 to 12 seconds. After all but the 4, opening the switcher again showed none left.

## Connecting AirPods to a TV

Family Room, 2027-01-01, with AirPods Pro 3 that had left the TV:

- `atv.audio.set_output_devices( "34:0E:22:C0:71:6F" )`, their Bluetooth address and nothing else, connects them, in
  0.7 s once. The TV does not list them as an output to choose while they are away, and takes the address all the same.
- With the TV's own ID beside it, or with an address that does not exist, it says yes after 5 s and nothing changes. So
  a yes means nothing: what counts is whether they turn up in `output_devices`.
- The TV's own ID alone disconnects them, in 0.3 s. What plays goes on.
- **In the app:** `app/devices/headphones.py` and `app/models/headphones.py`, the Headphones card on Devices, and the
  Speakers menu. `RETURN_SECONDS`, `COUNT_SECONDS` and `HOLD_SECONDS` are the brake against another device that wants
  them too.
- **The tug-of-war at 6105, 2027-01-01:** the AirPods went back and forth between the TV and an iPad until the iPad was
  switched off. The app's own "Headphones start quiet" was off there and had never run, and the app could not connect
  headphones then. What did it is not known: the app logged no headphones coming or going. It does now
  ("headphones connected", "headphones left", "headphones fetched by the app").
- **The same at 7291 with Claire's iPad, 2027-01-02:** its own automation takes her AirPods back. The app connected them to Family Room at
  16:39:44 UTC, and by 16:40:30 they were off it again, back on the iPad. "Headphones start quiet" ran once more, recorded at 16:40:37, so they had
  come to the TV a second time for some seconds. The app did not ask for that: "Bring them back" was off. Whether the TV or the iPad did it is not
  known. After that they stayed on the iPad, and there was no loop.
- So they can go both ways without the app being paired with the iPad: the TV takes them by address, and the iPad's automation fetches them.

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
