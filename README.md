# Darts WM 2027 calendar (Apple Calendar subscription)

Files
- darts-wm-2027.ics        all matches + placeholders for later sessions
- darts-wm-2027-de-at.ics  only matches with German / Austrian players
- matches.json             the data (draw, results, order of play)
- build_ics.py             matches.json -> .ics
- update_matches.py        daily scraper (DartsKing Live) -> matches.json
- .github/workflows/update.yml   runs both twice a day on GitHub

## Make it a real subscription (about 5 minutes, free)
1. Create a new PUBLIC GitHub repo, e.g. `darts-wm`, and upload all files (keep the folder structure).
2. Repo -> Settings -> Pages -> Source: "Deploy from a branch", branch `main`, folder `/ (root)`.
3. Repo -> Actions -> "update-darts-calendar" -> Run workflow (first test run; check it is green).
4. In Apple Calendar: File -> New Calendar Subscription... and paste
   `webcal://<your-github-name>.github.io/darts-wm/darts-wm-2027.ics`
   (iPhone: Settings -> Calendar -> Accounts -> Add Account -> Other -> Add Subscribed Calendar).
   Auto-refresh: set to "Every hour" or "Every day".

If the workflow turns red, the source page changed: GitHub emails you, the old calendar stays online,
and you can ask Claude to re-sync matches.json from current sources.
