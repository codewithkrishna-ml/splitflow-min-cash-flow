#PROJECT-- Split Flow Group Expense & Min-Cash-Flow Engine
from contextlib import redirect_stdout
import csv
import io
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


class User:
    def __init__(self , user_id , name , email=None):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.net_balance = 0.0

    def update_balance(self , amount):
        self.net_balance +=amount
        self.net_balance = round(self.net_balance , 2)

    def is_settled(self):
        if self.net_balance == 0:
            return True
        else:
            return False

    def __str__(self):
        if self.net_balance > 0:
           return f"Name: {self.name} | Net Balance: {self.net_balance}"
        elif self.net_balance < 0:
           return f"Name: {self.name} | Owes ₹{abs(self.net_balance)}"
        else:
            return f"{self.name} | Settled (₹0)"

class Expense:
    def __init__(self , expense_id , description , amount , paid_by , participants):
        self.expense_id = expense_id
        self.description = description
        self.amount = float(amount)
        self.paid_by  = paid_by
        self.participants = participants

    def get_split_amount(self):
        if len(self.participants) == 0:
            return 0.0
        else:
            share = self.amount / len(self.participants)
            return round(share , 2)

    def apply_split(self):
        share = self.get_split_amount()
        self.paid_by.update_balance(self.amount)
        for person in self.participants:
            person.update_balance(-share)

    def __str__(self):
        return f"Expence ID: {self.expense_id} | Description: {self.description} | Amount: {self.amount} | Paid_by: {self.paid_by.name} | Participants: {len(self.participants)}"

class TripGroup:
    def __init__(self , group_name):
        self.group_name = group_name
        self.members = {}
        self.expenses = []

    def add_member(self , user):
        key = user.user_id
        value = user
        self.members[key] = value

    def add_expense(self , expense):
        expense.apply_split()
        self.expenses.append(expense)

    def show_balances(self):
        print("------------------ GROUP ----------------")
        for members in self.members.values():
            print(members)

    def settle_debts(self):
        creditors = []
        debtors = []

        for user in self.members.values():
            if user.net_balance > 0:
              creditors.append([user.name , user.net_balance])
            elif user.net_balance < 0:
              debtors.append([user.name , abs(user.net_balance)])
        while creditors and debtors:
                    creditors.sort(key=lambda x: x[1] , reverse=True)
                    debtors.sort(key=lambda x: x[1] , reverse=True)
                    cred = creditors[0]
                    debt = debtors[0]
                    amount = min(cred[1] , debt[1])
                    print(f"{debt[0]} pays ruppes{round(amount, 2)} to {cred[0]}")
                    cred[1] = round(cred[1] - amount , 2)
                    debt[1] = round(debt[1] - amount , 2)
                    if cred[1] <=0:
                        creditors.pop(0)
                    if debt[1] <= 0:
                        debtors.pop(0)


DATA_FILE = "splitflow_data.json"
LOCK = threading.Lock()
GROUPS = {}
TRIP_OWNERS = {}
ACTIVE_GROUP = "Goa Trip"
CATEGORIES = {}
EXP_COUNTER = 1


def load_demo():
    global GROUPS, TRIP_OWNERS, ACTIVE_GROUP, CATEGORIES, EXP_COUNTER
    GROUPS = {}
    TRIP_OWNERS = {}
    CATEGORIES = {}

    g1 = TripGroup("Goa Trip")
    u1 = User("U1", "Aarav", "aarav@trip.in")
    u2 = User("U2", "Priya", "priya@trip.in")
    u3 = User("U3", "Rohan", "rohan@trip.in")
    u4 = User("U4", "Neha", "neha@trip.in")
    for u in (u1, u2, u3, u4):
        g1.add_member(u)
    g1.add_expense(Expense("E1", "Beach Resort Stay", 4800, u1, [u1, u2, u3, u4]))
    CATEGORIES["E1"] = "Stay"
    g1.add_expense(Expense("E2", "Seafood Dinner", 1800, u2, [u1, u2, u3]))
    CATEGORIES["E2"] = "Food"
    g1.add_expense(Expense("E3", "Scooter Rentals", 1200, u3, [u1, u2, u3, u4]))
    CATEGORIES["E3"] = "Travel"
    TRIP_OWNERS["Goa Trip"] = {"name": "Aarav", "email": "aarav@trip.in"}

    g2 = TripGroup("Flat 302 Rent")
    f1 = User("F1", "Aarav", "aarav@flat.in")
    f2 = User("F2", "Kabir", "kabir@flat.in")
    for f in (f1, f2):
        g2.add_member(f)
    g2.add_expense(Expense("E4", "Monthly Rent", 18000, f1, [f1, f2]))
    CATEGORIES["E4"] = "Stay"
    g2.add_expense(Expense("E5", "Wi-Fi & Electricity", 2400, f2, [f1, f2]))
    CATEGORIES["E5"] = "Other"
    TRIP_OWNERS["Flat 302 Rent"] = {"name": "Aarav", "email": "aarav@flat.in"}

    GROUPS["Goa Trip"] = g1
    GROUPS["Flat 302 Rent"] = g2
    ACTIVE_GROUP = "Goa Trip"
    EXP_COUNTER = 6


