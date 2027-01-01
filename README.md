# AppleTVController

A self-hosted controller for the Apple TVs and HomePods in a house: a remote, scenes, automations,
schedules, history, and links that open on a TV. Python, with [pyatv](https://pyatv.dev) inside.

- [STATUS.md](STATUS.md): what works, how to run it, and what is left to do
- [NOTES.md](NOTES.md): what was learned about the devices and each streaming app
- [config/api.md](config/api.md) and [config/mcp.md](config/mcp.md): the API and the MCP tools

## TCM's list of current films

### From this app

`GET /api/tcm/films` gives it to anything with an API key, and the MCP tool is `tcm_films`:

```
GET /api/tcm/films?sort=a_to_z&genre=noir&q=man
Authorization: Bearer <api key>
```

All three are optional. `sort` is `recently_added` (when left out), `expiring_soon`, `new_to_old`,
`old_to_new`, `a_to_z` or `z_to_a`. Each film has its id, title, year, genres, page, and when it was added
and expires. The list is kept for an hour, and the last one is given while TCM does not answer
(`updated_at` says how old it is). The code is `app/devices/tcm.py`.

### From TCM

Watch TCM's films change all the time. TCM's own website, `https://www.tcm.com/watchtcm/films`, answers
scripts with 403, but the service behind it gives the same list without a key or a login:

```
POST https://wme-gep-graphql-prod.wme-digital.com/graphql
Content-Type: application/json
```

It is not documented anywhere by TCM, so it may change without notice. Everything here was found by
trying it on 2027-01-01, when it gave 156 films: the same ones as the website, in the same order.

```bash
curl -s https://wme-gep-graphql-prod.wme-digital.com/graphql \
  -H 'Content-Type: application/json' -d @- <<'JSON'
{
  "query": "query($q:String!){search(queryString:$q,count:500,sort:{field:\"offeringDates.startDate\",order:desc}){... on Feature{pageAlias{pagePath} title{full} releaseYear releaseDate genres offeringDates{startDate endDate}}}}",
  "variables": {"q": "brand:tcm AND offeringDates.endDate:[now TO *] AND offeringDates.startDate:[* TO now]"}
}
JSON
```

- `queryString` picks the films that can be watched now. `brand:tcm` alone gives other things too.
- `count` is how many to give: 10 when it is left out.
- `order` is `asc` or `desc`, without quotes.
- `pageAlias.pagePath` ends in the film's id: `/watchtcm/titles/72685` is *Deathtrap*, whose page is
  `https://www.tcm.com/watchtcm/titles/72685`.

The sort menu in the app, and the website's sort for each:

| Menu | `field` | `order` |
|---|---|---|
| Recently Added (what it opens with) | `offeringDates.startDate` | `desc` |
| Expiring Soon | `offeringDates.endDate` | `asc` |
| New to Old | `releaseDate` | `desc` |
| Old to New | `releaseDate` | `asc` |
| A to Z | `title.full` | `asc` |
| Z to A | `title.full` | `desc` |

On the TV, the first 10 films of Recently Added and of Z to A were compared with this and are the same.
Many films share an end date or a year, so the other orders may differ among those.

### Reaching a film on the TV

No link opens a film in the TCM app, so it is reached with the remote's buttons. The grid is five films
wide: the film in place `n`, counted from 0, is `n // 5` down and `n % 5` to the right of the first one.

1. Open `com.tcm.tcm`, close it and open it again, so that it is at its beginning. Wait 20 seconds, as its
   opening animation takes no presses.
2. Down twice to Films, then right once: this is the first film.
3. For a film far down the list, sort first: up, right, OK, down 4 to A to Z or 5 to Z to A, OK. Then left
   and down is the first film again.
4. Down and right to the film, OK for its page, OK for Play.

The app does this when it is given a `https://www.tcm.com/watchtcm/titles/ID` link, by the route with the
fewest presses, and compares the title that plays with the one asked for (`app/devices/tcm.py`). TCM needs
a TV provider sign-in first.
