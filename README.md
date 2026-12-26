# The Squad Eleven Cricket Club website

Live at **https://squadelevencc.github.io**

- `/` home page: latest result, season record, top performers, recent matches, plus club info from `site.json`
- `/squad/` every player, with a full page for each one (`squad.html`)
- `/matches/` fixtures (upcoming games) and results, the season record and recent form (`/results/` forwards here)
- `/stats/` top run scorers and wicket takers, and the batting, bowling and fielding tables
  (both pages are built from `results.html`)
- `/about/` the club's story, club roles and board of directors (`about.html`)
- `/update.html` the page with the **Squad Eleven Update** button (not linked from the site)

## Updating the stats (after each match, about 1 minute)

1. Open any CricClubs page, e.g. cricclubs.com/MichCA, and click **Squad Eleven Update** in your bookmarks bar.
2. Click **Open GitHub upload** in the box, drag in `squad-data.json`, click **Commit changes**.
3. About a minute later the whole site is updated.

New bookmark needed? Open https://squadelevencc.github.io/update.html and drag the button to your bookmarks bar.

## Changing the club details

Edit `site.json` on GitHub (pencil icon). Sections appear only once they're filled in.

| Field | What it does |
|---|---|
| `tagline` | One line under the team name. Empty = an automatic line about your leagues. |
| `about` | The club story, a list of paragraphs. The first one also appears on the home page. |
| `roles` | Club roles on the About page, e.g. `{"role": "Training Coach", "name": "Brooke Shears"}`. Use `"note"` instead of a name for something like "Varies by tournament". |
| `founders` | Founders, shown first on the About page, a list of names. |
| `board` | Board of directors, a list of names. |
| `team_photo` | e.g. `"images/team.jpg"` after uploading the photo into the `images` folder. |
| `sponsors` | e.g. `[{"name": "Andhra Cafe", "logo": "images/andhra.png", "url": "https://..."}]` |
| `contact` | `email`, `whatsapp` (number or link), `join_link` (e.g. a Google Form), `instagram`, `facebook`, `youtube`. Turns on the "Get in touch" band and footer links. |

Photos and logos go in the `images` folder (Add file → Upload files, inside that folder).

## Changing what the stats read

`config.json`: `sources` (CricClubs links), `team_aliases` (ways the team is named on CricClubs),
`seasons_from`. After changing `sources` or `team_aliases`, drag the update button to your bookmarks
bar again, because the button carries these settings.

## How it works

- `bookmarklet.js` collects Squad Eleven scorecards in your browser (CricClubs blocks servers).
- Uploading `squad-data.json` runs the workflow: `import_bundle.py` saves the scorecards into `data/`,
  `build.py` builds the site into `site/` (`home.html` + `home_data.py` for the home page,
  `squad.html` for the squad, `results.html` for the Matches and Stats pages, `update.html` for the button page), and GitHub Pages publishes it.
