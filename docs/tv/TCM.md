# Watch TCM

App id `com.tcm.tcm`. Code: `app/devices/tcm.py`, `app/routes/tcm.py`. Needs a TV provider sign-in on the TV.

Give the app a film's page, `https://www.tcm.com/watchtcm/titles/ID`. No link opens a film in TCM's app, so the
film's place is looked up in the current list and the remote goes there and plays it. It takes up to a minute
and a half, restarts TCM, and the TV's remote must be left alone meanwhile. The title that plays is compared
with the one asked for.

## Links tried

| Link | Result |
|---|---|
| Every `tcm.com` web address tried, with and without `www` | refused |
| `watchtcm://titles/ID` | refused |
| `tcm://` followed by `titles/ID`, `title/ID`, `watchtcm/titles/ID`, `www.tcm.com/watchtcm/titles/ID`, `movie/ID` or `play/ID` | taken, but opens TCM and no film |

Closing TCM first made no difference for the three forms tried that way: `titles/ID`, `title/ID` and
`watchtcm/titles/ID`.

## The list of current films, from this app

The films change all the time. `GET /api/tcm/films` gives the list to anything with an API key, and the MCP
tool is `tcm_films`:

```
GET /api/tcm/films?sort=a_to_z&genre=noir&q=man
Authorization: Bearer <api key>
```

All three are optional. `sort` is `recently_added` (when left out), `expiring_soon`, `new_to_old`,
`old_to_new`, `a_to_z` or `z_to_a`. Each film has its id, title, year, genres, page, and when it was added
and expires. The list is kept for an hour, and the last one is given while TCM does not answer
(`updated_at` says how old it is).

## The list of current films, from TCM

TCM's website, `https://www.tcm.com/watchtcm/films`, answers scripts with 403, but the service behind it gives
the same list without a key or a login:

```
POST https://wme-gep-graphql-prod.wme-digital.com/graphql
Content-Type: application/json
```

TCM does not document it, so it may change without notice. On 2027-01-01 it gave 156 films: the same ones as
the website, in the same order.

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

## The sort menu

The sort menu in the app, in its order, and the service's sort for each:

| Menu | `field` | `order` |
|---|---|---|
| Recently Added (what it opens with) | `offeringDates.startDate` | `desc` |
| Expiring Soon | `offeringDates.endDate` | `asc` |
| New to Old | `releaseDate` | `desc` |
| Old to New | `releaseDate` | `asc` |
| A to Z | `title.full` | `asc` |
| Z to A | `title.full` | `desc` |

The first 10 films of Recently Added and of Z to A were compared with the TV and are the same. A to Z led to
the right film. Many films share an end date or a year, so the other orders may differ among those, and the
walk does not use them. There is a genre menu too, which it does not use either.

## The walk

The grid is five films wide: the film in place `n`, counted from 0, is `n // 5` down and `n % 5` to the right of
the first one.

1. Open TCM, close it and open it again, so that it is at its beginning. Wait 20 seconds, as its opening
   animation takes no presses.
2. Down twice to Films, then right once: this is the first film.
3. For a film far down the list, sort first: up, right, OK, down 4 to A to Z or 5 to Z to A, OK. Then left
   and down is the first film again.
4. Down and right to the film, OK for its page, OK for Play.

Of Recently Added, A to Z and Z to A, the one with the fewest presses is used. When TCM moves something, the
constants at the top of `app/devices/tcm.py` and the presses in `watch()` are what to change.

## Tried

- Family Room: *Deathtrap*, *The Testament of Dr. Mabuse*, *The Shop Around the Corner* and *Air Force*, the
  last with the live app's own code in 67 seconds.
- Not tried: a link pasted on the Remote screen, and Master Bedroom.
