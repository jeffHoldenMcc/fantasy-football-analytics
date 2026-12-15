# Fantasy Football Analytics
Jeff Holden, Introduction to Data Science. A Streamlit dashboard for comparing recorded workload and scoring trends. The app downloads both weekly CSVs from nflverse on first use. No API keys are needed.

## Downloads and backup files
Keep data_source.py and both CSV files beside app.py. Each season downloads independently. Successful downloads are validated and cached in memory for one hour. Hosting restarts can clear the cache. If a download fails or fails validation, that season uses its bundled CSV and displays a warning. The app checks again on the next interaction after five minutes. Use Refresh data in the sidebar to retry both immediately. Refresh clears the shared cache and leaves the local files unchanged.

The sidebar identifies each source and shows the successful download time in UTC. Open Data preparation for counts and links. The default is the latest consecutive complete regular season week shared by both seasons. The [nflverse schedule](https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv) must have both scores for every matchup and the weekly file must include both teams for each matchup. This accounts for bye weeks. Offline mode uses the prevalidated snapshots. Select Week 13 in Through week to follow the original slides. Corrections to earlier weeks may affect the numbers.

## Local launch
Unzip the project. Open a terminal inside the folder containing app.py. Use Python 3.12 and run these commands on a Mac.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python test_app.py
python test_sources.py
python test_cleaning.py
python -m streamlit run app.py
```

Open http://localhost:8501 in a browser if needed. Keep the terminal open. Stop the server with Control+C. On Windows create the environment with py -3.12 -m venv .venv and activate with .venv\Scripts\activate in Command Prompt.

## Publish on Streamlit Community Cloud
1. Sign in at https://github.com/new. Create a repository such as fantasy-football-analytics. Only publish files you intend to share.
2. Use Add file, then Upload files. Upload the extracted files at the repository root. Confirm that app.py, analysis.py, data_source.py, 2025.csv, 2026.csv and requirements.txt sit together. Include prepare.py, test_sources.py, test_cleaning.py, test_app.py, README.md and .streamlit/config.toml. Do not upload your virtual environment or the ZIP itself.
3. If Finder hides .streamlit, press Command+Shift+period. If the configuration is missing after upload, use Add file, then Create new file. Name it .streamlit/config.toml and paste the supplied TOML contents. Commit the changes.
4. Visit https://share.streamlit.io and connect the GitHub account. Choose Create app, then the GitHub deployment option. Choose the repository, branch (usually main) and app.py. In Advanced settings select Python 3.12. Deploy.
5. Open the app and confirm its sharing settings allow the instructor to view it. Test the streamlit.app URL in a signed-out private window. Check both players, switch to Carries and open Year over year. Paste that tested URL into Canvas submission comments.
6. Record the working app with your webcam and audio. Keep the local copy running as a backup. Submit your MP4 or unlocked recording link and the slide PDF alongside the app URL.

Official guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Data and reproducibility
[nflverse Player Summary Stats](https://github.com/nflverse/nflverse-data/releases/tag/stats_player), retrieved December 11, 2026. The included CSV files are filtered extracts with fantasy_points_ppr renamed ppr and player_display_name renamed player. Credit nflverse and its data providers when sharing. See the upstream release for attribution and terms.

Raw inputs [2025](https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_2025.csv) and [2026](https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_2026.csv) may receive corrections. To rebuild from downloaded copies run:

```bash
python prepare.py stats_player_week_2025.csv stats_player_week_2026.csv
```

This replaces the two extracts using the latest schedule. On December 15, the 2026 nflverse file contained 14,419 rows and 150 columns. The Week 13 demo retains 4,327 rows from 601 players at four positions. Of these players, 373 had six recorded games or more, including 99 running backs.

## Data preparation
Chapter 6 covers profiling, filtering, conversion, missing values, duplicates and outliers. The dashboard profiles the input before selecting 15 fields. It preserves source files and keeps unknown statistics missing. A missing carry count prevents a complete average for that window but leaves the player's scoring available. Negative points are valid. Fractional or negative event counts become missing. Copies that agree can be combined. Ambiguous identities, unmatched games and conflicting player weeks are set aside for review. The review CSV includes the selected source fields and reason. Filters for position, weeks and games are separate from data quality checks.

Chapter 7 covers combining tables and calculating summaries. A schedule join verifies matchups on live downloads. Local extracts already cover completed weeks. Grouping by player ID after sorting by week produces per-game and recent averages. The Data preparation tab reports counts before position and team selection.

## Methods
Season means include recent games. All recent windows use recorded player weeks. Missing rows do not establish playing status. Ranking uses recent minus season PPR. Workload uses carries for RB, targets for WR and TE, and passing attempts for QB. The board flags aligned changes in scoring and workload in either direction. Small changes may be noise. The historical comparison matches player IDs at the same cutoff. Sample standard deviation describes scoring variability. Touchdown share uses 4 points per passing TD and 6 per rushing or receiving TD, divided by positive PPR totals.

To check whether a single game drives a trend, compare the same players using three and five recent games. Then compare their workloads through the same week in both years. These comparisons describe observed changes and cannot establish their cause.
