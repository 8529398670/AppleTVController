# Hulu

App id `com.hulu.plus`. Code: `tv_link` in `app/devices/apple.py`, which rewrites the links.

| Link | On the TV |
|---|---|
| `https://www.hulu.com/series/NAME-UUID` | refused |
| `https://www.hulu.com/series/UUID` | refused |
| `hulu://series/UUID` | taken |

- `/movie/` and `/watch/` links are rewritten the same way, which is a guess from the series one.
- The TV asks "Open or Cancel" the first time. On Family Room it is confirmed.
- **Profiles:** a vertical list. In this house there are 5, and the wanted one is the first.
- The title's page opens after the profile. OK on Play starts it.
- It reports the title some seconds after it starts, such as `The Bear | S1 E1 - System`.

## Tried

- Family Room: a series, after Open, the profile and Play.
- Not tried: a movie or an episode, and a link pasted into the live app.
