import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("data/clean", exist_ok=True)
os.makedirs("images", exist_ok=True)

# ---------- LOAD ----------
users = pd.read_csv("data/raw/users.csv", parse_dates=["signup_date"])
bookings = pd.read_csv("data/raw/bookings.csv", parse_dates=["booking_date", "travel_date"])
emi = pd.read_csv("data/raw/emi_schedule.csv", parse_dates=["due_date", "paid_date"])
print("RAW rows:", len(users), len(bookings), len(emi))

# ---------- CLEAN ----------
dups = bookings.duplicated("booking_id").sum()
nulls = bookings["destination"].isna().sum()
bookings = bookings.drop_duplicates("booking_id").copy()
bookings["destination"] = bookings["destination"].fillna("Unknown")
print(f"Removed {dups:,} duplicate bookings, filled {nulls:,} missing destinations")

# ---------- NEW COLUMNS ----------
bookings["booking_month"] = bookings["booking_date"].dt.to_period("M").astype(str)
bookings["lead_days"] = (bookings["travel_date"] - bookings["booking_date"]).dt.days
bookings["net_revenue"] = (bookings["amount"] * bookings["margin_pct"]).round(0)
bookings.loc[bookings["status"] == "Cancelled", "net_revenue"] = 0
emi["days_late"] = (emi["paid_date"] - emi["due_date"]).dt.days.fillna(0).astype(int)
emi["is_defaulted"] = (emi["status"] == "Defaulted").astype(int)
emi = emi.merge(bookings[["booking_id", "user_id"]], on="booking_id", how="left")
emi = emi.merge(users[["user_id", "income_band"]], on="user_id", how="left")

# ---------- EDA (printed) ----------
done = bookings[bookings["status"] == "Completed"]
print("\n--- KEY NUMBERS ---")
print(f"Gross booking value (completed): Rs {done['amount'].sum():,.0f}")
print(f"Net revenue: Rs {bookings['net_revenue'].sum():,.0f}")
print(f"Cancellation rate: {(bookings['status'] == 'Cancelled').mean():.1%}")
print(f"EMI share of bookings: {(bookings['payment_mode'] == 'EMI_6M').mean():.1%}")
print(f"EMI default rate (instalments): {emi['is_defaulted'].mean():.1%}")
print("\nDefault rate by income band:")
print((emi.groupby("income_band")["is_defaulted"].mean() * 100).round(1).astype(str) + "%")
print("\nTop 5 destinations by net revenue:")
print(bookings.groupby("destination")["net_revenue"].sum().sort_values(ascending=False).head(5))

# ---------- CHARTS ----------
m = bookings.groupby("booking_month")["net_revenue"].sum()
plt.figure(figsize=(10, 4)); m.plot(color="#1f77b4")
plt.title("Monthly Net Revenue"); plt.ylabel("Rs"); plt.tight_layout()
plt.savefig("images/1_monthly_revenue.png", dpi=150); plt.close()

c = bookings.groupby("category")["net_revenue"].sum().sort_values()
plt.figure(figsize=(8, 4)); c.plot(kind="barh", color="#2ca02c")
plt.title("Net Revenue by Category"); plt.tight_layout()
plt.savefig("images/2_category_revenue.png", dpi=150); plt.close()

d = (emi.groupby("income_band")["is_defaulted"].mean() * 100).reindex(["Low", "Medium", "High"])
plt.figure(figsize=(6, 4)); d.plot(kind="bar", color=["#d62728", "#ff7f0e", "#2ca02c"], rot=0)
plt.title("EMI Default Rate by Income Band (%)"); plt.tight_layout()
plt.savefig("images/3_default_by_income.png", dpi=150); plt.close()

# ---------- RFM ----------
snap = bookings["booking_date"].max() + pd.Timedelta(days=1)
rfm = done.groupby("user_id").agg(
    recency=("booking_date", lambda s: (snap - s.max()).days),
    frequency=("booking_id", "count"),
    monetary=("amount", "sum")).reset_index()
rfm["R"] = pd.qcut(rfm["recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm["F"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["M"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["score"] = rfm["R"] + rfm["F"] + rfm["M"]
rfm["segment"] = pd.cut(rfm["score"], [0, 6, 9, 12, 15],
                        labels=["At Risk", "Potential", "Loyal", "Champions"])
print("\n--- RFM SEGMENTS ---")
print(rfm["segment"].value_counts())
s = rfm["segment"].value_counts().reindex(["Champions", "Loyal", "Potential", "At Risk"])
plt.figure(figsize=(6, 4)); s.plot(kind="bar", color="#9467bd", rot=0)
plt.title("Customer Segments (RFM)"); plt.tight_layout()
plt.savefig("images/4_rfm_segments.png", dpi=150); plt.close()

# ---------- SAVE CLEAN DATA ----------
users.merge(rfm[["user_id", "recency", "frequency", "monetary", "score", "segment"]],
            on="user_id", how="left").to_csv("data/clean/users_clean.csv", index=False)
bookings.to_csv("data/clean/bookings_clean.csv", index=False)
emi.to_csv("data/clean/emi_clean.csv", index=False)
print("\nDONE. Check data/clean and images folders.")
