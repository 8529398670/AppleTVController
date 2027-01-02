# Disney+

App id `com.disney.disneyplus`. Links are handed over as they are.

- Takes `https://www.disneyplus.com/browse/entity-ID`.
- **Profiles:** in a row, starting on the first one. In this house there are 4 and the wanted one is the first, so
  one OK is enough. Set for each TV on the Devices screen ("Disney+ profile"), and off until then. `app/devices/disney.py`
  then answers the question after a link. After the profiles come "Link Profile", a temporary one for Hulu, and "Add
  Profile", so do not count from the right.
- A movie plays by itself after the profile.
- It reports the title and state, some seconds after it starts.
- **When it asks:** only when it was closed. The question shows 6 seconds after Disney+ comes to the front, and an OK before that
  is lost. Open already, it goes straight to the movie, where an OK would pause it.
- **Telling them apart:** the TV lists a player for Disney+ only once it is past the question, 2 seconds after the OK.

## Tried

- Family Room: a movie link, then OK for the profile, and it played.
- Family Room, 2027-01-02, an Up Next link for Moana, chosen by itself. Closed: one OK 8 seconds after it came to the front, and it
  played 16 seconds after the link. Open: nothing pressed, and it played after 12.
- Not tried: any profile but the first, and the other TVs.
