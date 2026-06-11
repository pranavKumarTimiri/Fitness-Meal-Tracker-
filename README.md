# ⚡ FitTrack — Fitness & Meal Tracker

A full-stack health app to log meals and workouts, track calories, and visualize weekly progress.

Built with **Python + Flask + SQLite** (backend) and **React** (frontend).

---

## 🗂️ Project Structure

```
fitness-tracker/
├── backend/                    ← Python Flask REST API
│   ├── app.py                  ← Main server (all routes + DB setup)
│   └── requirements.txt        ← Python dependencies
│
├── frontend/                   ← React app (port 3000)
│   ├── public/
│   │   └── index.html
│   └── src/
│       ├── api/index.js        ← Axios API helpers
│       ├── context/
│       │   └── AuthContext.js  ← JWT auth state (login/register/logout)
│       ├── pages/
│       │   ├── AuthPage.js     ← Login & Register UI
│       │   └── Dashboard.js    ← Main app dashboard
│       ├── components/
│       │   ├── MealForm.js     ← Add/Edit meal modal
│       │   ├── WorkoutForm.js  ← Add/Edit workout modal
│       │   └── WeeklyChart.js  ← Recharts bar charts
│       ├── App.js
│       └── index.js
│
└── README.md
```

---

## ✅ Prerequisites

| Tool | Version | Download |
|------|---------|----------|
| **Python** | 3.8 or higher | https://www.python.org/downloads/ |
| **Node.js** | v18 or higher | https://nodejs.org |
| **npm** | v9 or higher | Comes with Node.js |
| **VS Code** | Latest | https://code.visualstudio.com |

Verify:
```bash
python --version   # or python3 --version  → 3.8+
node --version     # → v18.x.x or higher
npm --version      # → 9.x.x or higher
```

---

## 🚀 How to Run (Step-by-Step)

### Step 1 — Open in VS Code

1. Open **Visual Studio Code**
2. `File` → `Open Folder` → select the `fitness-tracker` folder
3. Press `` Ctrl + ` `` to open the terminal

---

### Step 2 — Open Two Terminals

You need **two terminals running simultaneously**.

- First terminal: `` Ctrl + ` ``
- Second terminal: click the **`+`** icon in the terminal panel (or `Ctrl + Shift + 5`)

---

### Step 3 — Set Up the Backend (Terminal 1)

```bash
cd backend
pip install flask flask-cors PyJWT bcrypt
```

> On some systems use `pip3` instead of `pip`.
> If you get a "managed environment" error, add `--break-system-packages` at the end.

Then start the server:
```bash
python app.py
```

You should see:
```
✅ Database ready: .../backend/fitness.db
🚀 FitTrack API running on http://localhost:5000
```

> The SQLite database file `fitness.db` is created **automatically**. No configuration needed.

---

### Step 4 — Set Up the Frontend (Terminal 2)

```bash
cd frontend
npm install
npm start
```

> `npm install` may take 2–3 minutes. Wait for it to finish.

The browser will open at **http://localhost:3000** automatically.

---

### Step 5 — Use the App

1. Click **Sign up** → enter your name, email, and password
2. You're logged in — the Dashboard appears
3. Use the **date picker** (top right) to select any day
4. Click **`+ Add`** next to Meals or Workouts to log entries
5. Your **calorie summary** updates instantly
6. Click **Weekly Chart** in the sidebar for a 7-day bar chart

---

## 🔌 API Reference

Base URL: `http://localhost:5000/api`

All endpoints except `/auth/*` require the HTTP header:
```
Authorization: Bearer <your_jwt_token>
```

### Auth
| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| POST | `/auth/register` | `{ name, email, password }` | Create account → returns token |
| POST | `/auth/login` | `{ email, password }` | Login → returns token |

### Meals
| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| GET | `/meals` | — | All meals for user |
| GET | `/meals/:id` | — | Single meal |
| POST | `/meals` | `{ name, calories, date }` | Add meal |
| PUT | `/meals/:id` | `{ name?, calories?, date? }` | Update meal |
| DELETE | `/meals/:id` | — | Delete meal |

### Workouts
| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| GET | `/workouts` | — | All workouts for user |
| GET | `/workouts/:id` | — | Single workout |
| POST | `/workouts` | `{ type, duration, calories_burned, date }` | Add workout |
| PUT | `/workouts/:id` | `{ type?, duration?, calories_burned?, date? }` | Update |
| DELETE | `/workouts/:id` | — | Delete |

### Summary
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/summary/daily?date=YYYY-MM-DD` | Full day data + calorie totals |
| GET | `/summary/weekly` | Last 7 days aggregated |

---

## 🗄️ Database Schema (SQLite)

```sql
Users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  name          TEXT NOT NULL,
  email         TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at    TEXT DEFAULT (datetime('now'))
)

Meals (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL → Users.id,
  name       TEXT NOT NULL,
  calories   INTEGER NOT NULL,
  date       TEXT NOT NULL,        -- YYYY-MM-DD
  created_at TEXT DEFAULT (datetime('now'))
)

Workouts (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id         INTEGER NOT NULL → Users.id,
  type            TEXT NOT NULL,
  duration        INTEGER NOT NULL,    -- minutes
  calories_burned INTEGER NOT NULL,
  date            TEXT NOT NULL,       -- YYYY-MM-DD
  created_at      TEXT DEFAULT (datetime('now'))
)
```

---

## 🔒 Authentication Flow

1. **Register** → password is **bcrypt hashed**, stored in DB
2. **Login** → server verifies hash → returns a **JWT token** (valid 7 days)
3. **Frontend** stores token in `localStorage`
4. Every API request includes `Authorization: Bearer <token>` header
5. **Backend middleware** verifies token on every protected route
6. **Logout** clears token from localStorage

---

## 🧯 Troubleshooting

**`pip install` says "externally-managed-environment"**
```bash
pip install flask flask-cors PyJWT bcrypt --break-system-packages
```

**Python not found**
- Try `python3` instead of `python`
- On Windows: make sure Python is added to PATH during installation

**Port 5000 already in use (macOS)**
- macOS uses port 5000 for AirPlay. Change the backend port:
  - In `backend/app.py`, last line: change `port=5000` to `port=5001`
  - In `frontend/package.json`: change `"proxy": "http://localhost:5001"`

**Port 3000 already in use**
- React will ask "Would you like to run on another port?" → press `Y`

**`npm install` fails**
- Make sure you're in the `frontend/` folder
- Try `npm install --legacy-peer-deps`

**Frontend shows blank page / network error**
- Make sure backend is running first (Step 3)
- Check browser console (F12) for CORS or connection errors

---

## 🛠️ Recommended VS Code Extensions

From Extensions panel (`Ctrl + Shift + X`):

- **Python** (Microsoft) — Python language support
- **Pylance** — Python IntelliSense
- **ESLint** — JavaScript linting
- **Prettier** — Code formatter
- **REST Client** — Test API directly in VS Code
- **SQLite Viewer** — Browse `fitness.db` visually

---

## 📋 Quick Command Reference

```bash
# Backend  (run from /backend)
python app.py            # Start API server on port 5000

# Frontend  (run from /frontend)
npm install              # Install dependencies (first time only)
npm start                # Start React dev server on port 3000
npm run build            # Build for production
```