def rebuild_group(g_name, kept_expenses):
    old_g = GROUPS[g_name]
    old_members = [(u.user_id, u.name, u.email) for u in old_g.members.values()]
    new_g = TripGroup(g_name)
    for uid, name, email in old_members:
        new_g.add_member(User(uid, name, email))
    for e in kept_expenses:
        payer = new_g.members.get(e.paid_by.user_id)
        parts = [new_g.members[p.user_id] for p in e.participants if p.user_id in new_g.members]
        if payer and parts:
            new_g.add_expense(Expense(e.expense_id, e.description, e.amount, payer, parts))
    GROUPS[g_name] = new_g


def save_state():
    data = {
        "active_group": ACTIVE_GROUP,
        "exp_counter": EXP_COUNTER,
        "categories": CATEGORIES,
        "trip_owners": TRIP_OWNERS,
        "groups": {
            g_name: {
                "members": [{"user_id": u.user_id, "name": u.name, "email": u.email} for u in g.members.values()],
                "expenses": [
                    {
                        "expense_id": e.expense_id, "description": e.description, "amount": e.amount,
                        "paid_by": e.paid_by.user_id, "participants": [p.user_id for p in e.participants],
                    }
                    for e in g.expenses
                ],
            }
            for g_name, g in GROUPS.items()
        },
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_state():
    global GROUPS, TRIP_OWNERS, ACTIVE_GROUP, CATEGORIES, EXP_COUNTER
    if not os.path.exists(DATA_FILE):
        return False
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "groups" not in data:
            return False
        GROUPS = {}
        TRIP_OWNERS = data.get("trip_owners", {})
        CATEGORIES = data.get("categories", {})
        EXP_COUNTER = data.get("exp_counter", 1)
        for g_name, gd in data["groups"].items():
            g = TripGroup(g_name)
            for m in gd.get("members", []):
                g.add_member(User(m["user_id"], m["name"], m.get("email")))
            for e in gd.get("expenses", []):
                payer = g.members.get(e["paid_by"])
                parts = [g.members[pid] for pid in e["participants"] if pid in g.members]
                if payer and parts:
                    g.add_expense(Expense(e["expense_id"], e["description"], e["amount"], payer, parts))
            GROUPS[g_name] = g
        ACTIVE_GROUP = data.get("active_group", next(iter(GROUPS)))
        return bool(GROUPS)
    except Exception:
        return False


def get_snapshot():
    g = GROUPS[ACTIVE_GROUP]
    buf = io.StringIO()
    with redirect_stdout(buf):
        g.settle_debts()
    raw_lines = [line.strip() for line in buf.getvalue().splitlines() if line.strip()]

    settlements = []
    for line in raw_lines:
        parts = line.split(" pays ruppes")
        debtor_name = parts[0]
        amt_str, creditor_name = parts[1].split(" to ")
        settlements.append({
            "text": line.replace("ruppes", "₹"),
            "debtor": debtor_name,
            "creditor": creditor_name,
            "amount": float(amt_str),
        })

    real_expenses = [e for e in g.expenses if not e.expense_id.startswith("SET-")]
    total_spend = round(sum(e.amount for e in real_expenses), 2)
    cat_totals = {}
    paid_totals = {}
    for e in real_expenses:
        cat = CATEGORIES.get(e.expense_id, "Other")
        cat_totals[cat] = round(cat_totals.get(cat, 0.0) + e.amount, 2)
        paid_totals[e.paid_by.name] = round(paid_totals.get(e.paid_by.name, 0.0) + e.amount, 2)

    owner = TRIP_OWNERS.get(ACTIVE_GROUP, {"name": "Trip Owner", "email": "-"})
    latest = real_expenses[-1] if real_expenses else None
    top_payer = max(paid_totals.items(), key=lambda x: x[1]) if paid_totals else None

    return {
        "active_group": ACTIVE_GROUP,
        "all_groups": list(GROUPS.keys()),
        "owner": owner,
        "latest_payment": f"₹{latest.amount} by {latest.paid_by.name} ({latest.description})" if latest else "No payments yet",
        "top_payer": f"{top_payer[0]} (₹{top_payer[1]})" if top_payer else "None yet",
        "kpis": {
            "total_spend": total_spend,
            "expense_count": len(real_expenses),
            "member_count": len(g.members),
            "settlement_count": len(settlements),
        },
        "cat_totals": cat_totals,
        "members": [
            {"user_id": u.user_id, "name": u.name, "email": u.email or "-", "net_balance": u.net_balance, "settled": u.is_settled()}
            for u in g.members.values()
        ],
        "expenses": [
            {
                "expense_id": e.expense_id, "description": e.description, "amount": e.amount,
                "category": "Settlement" if e.expense_id.startswith("SET-") else CATEGORIES.get(e.expense_id, "Other"),
                "paid_by": e.paid_by.name, "split_amount": e.get_split_amount(),
                "participants": [p.name for p in e.participants],
                "is_settlement": e.expense_id.startswith("SET-"),
            }
            for e in reversed(g.expenses)
        ],
        "settlements": settlements,
    }


HTML_UI = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SplitFlow • Smart Group Expense & Settlement App</title>
<style>
  :root {
    --bg: #f3f6f4; --card: #ffffff; --ink: #0f2922; --muted: #5c706a;
    --mint: #00b894; --mint-dark: #00997a; --coral: #ff6b6b; --teal: #0984e3;
    --border: #e2e8e5;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { background: var(--bg); color: var(--ink); min-height: 100vh; }
  .navbar { background: var(--ink); color: white; padding: 14px 32px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; box-shadow: 0 4px 18px rgba(15,41,34,0.18); }
  .logo { display: flex; align-items: center; gap: 10px; font-size: 20px; font-weight: 800; }
  .logo span { color: var(--mint); }
  .nav-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .container { max-width: 1340px; margin: 0 auto; padding: 20px 28px; }
  .live-board { background: linear-gradient(135deg, #0f2922 0%, #134e4a 100%); color: white; border-radius: 16px; padding: 18px 24px; margin-bottom: 18px; display: grid; grid-template-columns: 1.3fr 1fr 1.2fr; gap: 16px; align-items: center; box-shadow: 0 8px 24px rgba(15,41,34,0.16); }
  .live-pill { display: inline-flex; align-items: center; gap: 6px; background: rgba(0,184,148,0.2); border: 1px solid var(--mint); color: #6ee7b7; padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 800; margin-bottom: 6px; }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: #34d399; animation: pulse 1.4s infinite; }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
  .lb-title { font-size: 22px; font-weight: 800; }
  .lb-sub { font-size: 12px; color: #a7f3d0; margin-top: 3px; }
  .lb-box { background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12); border-radius: 12px; padding: 10px 14px; }
  .lb-lbl { font-size: 10px; text-transform: uppercase; letter-spacing: 0.6px; color: #a7f3d0; font-weight: 700; }
  .lb-val { font-size: 14px; font-weight: 700; margin-top: 4px; color: white; }
  .kpi-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 20px; }
  .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.03); display: flex; justify-content: space-between; align-items: center; }
  .kpi .lbl { font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.6px; }
  .kpi .val { font-size: 26px; font-weight: 800; margin-top: 4px; color: var(--ink); }
  .kpi .ico { width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 20px; }
  .bento { display: grid; grid-template-columns: 310px 1fr 360px; gap: 18px; align-items: start; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 18px; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(15,41,34,0.04); }
  .card-hdr { font-size: 14px; font-weight: 800; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center; color: var(--ink); }
  .trip-pill { width: 100%; text-align: left; padding: 10px 14px; border-radius: 10px; border: 1px solid var(--border); background: #f9fbfa; color: var(--ink); font-weight: 600; font-size: 13px; cursor: pointer; margin-bottom: 7px; display: flex; justify-content: space-between; align-items: center; transition: 0.15s; }
  .trip-pill.active { background: #e6f9f4; border-color: var(--mint); color: #007a62; }
  .friend-row { display: flex; align-items: center; justify-content: space-between; padding: 9px 0; border-bottom: 1px solid #f0f4f2; }
  .friend-row:last-child { border-bottom: none; }
  .avatar { width: 34px; height: 34px; border-radius: 50%; background: var(--ink); color: white; font-weight: 700; font-size: 13px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .f-info { margin-left: 10px; flex: 1; }
  .f-name { font-size: 13px; font-weight: 700; }
  .f-sub { font-size: 11px; color: var(--muted); }
  .bal-pos { color: var(--mint-dark); font-weight: 800; font-size: 13px; }
  .bal-neg { color: var(--coral); font-weight: 800; font-size: 13px; }
  .bal-zero { color: var(--muted); font-weight: 600; font-size: 12px; }
  input, select { width: 100%; padding: 9px 11px; border: 1px solid #d5deda; border-radius: 9px; font-size: 13px; background: #fbfdfc; color: var(--ink); outline: none; }
  input:focus, select:focus { border-color: var(--mint); background: white; }
  .grid-form { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .field label { display: block; font-size: 11px; font-weight: 700; color: var(--muted); margin-bottom: 4px; }
  .btn { padding: 9px 14px; border-radius: 9px; border: none; font-size: 12px; font-weight: 700; cursor: pointer; transition: 0.15s; display: inline-flex; align-items: center; gap: 6px; text-decoration: none; }
  .btn-mint { background: var(--mint); color: white; }
  .btn-mint:hover { background: var(--mint-dark); }
  .btn-dark { background: #1a3c34; color: white; }
  .btn-coral { background: #fff0f0; color: #d63031; border: 1px solid #ffcccc; }
  .btn-sm { padding: 5px 9px; font-size: 11px; border-radius: 7px; }
  .checks { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .chk-pill { background: #f3f7f5; border: 1px solid var(--border); padding: 5px 10px; border-radius: 999px; font-size: 12px; cursor: pointer; display: flex; align-items: center; gap: 5px; font-weight: 600; }
  .chk-pill input { width: auto; }
  .preview-bar { background: #e6f9f4; border: 1px dashed var(--mint); color: #007a62; padding: 8px 12px; border-radius: 8px; font-size: 12px; font-weight: 700; margin-top: 10px; }
  .exp-item { display: flex; align-items: center; justify-content: space-between; padding: 12px; border: 1px solid #eef2f0; border-radius: 12px; margin-bottom: 9px; background: #fcfdfd; }
  .cat-tag { padding: 4px 9px; border-radius: 7px; font-size: 11px; font-weight: 700; background: #eef2ff; color: #4f46e5; margin-right: 8px; }
  .settle-box { background: #f0fdf9; border: 1px solid #a7f3d0; border-left: 4px solid var(--mint); border-radius: 11px; padding: 12px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .cat-bar { margin-bottom: 10px; }
  .cat-top { display: flex; justify-content: space-between; font-size: 12px; font-weight: 600; margin-bottom: 4px; }
  .cat-track { height: 8px; background: #edf2ef; border-radius: 999px; overflow: hidden; }
  .cat-fill { height: 100%; background: var(--mint); border-radius: 999px; }
  .toast { position: fixed; bottom: 20px; right: 20px; background: var(--ink); color: white; padding: 11px 18px; border-radius: 10px; font-size: 13px; font-weight: 600; display: none; box-shadow: 0 10px 25px rgba(0,0,0,0.2); }
  @media (max-width: 1050px) { .bento, .live-board { grid-template-columns: 1fr; } .kpi-strip { grid-template-columns: 1fr 1fr; } }
</style>
</head>
<body>
  <nav class="navbar">
    <div class="logo">🌿 Split<span>Flow</span> <small style="font-size:11px; font-weight:500; color:#94b8ad; margin-left:6px;">Group Expense & Min-Cash-Flow Engine</small></div>
    <div class="nav-actions">
      <button class="btn btn-mint" onclick="copyWhatsApp()">📋 Copy for WhatsApp</button>
      <a href="/api/export-csv" class="btn btn-dark">⬇ Export CSV</a>
      <button class="btn btn-dark" onclick="resetDemo()">↺ Reset Demo</button>
    </div>
  </nav>

  <div class="container">
    <div class="live-board">
      <div>
        <div class="live-pill"><span class="dot"></span> LIVE TRIP DASHBOARD</div>
        <div class="lb-title" id="lbTrip">Goa Trip</div>
        <div class="lb-sub" id="lbOwner">Trip Owner: Aarav (aarav@trip.in)</div>
      </div>
      <div class="lb-box">
        <div class="lb-lbl">🏆 Top Payer in Trip</div>
        <div class="lb-val" id="lbTop">-</div>
      </div>
      <div class="lb-box">
        <div class="lb-lbl">💳 Latest Payment</div>
        <div class="lb-val" id="lbLatest">-</div>
      </div>
    </div>

    <div class="kpi-strip">
      <div class="kpi"><div><div class="lbl">Active Trip Spend</div><div class="val" id="kSpend">₹0</div></div><div class="ico" style="background:#e6f9f4;color:#00997a">💰</div></div>
      <div class="kpi"><div><div class="lbl">Expenses Logged</div><div class="val" id="kExp">0</div></div><div class="ico" style="background:#e8f4fd;color:#0984e3">🧾</div></div>
      <div class="kpi"><div><div class="lbl">Group Members</div><div class="val" id="kMem">0</div></div><div class="ico" style="background:#eef2ff;color:#4f46e5">👥</div></div>
      <div class="kpi"><div><div class="lbl">Transfers Left</div><div class="val" id="kSet">0</div></div><div class="ico" style="background:#fff4e5;color:#d97706">⚡</div></div>
    </div>

    <div class="bento">
      <div>
        <div class="card">
          <div class="card-hdr"><span>✈️ Trips & Create New Trip</span></div>
          <div id="tripList"></div>
          <div style="border-top:1px solid var(--border); margin-top:10px; padding-top:10px;">
            <div class="field" style="margin-bottom:7px;"><label>New Trip Name</label><input id="newTrip" placeholder="e.g. Manali Trip"></div>
            <div class="grid-form">
              <div class="field"><label>Owner Name</label><input id="newOwner" placeholder="Krishna"></div>
              <div class="field"><label>Owner Email</label><input id="newEmail" placeholder="k@mail.in"></div>
            </div>
            <button class="btn btn-dark" style="width:100%; justify-content:center; margin-top:9px;" onclick="createTrip()">+ Create Trip & Set Owner</button>
          </div>
        </div>

        <div class="card">
          <div class="card-hdr"><span>👥 Friends & Balances</span></div>
          <div id="friendList"></div>
          <div style="border-top:1px solid var(--border); margin-top:12px; padding-top:12px;">
            <div class="grid-form">
              <div class="field"><label>ID</label><input id="uId" placeholder="U5"></div>
              <div class="field"><label>Name</label><input id="uName" placeholder="Kabir"></div>
            </div>
            <div class="field" style="margin-top:8px;"><label>Email</label><input id="uEmail" placeholder="kabir@trip.in"></div>
            <button class="btn btn-mint" style="width:100%; justify-content:center; margin-top:10px;" onclick="addMember()">+ Add Friend to Trip</button>
          </div>
        </div>
      </div>

      <div>
        <div class="card">
          <div class="card-hdr"><span>➕ Split a New Expense</span></div>
          <div class="grid-form">
            <div class="field"><label>Description</label><input id="eDesc" placeholder="e.g. Hotel / Dinner"></div>
            <div class="field"><label>Category</label>
              <select id="eCat"><option>Food</option><option>Stay</option><option>Travel</option><option>Activity</option><option>Other</option></select>
            </div>
            <div class="field"><label>Amount (₹)</label><input id="eAmt" type="number" placeholder="1200" oninput="updatePreview()"></div>
            <div class="field"><label>Paid By</label><select id="ePayer"></select></div>
          </div>
          <div style="font-size:11px; font-weight:700; color:var(--muted); margin-top:10px;">Split Equally Among:</div>
          <div class="checks" id="partChecks"></div>
          <div class="preview-bar" id="splitPreview">Enter amount to preview per-person split</div>
          <button class="btn btn-mint" style="width:100%; justify-content:center; margin-top:12px; padding:11px;" onclick="addExpense()">Save & Split Expense</button>
        </div>

        <div class="card">
          <div class="card-hdr">
            <span>📜 Expense Timeline</span>
            <input id="expSearch" placeholder="🔍 Search..." oninput="render()" style="width:170px; padding:6px 10px;">
          </div>
          <div id="expFeed"></div>
        </div>
      </div>

      <div>
        <div class="card">
          <div class="card-hdr"><span>⚡ Min-Cash-Flow Settlements</span></div>
          <div id="settleList"></div>
        </div>

        <div class="card">
          <div class="card-hdr"><span>📊 Spending by Category</span></div>
          <div id="catChart"></div>
        </div>
      </div>
    </div>
  </div>
  <div class="toast" id="toast"></div>

<script>
let STATE = null;
const AVATAR_COLORS = ['#0f2922', '#0984e3', '#6c5ce7', '#e17055', '#00b894'];
function toast(msg) {
  const t = document.getElementById('toast');
  t.innerText = msg; t.style.display = 'block';
  setTimeout(() => t.style.display = 'none', 2600);
}
async function api(path, body=null) {
  const res = await fetch(path, body ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)} : {});
  const data = await res.json();
  if (!res.ok) { toast('⚠️ ' + (data.error || 'Error')); return null; }
  STATE = data; render(); return data;
}
function updatePreview() {
  const amt = parseFloat(document.getElementById('eAmt').value) || 0;
  const cnt = document.querySelectorAll('.pchk:checked').length;
  const el = document.getElementById('splitPreview');
  el.innerText = (amt > 0 && cnt > 0) ? `Each of ${cnt} selected friend(s) pays: ₹${(amt/cnt).toFixed(2)}` : 'Enter amount & select friends to preview split';
}
function render() {
  if (!STATE) return;
  document.getElementById('lbTrip').innerText = STATE.active_group;
  document.getElementById('lbOwner').innerText = `Trip Owner: ${STATE.owner.name} (${STATE.owner.email})`;
  document.getElementById('lbTop').innerText = STATE.top_payer;
  document.getElementById('lbLatest').innerText = STATE.latest_payment;

  document.getElementById('kSpend').innerText = '₹' + STATE.kpis.total_spend;
  document.getElementById('kExp').innerText = STATE.kpis.expense_count;
  document.getElementById('kMem').innerText = STATE.kpis.member_count;
  document.getElementById('kSet').innerText = STATE.kpis.settlement_count;

  document.getElementById('tripList').innerHTML = STATE.all_groups.map(g => `
    <button class="trip-pill ${g===STATE.active_group?'active':''}" onclick="api('/api/switch-group',{name:'${g}'})">
      <span>${g}</span><span>${g===STATE.active_group?'● Active':''}</span>
    </button>`).join('');

  document.getElementById('friendList').innerHTML = STATE.members.map((m, idx) => {
    let bal = `<span class="bal-zero">Settled ₹0</span>`;
    if (m.net_balance > 0) bal = `<span class="bal-pos">+₹${m.net_balance}</span>`;
    else if (m.net_balance < 0) bal = `<span class="bal-neg">-₹${Math.abs(m.net_balance)}</span>`;
    return `<div class="friend-row">
      <div class="avatar" style="background:${AVATAR_COLORS[idx%AVATAR_COLORS.length]}">${m.name[0].toUpperCase()}</div>
      <div class="f-info"><div class="f-name">${m.name} <small style="color:var(--muted)">(${m.user_id})</small></div><div class="f-sub">${m.email}</div></div>
      <div style="text-align:right">
        ${bal}
        ${m.settled && STATE.members.length > 1 ? `<div style="margin-top:3px"><button class="btn btn-sm btn-coral" onclick="api('/api/remove-member',{user_id:'${m.user_id}'})">Remove</button></div>` : ''}
      </div>
    </div>`;
  }).join('');

  document.getElementById('ePayer').innerHTML = STATE.members.map(m => `<option value="${m.user_id}">${m.name}</option>`).join('');
  document.getElementById('partChecks').innerHTML = STATE.members.map(m =>
    `<label class="chk-pill"><input type="checkbox" class="pchk" value="${m.user_id}" checked onchange="updatePreview()"> ${m.name}</label>`).join('');
  updatePreview();

  const q = document.getElementById('expSearch').value.toLowerCase();
  const filtered = STATE.expenses.filter(e => e.description.toLowerCase().includes(q) || e.paid_by.toLowerCase().includes(q));
  document.getElementById('expFeed').innerHTML = filtered.length ? filtered.map(e => `
    <div class="exp-item">
      <div>
        <div><span class="cat-tag" style="${e.is_settlement?'background:#e6f9f4;color:#007a62':''}">${e.category}</span><b>${e.description}</b></div>
        <div style="font-size:12px; color:var(--muted); margin-top:4px;">Paid by <b>${e.paid_by}</b> • ₹${e.split_amount}/person • [${e.participants.join(', ')}]</div>
      </div>
      <div style="text-align:right">
        <div style="font-size:16px; font-weight:800;">₹${e.amount}</div>
        <button class="btn btn-sm btn-coral" style="margin-top:5px;" onclick="api('/api/delete-expense',{expense_id:'${e.expense_id}'})">Delete</button>
      </div>
    </div>`).join('') : `<p style="color:var(--muted); font-size:13px;">No expenses logged yet.</p>`;

  document.getElementById('settleList').innerHTML = STATE.settlements.length
    ? STATE.settlements.map(s => `
      <div class="settle-box">
        <span style="font-size:13px; font-weight:700;">💸 ${s.text}</span>
        <button class="btn btn-sm btn-mint" onclick="api('/api/settle-one',{debtor:'${s.debtor}',creditor:'${s.creditor}',amount:${s.amount}})">✓ Settle</button>
      </div>`).join('')
    : `<div class="settle-box"><span>🎉 Everyone in ${STATE.active_group} is settled!</span></div>`;

  const cats = Object.entries(STATE.cat_totals);
  const maxC = Math.max(...Object.values(STATE.cat_totals), 100);
  document.getElementById('catChart').innerHTML = cats.length ? cats.map(([c, v]) => `
    <div class="cat-bar">
      <div class="cat-top"><span>${c}</span><span>₹${v}</span></div>
      <div class="cat-track"><div class="cat-fill" style="width:${Math.round((v/maxC)*100)}%"></div></div>
    </div>`).join('') : `<p style="color:var(--muted); font-size:12px;">Add expenses to see category chart.</p>`;
}
function copyWhatsApp() {
  if (!STATE) return;
  const lines = [`*${STATE.active_group} — SplitFlow Summary*`, `Owner: ${STATE.owner.name}`, `Total Spend: ₹${STATE.kpis.total_spend}`, ``, `*Settlements:*`];
  if (STATE.settlements.length) STATE.settlements.forEach(s => lines.push(`• ${s.text}`));
  else lines.push(`• Everyone is settled!`);
  navigator.clipboard.writeText(lines.join('\n')).then(() => toast('📋 Copied for WhatsApp!'));
}
async function createTrip() {
  if (await api('/api/create-group',{name:newTrip.value, owner_name:newOwner.value, owner_email:newEmail.value})) {
    newTrip.value=''; newOwner.value=''; newEmail.value=''; toast('✈️ Trip Created & Live!');
  }
}
async function addMember() { if (await api('/api/add-member',{user_id:uId.value,name:uName.value,email:uEmail.value})) { uId.value='';uName.value='';uEmail.value=''; toast('👤 Friend Added!'); } }
async function addExpense() {
  const parts = Array.from(document.querySelectorAll('.pchk:checked')).map(c => c.value);
  if (await api('/api/add-expense',{description:eDesc.value,amount:eAmt.value,category:eCat.value,paid_by:ePayer.value,participants:parts})) {
    eDesc.value=''; eAmt.value=''; toast('🧾 Expense Split!');
  }
}
async function resetDemo() { if (await api('/api/reset',{})) toast('↺ Demo Reset!'); }
api('/api/state');
</script>
</body>
</html>"""


class SplitHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            body = HTML_UI.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/state":
            with LOCK:
                self._send_json(200, get_snapshot())
        elif path == "/api/export-csv":
            with LOCK:
                g = GROUPS[ACTIVE_GROUP]
                buf = io.StringIO()
                w = csv.writer(buf)
                w.writerow(["Trip", "Expense ID", "Category", "Description", "Amount", "Paid By", "Per Person", "Participants"])
                for e in g.expenses:
                    w.writerow([g.group_name, e.expense_id, CATEGORIES.get(e.expense_id, "Other"), e.description, e.amount, e.paid_by.name, e.get_split_amount(), ", ".join(p.name for p in e.participants)])
                body = buf.getvalue().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="splitflow_report.csv"')
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def do_POST(self):
        global ACTIVE_GROUP, EXP_COUNTER
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        path = urlparse(self.path).path
        with LOCK:
            try:
                g = GROUPS[ACTIVE_GROUP]
                if path == "/api/create-group":
                    name = data["name"].strip()
                    oname = data.get("owner_name", "").strip()
                    oemail = data.get("owner_email", "").strip() or "-"
                    if not name or not oname or name in GROUPS:
                        return self._send_json(400, {"error": "Unique Trip Name and Owner Name required"})
                    new_g = TripGroup(name)
                    new_g.add_member(User("U1", oname, oemail))
                    GROUPS[name] = new_g
                    TRIP_OWNERS[name] = {"name": oname, "email": oemail}
                    ACTIVE_GROUP = name
                elif path == "/api/switch-group":
                    if data["name"] in GROUPS:
                        ACTIVE_GROUP = data["name"]
                elif path == "/api/add-member":
                    uid, name = data["user_id"].strip(), data["name"].strip()
                    if not uid or not name or uid in g.members:
                        return self._send_json(400, {"error": "Unique User ID and Name required"})
                    g.add_member(User(uid, name, data.get("email", "").strip() or None))
                elif path == "/api/remove-member":
                    uid = data["user_id"]
                    if uid in g.members and g.members[uid].is_settled():
                        del g.members[uid]
                elif path == "/api/add-expense":
                    desc = data["description"].strip()
                    amt = float(data["amount"])
                    payer = g.members.get(data["paid_by"])
                    parts = [g.members[pid] for pid in data.get("participants", []) if pid in g.members]
                    if not desc or amt <= 0 or not payer or not parts:
                        return self._send_json(400, {"error": "Fill description, positive amount & participants"})
                    eid = f"E{EXP_COUNTER}"
                    EXP_COUNTER += 1
                    CATEGORIES[eid] = data.get("category", "Other")
                    g.add_expense(Expense(eid, desc, amt, payer, parts))
                elif path == "/api/settle-one":
                    debtor = next((u for u in g.members.values() if u.name == data["debtor"]), None)
                    creditor = next((u for u in g.members.values() if u.name == data["creditor"]), None)
                    amt = float(data["amount"])
                    if debtor and creditor and amt > 0:
                        eid = f"SET-{EXP_COUNTER}"
                        EXP_COUNTER += 1
                        g.add_expense(Expense(eid, f"Settlement: {debtor.name} -> {creditor.name}", amt, debtor, [creditor]))
                elif path == "/api/delete-expense":
                    eid = data["expense_id"]
                    kept = [e for e in g.expenses if e.expense_id != eid]
                    rebuild_group(ACTIVE_GROUP, kept)
                elif path == "/api/reset":
                    load_demo()
                save_state()
                self._send_json(200, get_snapshot())
            except Exception as e:
                self._send_json(400, {"error": str(e)})


if __name__ == "__main__":
    if not load_state():
        load_demo()
        save_state()
    server = ThreadingHTTPServer(("127.0.0.1", 0), SplitHandler)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}"
    print(f"\n🌿 SplitFlow Web App running at: {url}")
    print("   (Press Ctrl+C in terminal to stop)\n")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")