# YouTube

App id `com.google.ios.youtube`. Code: `tv_link` in `app/devices/apple.py`, which rewrites the links.

Its app refuses `https` links and takes the same address with `youtube://`:

| Link | Sent to the TV |
|---|---|
| `https://www.youtube.com/watch?v=ID` | `youtube://www.youtube.com/watch?v=ID` |
| `https://youtu.be/ID` | `youtube://www.youtube.com/watch?v=ID` |
| `https://www.youtube.com/shorts/ID` or `/live/ID` | `youtube://www.youtube.com/watch?v=ID` |

- Anything after the `?`, such as a start time, is kept.
- `m.youtube.com` and `music.youtube.com` links are rewritten too.
- It reports a title, channel and position, but no artwork.

## Tried

- Family Room: video links.
