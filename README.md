# AppleTVController

A self-hosted controller for the Apple TVs and HomePods in a house: a remote, scenes, automations,
schedules, history, and links that open on a TV. Python, with [pyatv](https://pyatv.dev) inside.

- [STATUS.md](STATUS.md): what works, how to run it, and what is left to do
- [TODO.md](TODO.md): replacing pyatv with our own code
- [docs/tv](docs/tv/README.md): what each TV app does with a link, one page for each app
- [NOTES.md](NOTES.md): what was learned about the devices
- [config/api.md](config/api.md) and [config/mcp.md](config/mcp.md): the API and the MCP tools

## Optional: the DeepLink app

[DeepLink](https://testflight.apple.com/join/7jcRh9fo) is a free TestFlight beta for the Apple TV, made by
[someone else](https://celerityapps.com/deeplinks). It opens links and plays video addresses sent to it over the
network. Nothing here needs it, and this project does not use it yet. [docs/tv/DeepLink.md](docs/tv/DeepLink.md) has how to
install it, what it takes, and its limits: it has no password, and it answers only while it is on the screen.

## TCM's list of current films

`GET /api/tcm/films` (MCP tool `tcm_films`) gives the films on Watch TCM now to anything with an API key.
[docs/tv/TCM.md](docs/tv/TCM.md) has how to use it, the service behind it, and how a film is reached on the TV.
