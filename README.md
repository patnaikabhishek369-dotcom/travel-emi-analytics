# Travel Bookings & EMI Risk Analytics

End-to-end analytics project on a travel booking app with a 6-month no-cost EMI option: revenue drivers, customer segments and EMI default risk.

**Full dashboard (PDF, 4 pages):** [powerbi/travel_emi_dashboard.pdf](powerbi/travel_emi_dashboard.pdf)

> **Note:** all data is synthetic (generated with Python). Patterns such as default rates by income band were built into the generator, so the focus of this project is the method and the business framing, not the data.

## Dashboard preview
| Revenue Overview | Customer Insights |
|---|---|
| ![Revenue](images/dashboard/page1_revenue.png) | ![Customers](images/dashboard/page2_customers.png) |
| **EMI Risk** | **Destination Map** |
| ![EMI](images/dashboard/page3_emi_risk.png) | ![Map](images/dashboard/page4_map.png) |

## Pipeline
`Python (generate, clean, RFM)` → `MySQL (16 advanced queries)` → `Excel (pivot validation)` → `Power BI (4-page interactive dashboard)`

| Step | Tool | What I did |
|---|---|---|
| 1 | Python (pandas, NumPy) | Generated 389,357 rows: 50,000 users, 190,587 bookings, 148,770 EMI instalments |
| 2 | Python (pandas, Matplotlib) | Removed 948 duplicate bookings, filled 1,905 missing destinations, built net revenue, lead time, days late; scored customers with RFM |
| 3 | MySQL | Loaded clean data; wrote 16 queries using CTEs and window functions (LAG, RANK, rolling average, running total) |
| 4 | Excel | Rebuilt 3 SQL results as pivot tables; totals matched SQL exactly |
| 5 | Power BI | Data model, 11 DAX measures, 4 pages, slicers, date range, metric switch, reset button, destination map |

## Key findings
- Net revenue: **Rs 20.5 crore**; cancellation rate **11.9%**; margin **14.0%**
- Holiday Packages are about 12% of bookings but about **65% of net revenue**
- EMI bookings have a **3x larger average ticket** (Rs 21,265 vs Rs 6,944) with the same cancellation rate
- Loyal and Champions customers generate about **76% of net revenue**
- EMI default rate is **4.9%**, but **9.0% for low-income customers vs 1.4% for high-income (6.4x)**
- Low-income customers hold **55% of unpaid EMI** (Rs 1.41 crore of Rs 2.56 crore)
- Suggested action: set lower EMI limits for the low-income segment

## Repository contents
```
├── 01_generate_data.py     synthetic data generator
├── 02_clean_eda_rfm.py     cleaning, EDA charts, RFM segments
├── sql/                    16 queries in 3 batches (revenue, EMI risk, customers)
├── powerbi/                .pbix dashboard and PDF export
└── images/                 dashboard, SQL, Excel and Python chart screenshots
```

## How to run
1. `pip install pandas numpy matplotlib`
2. `python 01_generate_data.py` then `python 02_clean_eda_rfm.py`
3. Load `data/clean/*.csv` into MySQL and run the files in `sql/`
4. Open the `.pbix` file in `powerbi/` and point it at `data/clean/`

## Skills shown
Python (pandas, NumPy, Matplotlib) · MySQL (CTEs, window functions) · Advanced Excel (pivot tables) · Power BI (DAX, data modelling, interactive design) · RFM segmentation · Business storytelling

## Limitations
Synthetic data; no real customer behaviour; EMI default patterns were assumed, not observed.

---
**Author:** Abhishek Patnaik · BBA (Data Analytics and HR Analytics), Shoolini University
