# INIX AI Pro

Brand-new standalone AI chatbot website with **Login / Sign Up authentication**, **Free MongoDB Atlas** persistence, and a **PyTorch CPU Transformer** backend.

This project is completely separate from the existing `INIX-AI` folder.

## Connect Free MongoDB Atlas (Safely)

Run the included setup helper (your connection string is hidden while typing and saved locally to `.env`, which is gitignored):

```bash
python setup_mongodb.py
```

Or copy `.env.example` to `.env` and fill in:

```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=inix_ai_pro
```

## Run Locally (WSL Ubuntu)

```bash
bash run_wsl.sh
```

Open **http://127.0.0.1:8001/app/login.html** in your browser.

## Deploy Free on Render

Push this folder to a new GitHub repo, then in Render choose **New + → Blueprint** (uses `render.yaml` + `Dockerfile`). Set `MONGODB_URI` in Render's **Environment** tab.
