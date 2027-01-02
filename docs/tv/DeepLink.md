# DeepLink

App id `com.celerity.DeepLink`, called "TV Deeplinks" on TestFlight. A free beta by someone else, not part of this
project: a small web server on the Apple TV that opens the links it is sent, with a video player of its own.
Found by trying it on Family Room (tvOS 27.3), 2027-01-01. This project does not use it yet.

## Installing it

1. Install TestFlight on the Apple TV, and on an iPhone or iPad with the same Apple account.
2. Open https://testflight.apple.com/join/7jcRh9fo on the iPhone or iPad and join the beta.
3. Install it from TestFlight on the Apple TV, and open it. Its address is at the top of its screen.

Its maker's pages: https://celerityapps.com/deeplinks and https://celerityapps.com/deeplinks/docs.

## What it adds

- **Plays a video from its address**, such as an `.m3u8` stream, in its own player. Its maker lists MP4, MOV and M3U.
- **Anything that can open a web address can use it**: Shortcuts, a script, a browser. Nothing has to be paired.
- **Keeps links under a name**, which can be opened by that name.

It does not open what an app refuses. Of 14 forms of link for Twitch and
Spotify, sent with `POST`, none opened.

## Sending it a link

Port 80 on the Apple TV, and JSON:

```bash
curl -H 'Content-Type: application/json' -d '{"target":"youtube://www.youtube.com/watch?v=aqz-KE-bpKQ"}' http://APPLE-TV-ADDRESS/open
```

| Request | What it does |
|---|---|
| `POST /open` with `target`, or `GET /open?target=LINK` | Opens a link and adds it to the list |
| `GET /open?name=NAME` | Opens a saved link. 404 when there is none by that name |
| `GET /history` | The list. `successfullyOpened` says whether each one opened |
| `POST /update` with `originalTarget`, `targetUrlString`, `displayName` and the rest of its settings | Changes a saved link |
| `DELETE /history` with `targetUrlString` | Removes a link from the list |

## Good to know

- **It answers only while it is on the screen.** After it has opened another app, connections are refused. Launch it
  first, by pyatv or this app, and give it 2 to 3 seconds.
- **200 is not proof.** `/open` also says "success" for a link nothing opened. Read `/history`.
- **Do not percent-encode the link** in `GET /open?target=`: it is not decoded, and nothing opens. Use `POST`.
- **There is no password.** Anyone on the same network can open links on the TV and read the list while it is open.
- A stream sent with `GET` was only listed. It played when sent with `POST`, after `/update` had set its `playLocal` to
  true. Which of the two made the difference was not tried.
- Not tried: opening a saved link by its name, MP4 and MOV files, and its Shortcuts actions.
