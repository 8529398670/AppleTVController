# Spotify

App id `com.spotify.client`. Code: `app/devices/spotify.py`. Needs Spotify signed in on the TV.

Give the app a link to an album, artist, track, playlist, show or episode. Spotify's Apple TV app takes no
links, so the name is looked up on Spotify's public pages, typed into Spotify's search, and the first result
played. It takes about 40 to 50 seconds, and the TV's remote must be left alone meanwhile.

## Links tried

All refused, signed in or not, from Home or not: `spotify:`, `spotify://`, `spotify:album:ID`,
`spotify:?uri=spotify:album:ID&play=true` and the web address. Typing a playlist's id or `spotify:playlist:ID`
into Spotify's search finds nothing.

## Looking up the name

- `https://open.spotify.com/oembed?url=https://open.spotify.com/KIND/ID` gives the title, without a key.
- The page's `og:description` says who made an album, track or episode, which makes the search more exact.
  Spotify leaves that out for a whole browser's user agent, so a short one is sent (`app/devices/page.py`).

## The walk

1. Open Spotify. Up to its top row, all the way right to the account, then 2 left: Search. It is counted from
   the right because what plays now comes and goes on the left.
2. OK opens the keyboard, which the TV reports. If it did not open, press Back and try again, up to 3 times.
3. Type the name, and read it back to check it.
4. Down 1 to the kinds of result, left to All, right 1, OK. Spotify puts the kind that fits the search best
   right after All, and the order of the others changes with the search.
5. Down and left to the first result, OK for its page, OK for Play.

When Spotify moves something, `SEARCH_FROM_RIGHT` and the presses in `watch()` are what to change.

## Limits

- The TV cannot be given the exact id, so a playlist with a common name can turn out to be someone else's.
- A playlist named with only an emoji is not found, and a private one cannot be looked up.

## Tried

- Family Room: a playlist and a track.
- Not tried: an artist, a show or an episode, and Master Bedroom.
