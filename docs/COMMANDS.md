# Every command we know of

What can be sent to an Apple TV, over the two connections this app has to it. None of it is documented by Apple. The names and
numbers come from Apple's own code, and what they do from trying them on Family Room (Apple TV 4K, gen 3, tvOS 27.3). How each
was found out is in [NOTES.md](../NOTES.md), and what single apps do is in [docs/tv](tv/README.md).

**Status:** *In the app* is used by it. *Works* was tried. *pyatv sends it* was not checked by us. *Refused* and *No answer* are
what the TV did. *Not tried* may or may not work. *-* is a name that has not been looked
into here, though pyatv may use it. Update this page with every try.

## Companion requests
Sent as `_send_command( name , fields )` on the connection for apps and typing. Needs the second PIN.

| Request | Status | What is known |
|---|---|---|
| `_launchApp` | In the app | An app (`_bundleID`) or a link (`_urlS`) |
| `FetchLaunchableApplicationsEvent` | In the app | The apps installed |
| `FetchUpNextInfoEvent` | In the app | Up Next, 15 entries a page (`PaginationTokenKey`) |
| `_hidC` | In the app | The buttons below |
| `_hidT` | In the app | Touches, such as the swipe that closes an app |
| `_mcc` | In the app | The media commands below |
| `_tiStart` , `_tiStop` , `_tiC` | In the app | Typing |
| `FetchAttentionState` | In the app | Awake or asleep |
| `FetchUserAccountsEvent` | Works | The TV's profiles, as id and name |
| `FetchSiriStatus` | Works | Whether Siri is there, and the TV's abilities |
| `FetchSiriRemoteInfo` | Works | The paired remote: serial number, firmware, whether it is connected, and whether Find My can find it (`supportsFindMy`) |
| `FetchSupportedActionsEvent` , `FetchCurrentNowPlayingInfoEvent` | Works | Empty while nothing played. Registering for the events `SupportedActions` and `NowPlayingInfo` gives the answers instead: see below |
| `ToggleReduceLoudSounds` | In the app | Takes `ReduceLoundSoundsEnabled`, true or false, spelled that way. Empty answer either way. See "Sound options" |
| `ToggleSystemAppearance` | In the app | Light or dark, at once, also in an open app. Takes `SystemAppearanceLight`, true for light. Without it the TV's code ignores the request, though it answers |
| `AddToUpNextEvent` | Not tried | Takes `IdentifierKey` |
| `RemoveFromUpNextEvent` | Not tried | Changes the account's list, so ask first |
| `MarkAsWatchedEvent` | Not tried | Changes what counts as watched, so ask first |
| `PlayMediaEvent` | Not tried | |
| `SwitchUserAccountEvent` , `SwitchActiveUserAccountEvent` | Not tried | The TV's own profile (`SwitchAccountID`). Changes who is signed in, so ask first |
| `ToggleFindingMode` | Tried | Finding a lost remote. Takes `FindingModeEnabledKey`, true or false. Empty answer either way (2027-01-02). What it does was not seen |
| `_gcStart` , `_gcStop` , event `_hidGC` | Not tried | A game controller: see "Game controller" |
| `PublishPresenceEvent` | Not tried | Tells the TV who is near |
| `FetchMediaControlStatus` | Works | Answers `MediaControlFlags`, what can be controlled now: 1 play, 2 pause, 4 next, 8 previous, 16 fast forward, 32 rewind, 256 volume, 512 and 1024 skip (pyatv's list). 256 with nothing playing, which is the volume alone, 463 in Peacock and 1843 in Apple's player (Family Room, 2027-01-02) |

The TV sends by itself: `TopShelfItems` (the app in front, in the app, which registers for it as it once did not come to a new connection), `_iMC` (media), and the keyboard opening.

To those who register for it (`subscribe_event`), it also sends `NowPlayingInfo` (in the app: the people and songs of a title, see
"Who and what is in a scene" in [NOTES.md](../NOTES.md)), `SupportedActions` (only `GuideSupportedKey`) and `MediaControlStatus`.

### Buttons (`_hidC`)
1 up, 2 down, 3 left, 4 right, 5 menu, 6 select, 7 home, 8 volume up, 9 volume down, 10 Siri (does not make it record), 11
screensaver, 12 sleep, 13 wake, 14 play or pause, 15 channel up, 16 channel down, 17 guide, 18 mute,
19 Control Center. pyatv names the last two page up and page down, and no page moved (on video, tvOS 27.3).

### Media commands (`_mcc`)
1 play, 2 pause, 3 next, 4 previous, 5 get volume, 6 set volume, 7 skip by seconds, 8 and 9 fast forward begin and end, 10 and
11 rewind begin and end, 12 get captions, 13 set captions. The captions ones are in the app.

### Game controller
From the TV's own code (`tvremoted`, tvOS 26.5). Nothing of it has been sent. `_gcStart` and `_gcStop` begin and end it, and the event
`_hidGC` carries the buttons: `_gcBtA`, `_gcBtB`, `_gcBtX`, `_gcBtY`, `_gcBtHome`, `_gcBtMenu`, `_gcBtOptions`, the direction pad
(`_gcDU`, `_gcDD`, `_gcDL`, `_gcDR`), both sticks (`_gcLThx`, `_gcLThy`, `_gcLThB`, and the same with `R`) and four shoulder buttons.
What values they take is not worked out.

### Pages of the TV's Settings
Links named in tvOS 26.5. Sent from outside with `_launchApp`, every `prefs:root=` link was refused ("Open URL failed"), and
`App-prefs:root=VOLUME` was accepted and brought Settings (`com.apple.TVSettings`) to the front (2027-01-02). Which page it shows was not
seen, and the other names were not tried with `App-prefs:`.

- In `TVSettings` and `PineBoard`: `prefs:root=VOLUME`, `WirelessAudioSync`, `LANGUAGE`, `REGION`, `USERS`, `Home`,
  `SoftwareUpdate&activate=true&animate=true`, `Restrictions`.
- Found elsewhere in tvOS: `ScreenSaver`, `ACCESSIBILITY&path=DISPLAY_AND_TEXT`, `GAMECENTER`.
- Page names in `TVSettings` with no link seen: `ACCESSIBILITY`, `APPS`, `AUDIO_OUTPUT_LINK`, `CEC_TV`, `SUBSCRIPTIONS`, `TV_PROVIDER`.
- `music://nowplaying` is in `PineBoard`, for the Music app's player.

## Playback commands (MRP)
Inside message 1, `SendCommand`. An app lists the ones it offers in `supportedCommands`, and others mostly do nothing. Apple's own player
offers 1 to 4, 9 to 12, 18 to 20, 34, 35, 45, 53 and 54. Disney+ offers 1 to 3, 9 to 12, 18 to 20, 45, 53 and 54.

pyatv leaves out a command that it has no number for, or shows it as 0.

| Number | Command | Status | What is known |
|---|---|---|---|
| 1 | `Play` | In the app | |
| 2 | `Pause` | In the app | |
| 3 | `TogglePlayPause` | In the app | |
| 4 | `Stop` | In the app | |
| 5 | `NextTrack` | In the app | |
| 6 | `PreviousTrack` | In the app | |
| 7 | `AdvanceShuffleMode` | - | |
| 8 | `AdvanceRepeatMode` | - | |
| 9 | `BeginFastForward` | Works | Apple's player: 24 times while held. Peacock says yes and does nothing |
| 10 | `EndFastForward` | Works | Back to normal speed |
| 11 | `BeginRewind` | Works | As 9, backwards |
| 12 | `EndRewind` | Works | As 10 |
| 13 | `Rewind15Seconds` | - | |
| 14 | `FastForward15Seconds` | - | |
| 15 | `Rewind30Seconds` | - | |
| 16 | `FastForward30Seconds` | - | |
| 18 | `SkipForward` | In the app | |
| 19 | `SkipBackward` | In the app | |
| 20 | `ChangePlaybackRate` | In the app | 8, 24, 48 and 96 times, and the same backwards. `Play` ends it. No other speed: 1.5 gave 8, and 1 gave 24 (Apple's player). Peacock says yes and does nothing |
| 21 | `RateTrack` | - | |
| 22 | `LikeTrack` | - | |
| 23 | `DislikeTrack` | - | |
| 24 | `BookmarkTrack` | - | |
| 25 | `NextChapter` | No effect | Apple's player and Peacock |
| 26 | `PreviousChapter` | No effect | The same |
| 27 | `NextAlbum` | - | |
| 28 | `PreviousAlbum` | - | |
| 29 | `NextPlaylist` | - | |
| 30 | `PreviousPlaylist` | - | |
| 31 | `BanTrack` | - | |
| 32 | `AddTrackToWishList` | - | |
| 33 | `RemoveTrackFromWishList` | - | |
| 34 | `NextInContext` | No answer | Next episode. Apple's player offers it and never answers (two series), and Peacock refuses it. Tubi offers it: not tried |
| 35 | `PreviousInContext` | No answer | Previous episode. The same |
| 41 | `ResetPlaybackTimeout` | - | |
| 45 | `SeekToPlaybackPosition` | In the app | Jump to a place |
| 46 | `ChangeRepeatMode` | pyatv sends it | Repeat. The app has no button for it |
| 47 | `ChangeShuffleMode` | In the app | Shuffle |
| 48 | `SetPlaybackQueue` | Not tried | Offered by Apple Music |
| 49 | `AddNowPlayingItemToLibrary` | - | |
| 50 | `CreateRadioStation` | - | |
| 51 | `AddItemToLibrary` | - | |
| 52 | `InsertIntoPlaybackQueue` | Not tried | Add to the queue. Offered by Apple Music |
| 53 | `EnableLanguageOption` | In the app | Captions track, and the audio language (a track of type 0) |
| 54 | `DisableLanguageOption` | In the app | Captions off |
| 55 | `ReorderPlaybackQueue` | - | |
| 56 | `RemoveFromPlaybackQueue` | - | |
| 57 | `PlayItemInPlaybackQueue` | Not tried | Play an entry of the queue. Offered by Apple Music |
| 58 | `PrepareForSetQueue` | - | |
| 59 | `SetPlaybackSession` | - | |
| 60 | `PreloadPlaybackSession` | - | |
| 61 | `SetPriorityForPlaybackSession` | - | |
| 62 | `DiscardPlaybackSession` | - | |
| 63 | `Reshuffle` | - | |
| 64 | `LeaveSharedPlaybackSession` | - | |
| 65 | `PostEventNotice` | - | |
| 124 | `SetSleepTimer` | Not tried | No app seen offers it. The app's own sleep timer does not need it |
| 135 | `ChangeQueueEndAction` | - | |
| 142 | `VocalsControl` | Not tried | Apple Music Sing |
| 143 | `PrepareVocalsControl` | Not tried | Offered by Apple Music |
| 144 | `ClearUpNextQueue` | - | |
| 145 | `PerformDialogAction` | - | |
| 146 | `DelegateAccount` | - | |
| 147 | `EnhanceDialogue` | No answer | Enhance Dialogue, on or off: field 92 of the options. New in macOS 26. Apple's player does not offer it, and did not answer it, on or off (Pirates of the Caribbean, 2027-01-02) |
| 149 | `ToggleTransitions` | Not tried | New in macOS 26. By its name, the song transitions of Apple Music |

## Messages (MRP)
The connection for the remote, what plays and the sound. Needs the first PIN.

| Number | Message | Status | What is known |
|---|---|---|---|
| 0 | `Composite` | - | |
| 1 | `SendCommand` | In the app | Carries the commands above |
| 2 | `SendCommandResult` | - | |
| 4 | `SetState` | - | |
| 5 | `SetArtwork` | - | |
| 6 | `RegisterHIDDevice` | - | |
| 7 | `RegisterHIDDeviceResult` | - | |
| 8 | `LegacySendHIDEvent` | In the app | A key of a remote or keyboard. Mute is page 0x0C, usage 0xE2 |
| 10 | `SendVirtualTouchEvent` | - | |
| 11 | `Notification` | - | |
| 15 | `DeviceInfo` | - | |
| 16 | `ClientUpdatesConfig` | - | |
| 17 | `LegacyVolumeControlCapabilitiesDidChange` | - | |
| 18 | `GameController` | - | |
| 19 | `RegisterGameController` | - | |
| 20 | `RegisterGameControllerResponse` | - | |
| 21 | `UnregisterGameController` | - | |
| 22 | `RegisterForGameControllerEvents` | - | |
| 23 | `Keyboard` | - | |
| 24 | `GetKeyboardSession` | - | |
| 25 | `TextInput` | - | |
| 26 | `GetVoiceInputDevices` | - | |
| 27 | `GetVoiceInputDevicesResponse` | - | |
| 28 | `RegisterVoiceInputDevice` | In the app | Siri |
| 29 | `RegisterVoiceInputDeviceResponse` | - | |
| 30 | `SetRecordingState` | In the app | Siri |
| 31 | `SendVoiceInput` | In the app | Siri, Opus sound |
| 32 | `PlaybackQueueRequest` | In the app | Queue, artwork and tracks |
| 33 | `Transaction` | - | |
| 34 | `CryptoPairing` | - | |
| 35 | `GameControllerProperties` | - | |
| 36 | `SetReadyState` | - | |
| 37 | `DeviceInfoUpdate` | - | |
| 38 | `SetConnectionState` | - | |
| 39 | `SendButtonEvent` | - | |
| 40 | `SetHiliteMode` | Not tried | |
| 41 | `WakeDevice` | pyatv sends it | Wake |
| 42 | `Generic` | - | |
| 43 | `SendPackedVirtualTouchEvent` | - | |
| 44 | `SendLyricsEvent` | - | |
| 46 | `SetNowPlayingClient` | - | |
| 47 | `SetNowPlayingPlayer` | - | |
| 48 | `ModifyOutputContextRequest` | In the app | Speakers and AirPods |
| 49 | `GetVolume` | Works | Answered |
| 50 | `GetVolumeResult` | - | |
| 51 | `SetVolume` | In the app | Exact volume |
| 52 | `VolumeDidChange` | - | |
| 53 | `RemoveClient` | - | |
| 54 | `RemovePlayer` | - | |
| 55 | `UpdateClient` | - | |
| 56 | `UpdateContentItem` | - | |
| 57 | `UpdateContentItemArtwork` | - | |
| 58 | `UpdatePlayer` | - | |
| 59 | `PromptForRouteAuthorization` | Not tried | |
| 60 | `PromptForRouteAuthorizationResponse` | - | |
| 61 | `PresentRouteAuthorizationStatus` | - | |
| 62 | `GetVolumeControlCapabilities` | Works | Answered |
| 63 | `GetVolumeControlCapabilitiesResult` | - | |
| 64 | `VolumeControlCapabilitiesDidChange` | - | |
| 65 | `SyncOutputDevices` | - | |
| 66 | `RemoveSyncedOutputDevices` | - | |
| 67 | `RemoteTextInput` | - | |
| 68 | `GetRemoteTextInputSession` | - | |
| 69 | `RemoveFromParentGroup` | - | |
| 70 | `PlaybackSessionRequest` | Not tried | Move what plays to another device |
| 71 | `PlaybackSessionResponse` | - | |
| 72 | `SetDefaultSupportedCommands` | - | |
| 73 | `PlaybackSessionMigrateRequest` | Not tried | Move what plays to another device |
| 74 | `PlaybackSessionMigrateResponse` | - | |
| 75 | `PlaybackSessionMigrateBegin` | - | |
| 76 | `PlaybackSessionMigrateEnd` | - | |
| 77 | `UpdateActiveSystemEndpoint` | - | |
| 78 | `PlaybackSessionMigratePost` | Not tried | New in macOS 26 |
| 101 | `SetDiscoveryMode` | Not tried | |
| 102 | `UpdateSyncedEndpoints` | - | |
| 103 | `RemoveSyncedEndpoints` | - | |
| 104 | `PlayerClientProperties` | - | |
| 105 | `OriginClientProperties` | - | |
| 106 | `AudioFade` | In the app | The sleep timer's soft ending. `fadeType` 0 fades out over the time the answer gives (1000 ms), then the TV pauses what plays. 1 is fade in, accepted, effect not confirmed. See [NOTES.md](../NOTES.md) |
| 107 | `AudioFadeResponse` | - | `fadeDuration` in ms |
| 108 | `DiscoveryUpdateEndpoints` | - | |
| 109 | `DiscoveryUpdateOutputDevices` | - | |
| 110 | `SetListeningMode` | In the app | AirPods noise control |
| 120 | `ConfigureConnection` | - | |
| 121 | `CreateHostedEndpointRequest` | - | |
| 122 | `CreateHostedEndpointResponse` | - | |
| 125 | `AdjustVolume` | Refused on HDMI | Volume by a step: 1 to 3 up (small, medium, large), 4 to 6 down. Not tried with HomePods or AirPods as the speakers |
| 126 | `GetVolumeMuted` | No answer | Whether it is muted |
| 127 | `GetVolumeMutedResult` | - | |
| 128 | `MuteVolume` | Refused | Mute. The mute key works instead |
| 129 | `VolumeMutedDidChange` | - | |
| 130 | `SetConversationDetectionEnabled` | Refused | Conversation awareness |
| 131 | `PlayerClientParticipantsUpdate` | - | |
| 132 | `RequestGroupSession` | Not tried | SharePlay |
| 133 | `ConfigureConnectionService` | - | |
| 134 | `CreateApplicationConnection` | - | |
| 135 | `ApplicationConnectionProtocol` | - | |
| 136 | `InvalidateApplicationConnection` | - | |
| 137 | `MicrophoneConnectionRequest` | Not tried | New in macOS 26 |
| 138 | `MicrophoneConnectionResponse` | Not tried | New in macOS 26 |

## Sound options
Reduce Loud Sounds and Enhance Dialogue (Enhance, Enhance More), in the audio menu of Apple's player. Not for every video.

| Way | Reduce Loud Sounds | Enhance Dialogue |
|---|---|---|
| Companion | **Works**: `ToggleReduceLoudSounds` with `ReduceLoundSoundsEnabled` true or false | No name found |
| MRP | No name found | Command 147: no answer from Apple's player |
| Siri | Works: "Turn on reduce loud sounds" | "Turn on enhance dialogue": "I don't have the answer for that". tvOS has the actions `com.apple.TVPAudioVideoSettings.enableEnhanceDialog`, `disableEnhanceDialog` and `setEnhanceDialogueLevel` |
| Buttons, in the player's menu | Not tried | **Works**, in the app: see below |

- Without `ReduceLoundSoundsEnabled` the request is accepted and nothing changes.
- Seen on Family Room (tvOS 27.3), 2027-01-02, with Pirates playing: after false, Siri said "OK, I turned on Reduce Loud Sounds". After
  false and then true, with no Siri, the player's menu showed it on, where it had been off.
- The same value twice was ignored after Siri had changed the setting in between: Siri said "already turned on". So the app sends the
  opposite first, and the wanted one half a second later.
- The TV never says whether it is on: no event follows, and `SupportedActions` has only `GuideSupportedKey`.
- The TV's own Settings has Enhance Dialogue too, with the levels Off, Enhance, Enhance More and Isolate, in the tvOS 26.5 simulator's code.
- The TV's Settings app opens pages from links such as `prefs:root=ACCESSIBILITY`, and has a page named `com.apple.TVSettings.AudioVideo`.
  Whether such a link works from outside, and the name for that page, are not tried.
- The level is a setting of the TV itself in Apple's code (`AVGlobalUserSettings`, `enhanceDialogueLevel`).
- Some apps have a player of their own, with options of their own. Those need the buttons, app by app.
- Disney+ shows neither option in its player, yet `ToggleReduceLoudSounds` switches Reduce Loud Sounds there: turned off and on twice while
  Tangled played on Family Room, 2027-01-02, and noticed each time.
- Peacock is the same: no sound options found in it, and the switch was noticed each time, 2027-01-02.
- Watch TCM uses Apple's player. Its menu has Reduce Loud Sounds, and Enhance Dialogue greyed out in every film looked at, My Man
  Godfrey among them, 2027-01-02. See "What Enhance Dialogue needs" below.
- Hulu uses Apple's player. No film with Enhance Dialogue was found in it, 2027-01-02, so it is not on the app's button. The presses were
  sent once, in John Wick, with no result seen. Reduce Loud Sounds was not tried.
- Prime Video: Reduce Loud Sounds was sent off and on twice, 2027-01-02. Whether the sound changed was not noted.
- Netflix: not tried. It needs signing in on Family Room first.
- YouTube has Stable Volume and Voice Boost, one at a time. What is set stays for every video until it is changed. Not built. See
  [docs/tv/YouTube.md](tv/YouTube.md).
- Enhance Dialogue with the buttons, while a film plays in Apple's TV app: up, left 3 times, right, OK, OK opens its list, on the level that is set. Up, right, OK, OK
  does too, but only when the player's buttons were away: soon after the last time it ended on picture in picture, and the rest of the
  presses started the film over. Up 3
  times is the top, Enhance More, and 1 down from there is Enhance. Down 3 times is the bottom, Off. Then OK, and Back once to close the menu. At 0.8 seconds a press all
  three were seen to work on Family Room, 2027-01-02. The app does this in `app/devices/enhance.py`.
- Prime Video has its own Dialogue Boost: High, Medium and Off. Down twice (the first only wakes the controls, and right would then skip),
  right 5 times to the sound button, OK, right 3 times to Dialogue Boost, OK. Up 3 times is the top, Off; 1 down is Medium, 2 down is High.
  Then OK, half a second more for the other sound track to load, and Back. Off and Medium were seen to work on Family Room, 2027-01-02.
- The same presses work in Tubi: Enhance More and Off were seen to, with Black Hawk Down, 2027-01-02. Not during an ad, which has no Enhance Dialogue.
- A film without Enhance Dialogue has another menu, where the same presses choose something else. The TV does not say which kind plays.
- To test: Pirates of the Caribbean: The Curse of the Black Pearl, in Apple's app, has all of them.

### What Enhance Dialogue needs
Seen on Family Room, 2027-01-02: Pirates in Apple's TV app has it. In Watch TCM, with the same kind of player, it is greyed out. In Tubi,
Black Hawk Down began with an ad: with the sound menu open, Enhance Dialogue was missing during the ad and appeared when the film began. So
the video decides whether it is in the menu. The TV tells us nothing about it, so the rest is from the tvOS 26.5 simulator's code.

What the code looks at:

| What | Where | About |
|---|---|---|
| `isEnhanceDialogueAvailable` | `AVGlobalUserSettings`, read by the sound menu | The TV as a whole. `AudioSession` also has `currentRouteSupportsEnhanceDialogue`, so what it plays through may count |
| The audio mode is `AVAudioSessionModeMoviePlayback` | Read by the sound menu (`AVUnifiedPlayerAudioAdjustmentsMenuProvider`) | The app, which chooses its own mode |
| `isEligibleForDSPBasedEnhancedDialogue` | `AVPlayerItem`, read by the player as `hasEnhancedDialogueEligibleAudio` | The video that plays |
| "channel count %d is too high to enable" | A log line in `AudioToolbox` | The sound: too many channels rule it out |

Not known, only guessed:

- The video's own eligibility decides whether Enhance Dialogue is listed. This fits Tubi. What makes a soundtrack eligible was not found.
- Listed but greyed out, as in Watch TCM, then comes from the app or the TV and not from the film. TCM's app may not set the movie mode.
- To check: a recent film in Watch TCM. Greyed out too would point at the app.

## Where the names are
- `probes/mediaremote/output` is macOS 15.8.4, and `output/macos26` is macOS 26.2, from the M1. The newer one is used here.
- The M1 also has the tvOS 26.5 simulator, which is the Apple TV's own code. `probes/find_names.py` searches it.
