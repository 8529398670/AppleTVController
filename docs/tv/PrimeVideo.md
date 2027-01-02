# Prime Video

App id `com.amazon.aiv.AIVApp`. Code: `app/devices/prime.py`.

Links work as copied from a browser or shared from the phone app. The Apple TV app takes only the second kind,
so the app finds the title's long id (its gti) and rewrites the link.

| Link | On the TV |
|---|---|
| `https://www.primevideo.com/detail/ID` | refused |
| `https://app.primevideo.com/detail?gti=amzn1.dv.gti.UUID` | taken |

- **Finding the gti:** the title's page on `www.primevideo.com/detail/ID` has it as `"pageTitleId"`. That site
  knows `amazon.com`'s video ids too, whose own pages do not say it as plainly.
- **Profiles:** a vertical list. In this house there are 2, and the wanted one is the first.
- The title's page opens after the profile. OK on Play starts it.
- It reports that it plays, a preview included, but no title.

## Sound options

Dialogue Boost, in its sound menu, is High, Medium or Off. The app sets it with the remote's buttons (`app/devices/enhance.py`), from the
same button on the Remote screen that is Enhance Dialogue for Apple's player. The presses are under "Sound options" in
[docs/COMMANDS.md](../COMMANDS.md).

## Tried

- Family Room: a series, after OK for the profile and OK on Play.
- Not tried: a link pasted into the live app.
