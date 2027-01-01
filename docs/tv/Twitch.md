# Twitch

App id `tv.twitch`. Code: `app/devices/twitch.py`. Needs Twitch signed in on the TV.

Give the app a channel's link, `https://www.twitch.tv/name`. Twitch's Apple TV app takes no links: the web
addresses, the `twitch://` ones it documents for phones and every guess were refused. So the channel is looked
up in Twitch's search and the first result opened. It takes about 40 seconds, and the TV's remote must be left
alone meanwhile.

## The walk

1. Back, Home, then open Twitch.
2. Up to its top row, all the way left, and 3 right: Search. The gear after it is Settings.
3. OK for the search page, OK again for the keyboard. Down from the box is the list of recent searches.
4. Type the channel, and read it back to check it.
5. From the letter A, 3 down and 1 right: the keyboard's search key. OK.
6. Right 1 and OK, then OK on the first result.

When Twitch moves something, `SEARCH_TAB` and the presses in `watch()` are what to change.

## Good to know

- A channel that is not live ends at its page.
- Links to a video, or to Twitch's own pages such as `/directory`, are not channels and are not looked up.
- The stream's sound stays on its TV unless a sound was chosen, so music on the HomePods goes on.
- It also works as an app step in a scene.

## Tried

- Family Room: searching for a channel and opening its stream.
- Not tried: Master Bedroom.
