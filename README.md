# 🚌 College Students Commuting Expenses Tracker

A Streamlit app for logging and analysing daily commuting costs.

## Features
- Log expenses: date, transport mode, route, purpose, trips and fare
- Monthly budget with progress bar and overspending warnings
- Dashboard: totals, average per day, spending by mode/purpose, daily and monthly trends, top routes
- Records table with filters and delete
- CSV backup download and restore
- Selectable currency

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Create a GitHub repo and upload `app.py`, `requirements.txt` and `README.md`.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **Create app**, pick your repo and branch, set the main file to `app.py`, then **Deploy**.

## Note on data storage
Records are kept in the session and saved to `expenses.csv`. On Streamlit Community Cloud
the filesystem is temporary, so the file can be wiped when the app restarts. Use the
sidebar **Download all data** button for backups and **Restore from CSV** to reload them.
