# 🌿 SplitFlow
**Smart Group Expense Tracker & Min-Cash-Flow Settlement Engine**

**SplitFlow** ek lightweight, full-stack group expense splitting web app hai jo **pure Python standard library** par bana hai — bina kisi external framework ya `pip install` ke. Doston ke saath trip ho ya flatmates ka monthly rent, SplitFlow sabhi kharche track karta hai aur **Min-Cash-Flow algorithm** se sabse kam transfers mein hisaab settle karta hai.

---

## Core Concepts & Architecture

### 1. Core OOP Classes
| Class | Responsibility |
| :--- | :--- |
| **`User`** | Member details (`user_id`, `name`, `email`) aur live `net_balance` manage karta hai. |
| **`Expense`** | Expense amount, payer aur participants ke beech equal split calculate aur apply karta hai. |
| **`TripGroup`** | Group members aur expenses store karta hai, aur `settle_debts()` algorithm run karta hai. |
| **`SplitHandler`** | Lightweight threaded HTTP server jo UI rendering aur REST API endpoints handle karta hai. |

### 2. Min-Cash-Flow Settlement Algorithm
Har member ka net balance calculate karne ke baad, algorithm do groups banata hai:
* **Creditors:** Jinhe paise lene hain (`+` balance)
* **Debtors:** Jinhe paise dene hain (`-` balance)

Har step mein sabse bade creditor aur sabse bade debtor ko match karke minimum possible transfer (`min(creditor, debtor)`) nikala jaata hai, jisse poore group ka hisaab sabse kam transactions mein clear ho jaata hai.

### 3. System Flow
* **Frontend Dashboard (HTML / CSS / JS):** User interface, live split preview, search aur WhatsApp summary copy.
* **REST API & HTTP Server (`SplitHandler`):** GET/POST requests aur JSON data exchange.
* **Core OOP Engine (`User`, `Expense`, `TripGroup`):** Balance calculation aur debt settlement logic.
* **Local Persistence (`splitflow_data.json`):** Groups, members, aur expenses ka automatic JSON storage.

---

## Key Features

* **Min-Cash-Flow Settlement Engine:** Greedy algorithm se minimum possible transfers calculate karta hai.
* **Multi-Trip / Group Support:** Alag-alag trips ya groups (*Goa Trip*, *Flat 302 Rent*) banao, switch karo aur owner set karo.
* **Smart Equal Splitting & Live Preview:** Category (*Food, Stay, Travel, Activity, Other*) aur participants select karte hi per-person share live dikhata hai.
* **One-Click Settle:** Suggested transfer par **Settle** click karte hi balances turant update ho jaate hain.
* **Live Dashboard & Analytics:** Total spend, expense count, member count, pending transfers, top payer, latest payment aur category-wise spending bars ek hi screen par.
* **Instant Search & Member Management:** Expense timeline search karo; settled members ko safely remove kar sakte ho.
* **WhatsApp Summary & CSV Export:** Ek click mein WhatsApp summary copy karo ya report `.csv` file mein download karo.
* **Automatic Local Persistence:** Saara data `splitflow_data.json` mein auto-save aur load hota hai, saath hi demo reset option bhi hai.

---

## Tech Stack

* **Backend:** Python 3 (`http.server`, `json`, `csv`, `threading`, `io`, `contextlib`, `webbrowser`)
* **Frontend:** Embedded HTML5, CSS3 (Bento Grid UI), Vanilla JavaScript
* **Storage:** Local JSON (`splitflow_data.json`)

---

## Project Structure

* `splitflow.py` — Core OOP logic, REST server aur embedded web UI
* `splitflow_data.json` — Auto-generated JSON database
* `README.md` — Project documentation

---

## Getting Started

1. **Repository clone karein:** `git clone https://github.com/<codewithkrishna-ml>/splitflow.git` aur `cd splitflow` karein.
2. **App run karein:** `python splitflow.py` chalayein (kisi third-party library ki zaroorat nahi hai).
3. **Browser mein kholein:** Local server URL (jaise `http://127.0.0.1:8000`) open karke turant use karein.

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | SplitFlow web dashboard serve karta hai |
| `GET` | `/api/state` | Active group ka full snapshot (KPIs, members, expenses, settlements) |
| `GET` | `/api/export-csv` | Active trip ki report `splitflow_report.csv` ke roop mein download karta hai |
| `POST` | `/api/create-group` | Naya trip/group aur uska owner create karta hai |
| `POST` | `/api/switch-group` | Active group switch karta hai |
| `POST` | `/api/add-member` | Active trip mein naya friend add karta hai |
| `POST` | `/api/remove-member` | Settled member ko group se remove karta hai |
| `POST` | `/api/add-expense` | Naya expense log aur split karta hai |
| `POST` | `/api/delete-expense` | Expense delete karke balances recalculate karta hai |
| `POST` | `/api/settle-one` | Do members ke beech settlement transfer record karta hai |
| `POST` | `/api/reset` | Data ko default demo trips (*Goa Trip*, *Flat 302 Rent*) par reset karta hai |

---

## License

This project is open-source and free to use for learning, portfolio, and personal projects.
