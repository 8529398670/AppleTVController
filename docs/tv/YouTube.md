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

## Sound options

YouTube has its own, in place of Apple's Reduce Loud Sounds and Enhance Dialogue: Stable Volume and Voice Boost.

- Only one of them can be on at a time.
- It is a setting of the YouTube app, not of a video: once set, it stays that way for every video until it is changed.
- Setting it from here is not built.

## Tried

- Family Room: video links.
