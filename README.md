# 🌿 SplitFlow
**Smart Group Expense Tracker & Min-Cash-Flow Settlement Engine**

**SplitFlow** is a lightweight, full-stack group expense splitting web application built with **pure Python's standard library** — with zero external dependencies and no `pip install` required. Whether you are tracking expenses for a group trip or splitting monthly rent with flatmates, SplitFlow records shared costs and settles balances in the fewest possible transfers using a **Min-Cash-Flow algorithm**.

---

## 🧠 Core Concepts & Architecture

### 1. Core OOP Classes
| Class | Responsibility |
| :--- | :--- |
| **`User`** | Manages member details (`user_id`, `name`, `email`) and live `net_balance`. |
| **`Expense`** | Calculates and applies equal splits across participants while crediting the payer. |
| **`TripGroup`** | Stores group members and expenses, and runs the `settle_debts()` settlement algorithm. |
| **`SplitHandler`** | Threaded HTTP request handler serving the web UI and REST API endpoints. |

### 2. Min-Cash-Flow Settlement Algorithm
After calculating each member's net balance, the algorithm separates participants into two groups:
- 💚 **Creditors:** Members owed money (`+` net balance)
- ❤️ **Debtors:** Members who owe money (`-` net balance)

At each step, it matches the largest creditor with the largest debtor and transfers `min(creditor, debtor)`, clearing group balances in the minimum number of transactions.

### 3. System Flow
- 🖥️ **Frontend Dashboard (HTML / CSS / JS):** Interactive UI, live per-person split preview, search bar, and one-click WhatsApp summary copy.
- ⚙️ **REST API & HTTP Server (`SplitHandler`):** Handles `GET` and `POST` requests with JSON payloads and CSV export.
- 🧩 **Core OOP Engine (`User`, `Expense`, `TripGroup`):** Handles balance updates and debt minimization logic.
- 💾 **Local Storage (`splitflow_data.json`):** Automatically persists and reloads groups, owners, members, and expenses.

---

## ✨ Key Features

- ⚡ **Min-Cash-Flow Settlement Engine:** Uses a greedy matching approach to minimize total settlement transfers.
- ✈️ **Multi-Trip / Group Support:** Create and switch between multiple groups or trips (such as *Goa Trip* and *Flat 302 Rent*) with assigned trip owners.
- 🧾 **Smart Equal Splitting & Live Preview:** Pick a category (*Food*, *Stay*, *Travel*, *Activity*, *Other*), choose participants, and preview each person's share live before saving.
- ✅ **One-Click Settle:** Mark any suggested transfer as settled and immediately update net balances.
- 📊 **Live Dashboard & Analytics:** Track active trip spend, expense count, member count, remaining transfers, top payer, latest payment, and category spending bars in one place.
- 🔍 **Instant Search & Member Management:** Filter expenses by description or payer name, and safely remove settled members.
- 📋 **WhatsApp Summary & CSV Export:** Copy a formatted trip summary for WhatsApp in one click or download a full `.csv` report.
- 💾 **Automatic Local Persistence & Reset:** Saves changes automatically to `splitflow_data.json`, with a one-click reset back to default demo data.

---

## 🛠️ Tech Stack

- 🐍 **Backend:** Python 3 (`http.server`, `json`, `csv`, `threading`, `io`, `contextlib`, `webbrowser`)
- 🎨 **Frontend:** Embedded HTML5, CSS3 (Bento Grid UI), Vanilla JavaScript
- 🗄️ **Storage:** Local JSON (`splitflow_data.json`)

---

## 📂 Project Files

- 📄 `main3.py` — Core OOP classes, threaded HTTP server, REST endpoints, and embedded web UI
- 🗃️ `splitflow_data.json` — Auto-generated local JSON data store

---

## 🚀 How to Run

1. 📥 Place `main3.py` in your project folder and open a terminal in that directory.
2. ▶️ Run `python main3.py` (no third-party packages required).
3. 🌐 Open your browser to the local server address (such as `http://127.0.0.1:8000`) to start using the app.

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the SplitFlow web dashboard |
| `GET` | `/api/state` | Returns the full active group snapshot (KPIs, members, expenses, settlements) |
| `GET` | `/api/export-csv` | Downloads the active trip's expenses as `splitflow_report.csv` |
| `POST` | `/api/create-group` | Creates a new trip/group and sets its owner |
| `POST` | `/api/switch-group` | Switches the active trip/group |
| `POST` | `/api/add-member` | Adds a new member to the active group |
| `POST` | `/api/remove-member` | Removes a settled member from the active group |
| `POST` | `/api/add-expense` | Adds and splits a new expense among selected participants |
| `POST` | `/api/delete-expense` | Deletes an expense and rebuilds group balances |
| `POST` | `/api/settle-one` | Records a settlement payment between a debtor and creditor |
| `POST` | `/api/reset` | Resets state back to the default demo trips (*Goa Trip*, *Flat 302 Rent*) |

---

## 📜 License

This project is open-source and available for learning, portfolio building, and personal use.
