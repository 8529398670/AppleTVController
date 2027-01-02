# Opening links on the TV, app by app

What each Apple TV app does with a link, and what this project does about it. Found by trying them on the
Family Room Apple TV 4K (gen 3, tvOS 27.3) with pyatv 0.18.0, up to 2027-01-01. None of it is documented by
the apps' makers, so an update can change it.

| App | Id | Takes | After the link |
|---|---|---|---|
| [Apple Music](AppleMusic.md) | `com.apple.TVMusic` | its web links | the app presses Play |
| [Disney+](DisneyPlus.md) | `com.disney.disneyplus` | its web links | profile, then it plays |
| [Hulu](Hulu.md) | `com.hulu.plus` | `hulu://`, rewritten by the app | profile, then OK on Play |
| [Netflix](Netflix.md) | `com.netflix.Netflix` | its web links | profile |
| [Peacock](Peacock.md) | `com.peacocktv.peacock` | a `deeplink` address, rewritten by the app | profile, then it plays |
| [Prime Video](PrimeVideo.md) | `com.amazon.aiv.AIVApp` | `app.primevideo.com`, looked up by the app | profile, then OK on Play |
| [Spotify](Spotify.md) | `com.spotify.client` | no link | the app searches and plays, 40 to 50 s |
| [TCM](TCM.md) | `com.tcm.tcm` | no link that opens a film | the app walks to the film and plays it, up to 90 s |
| [Tubi](Tubi.md) | `com.adrise.tubitv` | its web links | OK on Play |
| [Twitch](Twitch.md) | `tv.twitch` | no link | the app searches and opens the stream, 40 s |
| [YouTube](YouTube.md) | `com.google.ios.youtube` | `youtube://`, rewritten by the app | nothing |

[DeepLink](DeepLink.md) is an optional app that takes links over the network and plays video addresses.

Any other link is handed to the TV as it is. Installed on Family Room, with no link tried: AMC, CBS, CNN,
discovery+, ESPN, HBO Max, NBA, NBC, Pandora, Paramount+, PBS, Podcasts, SiriusXM, Spectrum TV, YouTube TV.

## True of every app

- **Open or Cancel.** The TV asks this once for each link pattern (scheme, such as `hulu://`), on each Apple
  TV and account. OK opens it, Back cancels. It does not come back once confirmed; a new Apple TV or account
  probably asks again. Until then every link sent adds another question, so send it once.
- **A link the app does not take** is refused at once: pyatv says `Open URL failed`. A link that is taken
  can still open the wrong page, or nothing ([TCM](TCM.md) does this).
- **Profiles** are chosen with the remote. Doing it automatically is not built: it would need the number of
  profiles and the place of the wanted one for each app.
- **The screensaver** takes the first press. Wake the TV before counting presses.
- **Nothing says what is on screen.** pyatv gives the installed apps, whether a keyboard is open, and the app,
  title and state of what plays. It has no screenshot and no list of running apps, so walks through menus are
  counted, and another remote used meanwhile throws the count off.

## Closing an app

There is no command for it, so it is done as a person does (`close_front` in `app/devices/apple.py`), with the
app in front:

1. Home, and wait 1.5 seconds.
2. Home twice quickly for the app switcher, and wait 2.5 seconds.
3. Left once, and wait 2 seconds. With a shorter wait the swipe is lost.
4. Swipe up from (500, 900) to (500, 100) in 250 ms. The up button closes nothing.
5. Home.

## Adding an app

1. Find its id with `GET /api/devices/{device_id}/apps`.
2. Send a web link as people copy it, then the same title in the app's own scheme. Answer Open or Cancel.
3. Try again with the app closed first, as some apps only read a link when they start.
4. A link that needs rewriting goes in `tv_link` in `app/devices/apple.py`. An app that takes none gets a file
   of its own, like `app/devices/spotify.py`.
5. Add a page here.
