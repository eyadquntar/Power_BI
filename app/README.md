# Hotel Booking Demand: interactive dashboard

Streamlit and Plotly app for Data Visualization, Stage 2.

## Run on your computer

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    streamlit run app.py

## Put it online (Streamlit Community Cloud)

1. Create a new public GitHub repository and upload everything inside this folder, including `data`, `views` and `.streamlit`.
   `app.py` must be at the top level of the repository.
2. Sign in at https://share.streamlit.io with that GitHub account.
3. Choose **Create app**, pick the repository, set the main file to `app.py`, open **Advanced settings**, choose Python 3.12, then deploy.
4. Open the public link in a private browser window to confirm it works without signing in.

## Files

| File | Purpose |
|---|---|
| `app.py` | Page menu and sidebar filters |
| `common.py` | Colours, data loading, chart helpers |
| `data_prep.py` | Stage 1 cleaning; creates `data/bookings_clean.parquet` |
| `views/overview.py` | Linked overview |
| `views/stage1.py` | Stage 1 charts made interactive |
| `views/eyad.py`, `views/owais.py`, `views/shahd.py` | Individual components |

To rebuild the data: `python data_prep.py path/to/hotel_bookings.csv`
