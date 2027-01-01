# Apple Music

App id `com.apple.TVMusic`. Code: `opens_music` and `_start_opened` in `app/devices/hub.py`. Links are handed over
as they are.

- Takes `https://music.apple.com/...`. An album, playlist or song opens its page and waits there.
- If nothing plays after 6 seconds, the app sends OK, which presses the page's own Play. The remote's play button
  would start a station instead.
- An artist's page has no Play of its own, so nothing is pressed.
- Shuffle is switched on once it plays, as only what plays can be shuffled, and then it goes on to the next song.
- It reports title, artist, album, artwork, the place in the queue and the next songs.

## Tried

- An album on every HomePod and both TVs, started with OK and shuffled.
- A second TV joining was about 0.7 s apart, with no drift. Lyrics showed on both once Music had played on Family
  Room. Before that the one that joined showed album art.
