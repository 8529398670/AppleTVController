# Peacock

App id `com.peacocktv.peacock`. Code: `tv_link` in `app/devices/apple.py`, which rewrites the links.

Its app takes `https://www.peacocktv.com/deeplink?deeplinkData=` followed by url-encoded JSON:

```json
{"pvid":"UUID","type":"PROGRAMME","action":"PLAY"}
```

The id is the last part of a movie's or an episode's web address:

- `https://www.peacocktv.com/watch-online/movies/the-bishops-wife/079d9e78-4a0a-393e-889c-e13a0ec5bfcd`
- `https://www.peacocktv.com/watch/asset/tv/SHOW/ID/seasons/1/episodes/NAME/UUID`

Then:

- **Profiles:** a vertical list. In this house there are 5, and the wanted one is the first.
- The title plays by itself after the profile. A free one starts with an ad.
- **Asking to subscribe:** it sometimes does when it opens, before the profiles. Right once, then OK on "Not right
  now". Nothing reports that it is showing, so the app cannot answer it.
- A title that is not in the plan is refused by Peacock itself, after the profile.
- A whole series has a number for an id, not a UUID. Its link is sent as it is.
- It reports the title and state.

## Tried

- Family Room: a free movie (*The Bishop's Wife*) and a free episode, each after the profile.
- Not tried: a link to a whole series, and a link pasted into the live app.
