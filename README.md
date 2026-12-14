# Darts WM 2027 calendar (Apple Calendar subscription)

Source: https://www.darts1.de/dart-wm/dart-wm-startzeiten.php (schedule, start times, results).

Files
- darts-wm-2027.ics         all 127 matches
- darts-wm-2027-de-at.ics   only matches where a German/Austrian is (or could be) playing
- schedule.json             parsed schedule (written by the updater)
- matches.json              player roster + seeds (static, from the official draw; do not delete)
- update_from_darts1.py     reads the darts1.de page -> schedule.json (aborts if it doesn't parse to 127 matches)
- build_ics.py              schedule.json -> the two .ics files
- .github/workflows/update.yml   runs both twice a day (05:30 and 17:00 UTC) and commits the result
- tests/                    sample page used to test the parser

Setup (once): repo Settings -> Pages -> branch main / root; Actions -> "update-darts-calendar" -> Run workflow.
Subscribe in Apple Calendar: File -> New Calendar Subscription -> webcal://<name>.github.io/<repo>/darts-wm-2027.ics

Title legend: flag = German / Austrian player (NAME in capitals); flag + "?" = a German/Austrian could be playing
once earlier matches are decided; no flag = no German/Austrian. "A / B" = winner of A v B not decided yet.
