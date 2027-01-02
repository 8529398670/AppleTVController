# AppleTVController

A self-hosted controller for the Apple TVs and HomePods in a house: a remote, scenes, automations,
schedules, history, and links that open on a TV. Python, with [pyatv](https://pyatv.dev) inside.

- [STATUS.md](STATUS.md): what works, how to run it, and what is left to do
- [TODO.md](TODO.md): replacing pyatv with our own code
- [docs/tv](docs/tv/README.md): what each TV app does with a link, one page for each app
- [NOTES.md](NOTES.md): what was learned about the devices
- [docs/COMMANDS.md](docs/COMMANDS.md): every command an Apple TV takes that we know of, and whether it was tried
- [config/api.md](config/api.md) and [config/mcp.md](config/mcp.md): the API and the MCP tools

## Optional: an Apple TV in another house, through Tailscale
An Apple TV can be controlled from a server that is somewhere else, with no port open on either side.

1. Install the Tailscale app on the Apple TV, sign it in to the same tailnet as the server, and leave **Exit Node** at None. An exit
   node that is gone takes the TV's internet away.
2. On the Devices page press **Add by address** and type the address Tailscale shows on the TV (100.x.y.z).
3. Pair it. Somebody has to read the codes off the TV.

HomePods cannot run Tailscale. A TV already added at home stays as it is; the same TV is not added twice.

## Optional: the DeepLink app

[DeepLink](https://testflight.apple.com/join/7jcRh9fo) is a free TestFlight beta for the Apple TV, made by
[someone else](https://celerityapps.com/deeplinks). It opens links and plays video addresses sent to it over the
network. Nothing here needs it, and this project does not use it yet. [docs/tv/DeepLink.md](docs/tv/DeepLink.md) has how to
install it, what it takes, and its limits: it has no password, and it answers only while it is on the screen.

## TCM's list of current films

`GET /api/tcm/films` (MCP tool `tcm_films`) gives the films on Watch TCM now to anything with an API key.
[docs/tv/TCM.md](docs/tv/TCM.md) has how to use it, the service behind it, and how a film is reached on the TV.
