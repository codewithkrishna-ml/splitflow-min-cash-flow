SplitFlow
Smart Group Expense Tracker & Min-Cash-Flow Settlement Engine
Platform: Python 3.8+ (Zero External Dependencies)
Interface: Embedded Web Dashboard
Storage: Local JSON
Overview: SplitFlow is a lightweight, full-stack group expense splitting web application built purely with the Python standard library—requiring no external frameworks or package installations. Whether managing a trip with friends or monthly flatmate rent, SplitFlow tracks every shared expense and computes the minimum number of transfers needed to settle all debts using a greedy Min-Cash-Flow algorithm.
1. Key Features
Min-Cash-Flow Settlement Engine: Uses a greedy algorithm to calculate the fewest possible transfers required to clear all group balances quickly and accurately.
Multi-Trip & Group Support: Create and switch between multiple groups (such as Goa Trip or Flat 302 Rent), each with a dedicated trip owner.
Smart Equal Splitting & Live Preview: Log expenses with categories (Food, Stay, Travel, Activity, Other), select the payer and participants, and preview the exact per-person share before saving.
One-Click Settle: Record any suggested transfer directly with a single click to update member balances immediately.
Live Dashboard & Analytics: Displays total trip spend, expense count, member count, pending transfers, top payer, latest payment, and category-wise spending bars in one view.
Instant Search & Member Management: Filter the expense timeline by description or payer name, and safely remove members once their balance is settled.
WhatsApp Summary & CSV Export: Copy a formatted trip summary for WhatsApp in one click or download the full expense report as a .csv file.
Automatic Local Persistence: Saves and loads all groups, members, and expenses automatically via splitflow_data.json, with a one-click reset to demo data.
2. System Architecture & Tech Stack
SplitFlow operates as a single self-contained Python process serving both the browser-based dashboard and its JSON REST API endpoints.

SplitFlow • Project Documentation
Page 1 of 3
┌────────────────────┐      Fetch API (JSON)      ┌──────────────────────────┐
│  Browser Dashboard │  ◄──────────────────────►  │  Python ThreadingHTTP    │
│  (HTML / CSS / JS) │                            │  Server (SplitHandler)   │
└────────────────────┘                            └────────────┬─────────────┘
                                                               │
                                         ┌─────────────────────┴─────────────────────┐
                                         ▼                                           ▼
                              ┌─────────────────────┐                     ┌─────────────────────┐
                              │  Core OOP Engine    │                     │  Local Storage      │
                              │  • User             │                     │  splitflow_data.json│
                              │  • Expense          │                     └─────────────────────┘
                              │  • TripGroup        │
                              └─────────────────────┘
Backend: Python 3 Standard Library (http.server, json, csv, threading, io, contextlib, webbrowser).
Frontend: Embedded responsive dashboard using clean grid layout and standard browser Fetch API.
Data Storage: Local JSON file (splitflow_data.json) managed with thread-safe locking.
3. Project Structure & Core Classes
splitflow/
├── splitflow.py          # Core OOP logic, HTTP server & embedded web UI
├── splitflow_data.json   # Auto-generated local JSON database
└── README.md             # Project documentation
Class	Responsibility
User	Stores member details (user_id, name, email) and maintains the live rounded net_balance.
Expense	Records expense amount, payer, and participants; calculates equal per-person splits and updates balances.
TripGroup	Manages group members and expenses, and runs the settle_debts() Min-Cash-Flow algorithm.
SplitHandler	Handles HTTP GET and POST requests, serving the dashboard, CSV exports, and REST API endpoints.
4. Getting Started
Ensure Python 3.8 or higher is installed. No third-party packages or virtual environments are required.

SplitFlow • Project Documentation
Page 2 of 3
git clone https://github.com/<your-username>/splitflow.git
cd splitflow
python splitflow.py
Once the server starts, open the local server URL in your browser (for example, http://127.0.0.1:8000) to start managing your trips and expenses.

5. REST API Endpoints
Method	Endpoint	Description
GET	/	Serves the SplitFlow web dashboard.
GET	/api/state	Returns the active group snapshot (KPIs, members, expenses, and settlements).
GET	/api/export-csv	Downloads the active trip's expenses as splitflow_report.csv.
POST	/api/create-group	Creates a new trip/group and assigns its owner.
POST	/api/switch-group	Switches the currently active trip/group.
POST	/api/add-member	Adds a new member to the active group.
POST	/api/remove-member	Removes a settled member from the active group.
POST	/api/add-expense	Logs and splits a new expense among selected participants.
POST	/api/delete-expense	Deletes an expense and recalculates all member balances.
POST	/api/settle-one	Records a settlement transfer between two members.
POST	/api/reset	Resets all data back to the default demo trips (Goa Trip & Flat 302 Rent).
6. License
This project is open-source and free to use for learning, portfolio showcasing, and personal expense tracking.

