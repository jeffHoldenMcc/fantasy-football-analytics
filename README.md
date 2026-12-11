# Fantasy Football Analytics
Jeff Holden, Introduction to Data Science. A Streamlit dashboard for identifying breakout candidates and regression risks. The app downloads both weekly CSVs from nflverse on first use. No API keys are needed.

## Downloads and backup files
Keep data_source.py and both CSV files beside app.py. Each season downloads independently. Successful downloads are validated and cached in memory for 24 hours. Hosting restarts can clear the cache. If a download fails or fails validation, that season uses its bundled CSV and displays a warning. The app checks again on the next interaction after five minutes. Use Refresh data in the sidebar to retry both immediately. Refresh clears the shared cache and leaves the local files unchanged.

The sidebar identifies each source and shows the successful download time in UTC. Open Source and preparation for counts and links. The 2026 cutoff remains Week 13. The 2025 comparison also ends at Week 13, while training uses Weeks 1 through 18. Corrections to earlier weeks may affect the numbers. The model cache uses both input tables, so revised data triggers retraining.

## Local launch
Unzip the project. Open a terminal inside the folder containing app.py. Use Python 3.12 and run these commands on a Mac.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python test_app.py
python test_sources.py
python -m streamlit run app.py
```

Open http://localhost:8501 in a browser if needed. Keep the terminal open. Stop the server with Control+C. On Windows create the environment with py -3.12 -m venv .venv and activate with .venv\Scripts\activate in Command Prompt.

## Publish on Streamlit Community Cloud
1. Sign in at https://github.com/new. Create a repository such as fantasy-football-analytics. Only publish files you intend to share.
2. Use Add file, then Upload files. Upload the extracted files at the repository root. Confirm that app.py, analysis.py, data_source.py, model.py, 2025.csv, 2026.csv and requirements.txt sit together. Include prepare.py, test_sources.py, test_app.py, README.md and .streamlit/config.toml. Do not upload your virtual environment or the ZIP itself.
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

This replaces the two extracts. Retain the supplied files for the exact presentation. Of 19,422 rows in 2025, 18,540 were regular season, with 6,041 at the four positions. For 2026, 13,455 rows by 150 variables included 69 records from one Week 14 game. Weeks 1 through 13 yielded 13,386 records. The four positions retained 4,327 observations from 601 players. With at least six recorded games, 373 qualified, including 99 running backs.

## Methods
Season means include recent games. All recent windows use recorded player weeks. Missing rows do not establish playing status. Ranking uses recent minus season PPR. Workload uses carries for RB, targets for WR and TE, and passing attempts for QB. The board flags aligned changes in scoring and workload in either direction. Small changes may be noise. The historical comparison matches player IDs at the same cutoff. Sample standard deviation describes scoring variability. Touchdown share uses 4 points per passing TD and 6 per rushing or receiving TD, divided by positive PPR totals.

The exploratory regularized logistic regression uses running backs only. Each example includes at least six recorded games and three subsequent observations in the same season. The label is 1 when the next three average at least 3 PPR above the mean at that cutoff. This is a project definition. Seven inputs use only information available through the cutoff. Training fits the scaler and classifier on 606 overlapping 2025 windows. The held-out 2026 sample contains 197 windows with 58 positives. AUC 0.577 shows weak separation. Mean squared probability error (Brier) was 0.2109 versus 0.2095 for predicting the training rate each time. Examples overlap and players recur. Requiring subsequent appearances introduces selection bias. Scores are exploratory and do not estimate the chance of beating another player.
