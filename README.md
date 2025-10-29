# Stock Market Price Prediction using Machine Learning

This repository contains a Python web application that predicts and visualizes stock market prices using machine learning models and interactive dashboards (built with Flask + Dash and Plotly).

The app provides a UI to explore historical stock data, visualize trends, and generate short-term price predictions using model(s) such as LSTM, Decision Trees, Random Forests, and other algorithms included in the codebase.

## Highlights

- Web UI built with Flask and Dash
- Interactive charts and visualizations using Plotly
- Example ML models for time-series forecasting (LSTM, Random Forest, Decision Tree, SVM, etc.)
- SQLite instance database for basic user/session data (see `instance/app.db`)

## Quick start

Recommended: create and activate a Python virtual environment before installing dependencies.

1. Clone the repository (if you haven't already):

	git clone <repo-url>
	cd "Stock-Market-Price-Prediction-using-Machine-Learning"

2. Create a virtual environment (macOS / Linux):

	python3 -m venv .venv
	source .venv/bin/activate

3. Install dependencies:

	pip install --upgrade pip
	pip install -r app_new/requirements.txt

	Note: `requirements.txt` includes heavy packages like TensorFlow — use `tensorflow-cpu` if you want a smaller install.

4. Run the app (from repository root):

	python3 app_new/run.py

	The app defaults to host 127.0.0.1 and port 8050. Open http://127.0.0.1:8050 in your browser.

## Project layout (important files)

- `app/` — application package with Flask/Dash app factory, pages, and models
- `app_new/run.py` — runner script that calls the app factory and starts the server
- `app_new/requirements.txt` — Python dependencies
- `instance/app.db` — SQLite database used by the app (do not commit secrets here)
- `user.csv` — example user data (if present)

See `app/pages/` for Dash pages and `app/models.py` for model-building helpers.

## Usage notes

- Data source: the project uses Yahoo Finance (via `yfinance`) to fetch historical stock data by default. Ensure you have network access.
- Model training: some notebooks/scripts may train models locally. Training can require significant CPU/GPU and memory for LSTM/TensorFlow models.
- If you only want to run the web UI and demo charts, you can skip heavy installs (e.g., TensorFlow) as long as the app doesn't attempt to train models at runtime.

## Troubleshooting

- If you see import errors, verify the virtual environment is active and `pip install -r app_new/requirements.txt` was run inside it.
- For TensorFlow install issues on macOS, prefer a Python version supported by the TF wheel (see TensorFlow docs) and consider using `tensorflow-cpu`.
- If port 8050 is in use, start with a different port by editing `app_new/run.py` or setting the `PORT` environment variable and modify the call accordingly.

## Contributing

Contributions are welcome. Steps:

1. Fork the repo
2. Create a branch for your feature/fix
3. Open a pull request with a description and minimal repro steps

## License & Contact

This project currently does not include an explicit license file. Add one (for example, MIT) if you intend to make the code public.

For questions: open an issue in the repository with details and logs.

---

Files changed: updated README.md for a clearer project overview, quickstart, and troubleshooting.
