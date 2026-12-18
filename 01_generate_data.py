import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N_USERS, N_BOOKINGS = 50_000, 250_000
os.makedirs("data/raw", exist_ok=True)

# ---------- USERS ----------
cities = ["Bhubaneswar", "Delhi", "Mumbai", "Bengaluru", "Kolkata", "Hyderabad",
          "Chennai", "Pune", "Jaipur", "Lucknow", "Cuttack", "Ahmedabad"]
users = pd.DataFrame({
    "user_id": np.arange(1, N_USERS + 1),
    "city": rng.choice(cities, N_USERS),
    "age_group": rng.choice(["18-24", "25-34", "35-44", "45+"], N_USERS, p=[.25, .40, .22, .13]),
    "income_band": rng.choice(["Low", "Medium", "High"], N_USERS, p=[.30, .50, .20]),
    "channel": rng.choice(["Instagram", "Google", "Referral", "YouTube", "Direct"], N_USERS,
                          p=[.28, .30, .17, .15, .10]),
    "signup_date": pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 700, N_USERS), unit="D"),
})

# ---------- BOOKINGS ----------
cats = ["Hotel", "Flight", "Train", "Bus", "Activity", "Holiday Package"]
price = {"Hotel": 6000, "Flight": 8000, "Train": 1500, "Bus": 900, "Activity": 2000, "Holiday Package": 35000}
margin = {"Hotel": .14, "Flight": .05, "Train": .03, "Bus": .08, "Activity": .20, "Holiday Package": .18}
dests = ["Goa", "Manali", "Puri", "Jaipur", "Kerala", "Andaman", "Shimla", "Udaipur", "Darjeeling", "Ladakh"]

b = pd.DataFrame({
    "booking_id": np.arange(1, N_BOOKINGS + 1),
    "user_id": rng.integers(1, N_USERS + 1, N_BOOKINGS),
    "category": rng.choice(cats, N_BOOKINGS, p=[.30, .22, .12, .10, .14, .12]),
    "destination": rng.choice(dests, N_BOOKINGS),
})
b = b.merge(users[["user_id", "signup_date"]], on="user_id")
b["booking_date"] = b["signup_date"] + pd.to_timedelta(rng.integers(0, 700, N_BOOKINGS), unit="D")
b = b[b["booking_date"] <= "2026-06-30"].copy()
b["travel_date"] = b["booking_date"] + pd.to_timedelta(rng.integers(3, 90, len(b)), unit="D")
base = b["category"].map(price)
b["amount"] = (base * rng.lognormal(0, 0.35, len(b))).round(-1).astype(int)
b["margin_pct"] = b["category"].map(margin)
b["status"] = rng.choice(["Completed", "Cancelled"], len(b), p=[.88, .12])
emi_ok = b["amount"] >= 8000
b["payment_mode"] = np.where(emi_ok & (rng.random(len(b)) < 0.45), "EMI_6M", "Full")
b = b.drop(columns="signup_date").reset_index(drop=True)
b["booking_id"] = np.arange(1, len(b) + 1)

# ---------- EMI SCHEDULE ----------
emi_b = b[b["payment_mode"] == "EMI_6M"].merge(users[["user_id", "income_band"]], on="user_id")
emi = emi_b.loc[emi_b.index.repeat(6), ["booking_id", "booking_date", "amount", "income_band"]].copy()
emi["installment_no"] = np.tile(np.arange(1, 7), len(emi_b))
emi["due_date"] = emi["booking_date"] + pd.to_timedelta(30 * emi["installment_no"], unit="D")
emi["emi_amount"] = (emi["amount"] / 6).round(0).astype(int)

risk = emi["income_band"].map({"Low": .18, "Medium": .08, "High": .03})
r = rng.random(len(emi))
emi["status"] = np.select([r < risk * 0.5, r < risk], ["Defaulted", "Late"], default="Paid")
delay = np.where(emi["status"] == "Late", rng.integers(1, 25, len(emi)), 0)
emi["paid_date"] = np.where(emi["status"] == "Defaulted", pd.NaT,
                            emi["due_date"] + pd.to_timedelta(delay, unit="D"))
emi = emi.drop(columns=["booking_date", "amount", "income_band"]).reset_index(drop=True)
emi.insert(0, "emi_id", np.arange(1, len(emi) + 1))

# ---------- MESSY DATA (for cleaning in Step 2) ----------
b.loc[b.sample(frac=0.01, random_state=1).index, "destination"] = None
b = pd.concat([b, b.sample(frac=0.005, random_state=2)], ignore_index=True)

# ---------- SAVE ----------
users.to_csv("data/raw/users.csv", index=False)
b.to_csv("data/raw/bookings.csv", index=False)
emi.to_csv("data/raw/emi_schedule.csv", index=False)

print(f"users: {len(users):,} | bookings: {len(b):,} | emi rows: {len(emi):,}")
print(f"Total rows: {len(users) + len(b) + len(emi):,}")
