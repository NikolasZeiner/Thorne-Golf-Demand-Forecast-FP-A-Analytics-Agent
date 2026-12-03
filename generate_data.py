"""
Thorne Golf Co. - simulated sales data for a demand forecasting and Power BI portfolio project.

Thorne Golf is a FICTIONAL golf equipment company. All data is generated with a fixed seed.
Weekly sell-in sales by SKU and retailer account, Jan 2023 through Oct 2026, plus product, retailer,
calendar, launch and monthly target tables.

A few realistic data issues are included on purpose so the Power Query cleanup step has real work to do
(see docs/data_dictionary.md, "Known data issues").
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20261127
rng = np.random.default_rng(SEED)
OUT = Path(__file__).resolve().parents[1] / "data"
OUT.mkdir(parents=True, exist_ok=True)

weeks = pd.date_range("2023-01-07", "2026-10-31", freq="W-SAT")   # week ending Saturday

# ------------------------------------------------------------------ products
P = [
    # sku, name, category, model_family, launch_date, msrp, unit_cost, base_weekly_units (per avg account)
    ("DR-24A", "Summit Driver 24", "Drivers", "Summit 24", "2024-01-13", 549, 205, 1.8),
    ("DR-24B", "Summit Max Driver 24", "Drivers", "Summit 24", "2024-01-13", 549, 210, 1.5),
    ("DR-22A", "Ridge Driver 22", "Drivers", "Ridge 22", "2022-01-15", 499, 190, 1.6),
    ("DR-26A", "Apex Driver 26", "Drivers", "Apex 26", "2026-01-10", 599, 225, 2.0),
    ("FW-24A", "Summit Fairway 24", "Fairway Woods", "Summit 24", "2024-01-13", 349, 128, 0.9),
    ("FW-26A", "Apex Fairway 26", "Fairway Woods", "Apex 26", "2026-01-10", 379, 140, 1.0),
    ("HY-23A", "Mesa Hybrid", "Hybrids", "Mesa 23", "2023-02-04", 279, 98, 1.1),
    ("HY-25A", "Mesa Hybrid 25", "Hybrids", "Mesa 25", "2025-02-08", 299, 105, 1.2),
    ("IR-23A", "Forge Irons (7-pc)", "Irons", "Forge 23", "2023-08-05", 1199, 455, 0.55),
    ("IR-23B", "Forge Pro Irons (7-pc)", "Irons", "Forge 23", "2023-08-05", 1399, 520, 0.35),
    ("IR-25A", "Forge Irons 25 (7-pc)", "Irons", "Forge 25", "2025-08-09", 1299, 480, 0.6),
    ("IR-25B", "Forge Pro Irons 25 (7-pc)", "Irons", "Forge 25", "2025-08-09", 1499, 545, 0.4),
    ("WD-23A", "Canyon Wedge", "Wedges", "Canyon 23", "2023-03-04", 179, 58, 2.2),
    ("WD-25A", "Canyon Wedge 25", "Wedges", "Canyon 25", "2025-03-08", 189, 61, 2.4),
    ("WD-25B", "Canyon Low Bounce 25", "Wedges", "Canyon 25", "2025-03-08", 189, 61, 1.1),
    ("PT-21A", "Arroyo Blade Putter", "Putters", "Arroyo", "2021-05-01", 299, 92, 1.0),
    ("PT-21B", "Arroyo Mallet Putter", "Putters", "Arroyo", "2021-05-01", 329, 101, 1.1),
    ("PT-25A", "Dune Mallet Putter", "Putters", "Dune", "2025-05-03", 379, 118, 1.0),
    ("BL-01", "Tour Ball (dozen)", "Golf Balls", "Tour", "2020-01-01", 55, 19, 14.0),
    ("BL-02", "Distance Ball (dozen)", "Golf Balls", "Distance", "2020-01-01", 32, 11, 18.0),
    ("BL-03", "Soft Ball (dozen)", "Golf Balls", "Soft", "2020-01-01", 28, 9.5, 12.0),
    ("BG-01", "Trail Stand Bag", "Bags", "Trail", "2020-01-01", 279, 104, 0.8),
    ("BG-02", "Cart Bag Pro", "Bags", "Cart", "2020-01-01", 329, 122, 0.6),
    ("AC-01", "Leather Glove", "Accessories", "Glove", "2020-01-01", 26, 7, 9.0),
]
products = pd.DataFrame(P, columns=["sku", "product_name", "category", "model_family", "launch_date",
                                    "msrp", "unit_cost", "base_units"])
products["launch_date"] = pd.to_datetime(products.launch_date)
# successor relationships: when the new model launches, the old model winds down and gets discounted
successor = {"DR-22A": "2024-01-13", "DR-24A": "2026-01-10", "DR-24B": "2026-01-10", "FW-24A": "2026-01-10",
             "HY-23A": "2025-02-08", "IR-23A": "2025-08-09", "IR-23B": "2025-08-09", "WD-23A": "2025-03-08"}
products["discontinued_date"] = products.sku.map(lambda s: successor.get(s))

# ------------------------------------------------------------------ retailers
regions = ["Southwest", "West", "Southeast", "Northeast", "Midwest", "Texas"]
region_season_shift = {"Southwest": -6, "West": -2, "Southeast": -3, "Texas": -3, "Northeast": 3, "Midwest": 2}
R = []
rid = 101
names_gg = ["Desert Highlands CC", "Pinnacle Peak GC", "Ocotillo Club", "Lakeside CC", "Heron Bay GC",
            "Magnolia Springs CC", "Stone Ridge GC", "Prairie Dunes Club", "Blue Ridge CC", "Harbor Links",
            "Cypress Point Club", "Mesquite Hills GC", "Oak Hollow CC", "Pine Valley Links", "Red Rock CC",
            "Sandpiper GC", "Copper Creek CC", "Granite Bay GC", "Willow Bend CC", "Eagle Crest GC",
            "Silver Lake CC", "Falcon Ridge GC", "Juniper Hills CC", "Bayside Links"]
names_off = ["Fairway Superstore - Phoenix", "Fairway Superstore - Dallas", "Fairway Superstore - Atlanta",
             "Fairway Superstore - Chicago", "Fairway Superstore - Boston", "Fairway Superstore - San Diego",
             "Links Outlet - Las Vegas", "Links Outlet - Orlando", "Links Outlet - Denver",
             "Tee Time Sports - Houston", "Tee Time Sports - Charlotte", "Tee Time Sports - Seattle"]
names_on = ["ThorneGolf.com", "GolfGear Online", "SwingShop Online", "Marketplace Partner"]
for n in names_gg:
    R.append((f"R{rid}", n, "Green Grass", rng.choice(regions), round(float(rng.lognormal(-0.25, 0.35)), 2))); rid += 1
for n in names_off:
    reg = {"Phoenix": "Southwest", "Las Vegas": "Southwest", "San Diego": "West", "Seattle": "West", "Denver": "West",
           "Dallas": "Texas", "Houston": "Texas", "Atlanta": "Southeast", "Orlando": "Southeast", "Charlotte": "Southeast",
           "Chicago": "Midwest", "Boston": "Northeast"}[n.split(" - ")[1]]
    R.append((f"R{rid}", n, "Off-Course Retail", reg, round(float(rng.lognormal(1.0, 0.25)), 2))); rid += 1
for n in names_on:
    R.append((f"R{rid}", n, "Online", "National", round(float(rng.lognormal(1.2, 0.3)), 2))); rid += 1
retailers = pd.DataFrame(R, columns=["retailer_id", "retailer_name", "channel", "region", "size_index"])

# ------------------------------------------------------------------ demand drivers
def season_index(week_end, shift_weeks):
    w = (week_end.isocalendar().week + shift_weeks - 1) % 52 + 1
    base = 0.55 + 0.75 * np.exp(-((w - 20) / 9.5) ** 2)       # spring/early-summer peak
    if 23 <= w <= 25:                                           # Father's Day lift
        base *= 1.25
    return base

holiday_cats = {"Golf Balls": 1.6, "Bags": 1.5, "Accessories": 1.5, "Putters": 1.25}
growth = {2023: 1.00, 2024: 1.05, 2025: 1.08, 2026: 1.10}
channel_mix = {"Green Grass": {"Golf Balls": 1.4, "Accessories": 1.5, "Irons": 0.8},
               "Off-Course Retail": {"Irons": 1.2, "Drivers": 1.1},
               "Online": {"Golf Balls": 1.2, "Bags": 1.3}}
fit_share = {"Drivers": 0.35, "Fairway Woods": 0.25, "Hybrids": 0.2, "Irons": 0.6, "Wedges": 0.3, "Putters": 0.25}


def lifecycle(prod, wk):
    """launch spike, decay to steady state, wind-down after successor launches"""
    if wk < prod.launch_date:
        return 0.0, 0.0
    age = (wk - prod.launch_date).days / 7
    f = 1.0 + 1.6 * np.exp(-age / 10)                           # launch spike
    disc = 0.0
    if pd.notna(prod.discontinued_date):
        dd = pd.Timestamp(prod.discontinued_date)
        if wk >= dd:
            gone = (wk - dd).days / 7
            f *= 0.55 * np.exp(-gone / 14)
            disc = 0.25 if gone < 20 else 0.35
        elif (dd - wk).days / 7 < 8:
            disc = 0.10
    return f, disc


rows = []
promo_weeks = set(pd.to_datetime(["2023-05-27", "2023-11-25", "2024-05-25", "2024-11-30", "2025-05-24",
                                  "2025-11-29", "2026-05-23"]))
for wk in weeks:
    yr_g = growth[wk.year]
    promo = wk in promo_weeks
    hol = wk.month == 12 or (wk.month == 11 and wk.day >= 20)
    for _, p in products.iterrows():
        lf, disc = lifecycle(p, wk)
        if lf == 0:
            continue
        hol_lift = holiday_cats.get(p.category, 1.0) if hol else 1.0
        for _, r in retailers.iterrows():
            shift = region_season_shift.get(r.region, 0)
            mean = (p.base_units * r.size_index * season_index(wk, shift) * yr_g * lf * hol_lift
                    * channel_mix.get(r.channel, {}).get(p.category, 1.0))
            d = disc + (0.15 if promo else 0.0)
            mean *= (1 + 1.8 * d)                               # price elasticity
            units = rng.poisson(max(mean, 0) * rng.gamma(4, 0.25))
            if units == 0:
                continue
            price = p.msrp * (1 - d)
            fit = int(rng.binomial(units, fit_share.get(p.category, 0.0) * (1.3 if r.channel == "Green Grass" else 0.8)))
            rows.append([wk.date(), p.sku, r.retailer_id, units, round(units * p.msrp, 2),
                         round(units * p.msrp * d, 2), round(units * price, 2), round(units * p.unit_cost, 2), fit])
sales = pd.DataFrame(rows, columns=["week_ending", "sku", "retailer_id", "units", "gross_revenue",
                                    "discount_amount", "net_revenue", "cogs", "custom_fit_units"])

# ------------------------------------------------------------------ planted data issues (for Power Query practice)
issues = []
dup = sales[(sales.retailer_id == "R112") & (pd.to_datetime(sales.week_ending).dt.to_period("M") == pd.Period("2025-04", "M"))]
sales = pd.concat([sales, dup], ignore_index=True)
issues.append(f"Duplicate rows: retailer R112, April 2025 loaded twice ({len(dup)} rows).")
ret_idx = sales.sample(40, random_state=SEED).index
ret = sales.loc[ret_idx].copy()
for c in ["units", "gross_revenue", "discount_amount", "net_revenue", "cogs"]:
    ret[c] = -ret[c].abs().clip(upper=None)
ret["units"] = -1; ret["custom_fit_units"] = 0
ret["gross_revenue"] = -products.set_index("sku").loc[ret.sku, "msrp"].values
ret["net_revenue"] = ret["gross_revenue"]; ret["discount_amount"] = 0
ret["cogs"] = -products.set_index("sku").loc[ret.sku, "unit_cost"].values
sales = pd.concat([sales, ret], ignore_index=True)
issues.append("Returns: 40 rows with negative units are legitimate returns, not errors. Keep them, but separate gross and net units.")
miss = retailers.sample(2, random_state=SEED).index
retailers.loc[miss, "region"] = ""
issues.append("Retailer master: 2 accounts have a blank region.")
sales["sku"] = sales["sku"].astype(str)
lower = sales.sample(25, random_state=SEED + 1).index
sales.loc[lower, "sku"] = sales.loc[lower, "sku"].str.lower()
issues.append("25 sales rows have lowercase SKU codes that won't match the product table until trimmed and uppercased.")
sales = sales.sort_values(["week_ending", "retailer_id", "sku"]).reset_index(drop=True)

# ------------------------------------------------------------------ monthly targets (budget) by category, FY2026
s26 = sales[(pd.to_datetime(sales.week_ending).dt.year == 2025) & (sales.units > 0)].copy()
s26 = s26.merge(products[["sku", "category"]], on="sku", how="left")
s26["month"] = pd.to_datetime(s26.week_ending).dt.month
base = s26.groupby(["category", "month"]).net_revenue.sum()
plan_growth = {"Drivers": 1.18, "Fairway Woods": 1.12, "Hybrids": 1.04, "Irons": 1.05, "Wedges": 1.04,
               "Putters": 1.06, "Golf Balls": 1.05, "Bags": 1.03, "Accessories": 1.03}
targets = (base.reset_index().assign(target_net_revenue=lambda d: (d.net_revenue * d.category.map(plan_growth)).round(-2),
                                     month_start=lambda d: pd.to_datetime("2026-" + d.month.astype(str).str.zfill(2) + "-01").dt.date)
           [["month_start", "category", "target_net_revenue"]])

# ------------------------------------------------------------------ calendar
cal = pd.DataFrame({"date": pd.date_range("2023-01-01", "2027-12-31", freq="D")})
cal["year"] = cal.date.dt.year; cal["quarter"] = "Q" + cal.date.dt.quarter.astype(str)
cal["month_num"] = cal.date.dt.month; cal["month_name"] = cal.date.dt.strftime("%b")
cal["year_month"] = cal.date.dt.strftime("%Y-%m"); cal["week_ending"] = (cal.date + pd.to_timedelta((5 - cal.date.dt.weekday) % 7, "D")).dt.date
cal["season"] = cal.month_num.map(lambda m: "Peak (Mar-Jun)" if 3 <= m <= 6 else ("Holiday (Nov-Dec)" if m >= 11 else "Shoulder"))
cal["date"] = cal.date.dt.date

launches = products[products.launch_date >= "2023-01-01"][["sku", "product_name", "model_family", "category", "launch_date"]].copy()
launches["launch_date"] = launches.launch_date.dt.date


# ------------------------------------------------------------------ promotion calendar (module 3: statistics)
promo = pd.DataFrame({"week_ending": sorted(d.date() for d in promo_weeks)})
promo["promo_name"] = ["Memorial Day Sale" if d.month == 5 else "Black Friday Sale" for d in pd.to_datetime(promo.week_ending)]
promo["extra_discount_pct"] = 0.15
promo.to_csv(OUT / "promo_calendar.csv", index=False)

# ------------------------------------------------------------------ operating expenses (module 5: FP&A)
s_pos = sales[sales.units > 0].copy()
s_pos["month_start"] = pd.to_datetime(s_pos.week_ending).dt.to_period("M").dt.to_timestamp()
rev_m = s_pos.groupby("month_start").net_revenue.sum()
launch_months = set(pd.to_datetime(["2024-01-01", "2024-02-01", "2026-01-01", "2026-02-01", "2026-03-01",
                                    "2025-08-01", "2023-08-01"]))
opex_rows = []
for m, rev in rev_m.items():
    yrs = m.year - 2023
    sm = rev * 0.11 * rng.normal(1, 0.05) + (180000 if m in launch_months else 0)          # sales & marketing
    if m.year == 2026 and m.month in (1, 2, 3):
        sm += 95000                                                                           # Apex launch overspend
    rd = 165000 * (1.04 ** yrs) * rng.normal(1, 0.04)
    if m.year == 2026 and m.month >= 4:
        rd *= 0.82                                                                            # two open engineer roles
    ga = 210000 * (1.03 ** yrs) * rng.normal(1, 0.03)
    ful = rev * (0.045 if m < pd.Timestamp("2026-01-01") else 0.054) * rng.normal(1, 0.04)  # freight rates up in 2026
    for dept, amt in (("Sales & Marketing", sm), ("Research & Development", rd), ("General & Administrative", ga),
                      ("Fulfillment & Freight", ful)):
        opex_rows.append([m.date(), dept, round(amt, 2)])
opex = pd.DataFrame(opex_rows, columns=["month_start", "department", "actual_opex"])
opex.to_csv(OUT / "fact_opex_monthly.csv", index=False)

o25 = opex[pd.to_datetime(opex.month_start).dt.year == 2025].copy()
o25["month"] = pd.to_datetime(o25.month_start).dt.month
bud_growth = {"Sales & Marketing": 1.08, "Research & Development": 1.05, "General & Administrative": 1.03,
              "Fulfillment & Freight": 1.06}
ob = o25.groupby(["department", "month"]).actual_opex.sum().reset_index()
ob["budget_opex"] = (ob.actual_opex * ob.department.map(bud_growth)).round(-2)
ob.loc[(ob.department == "Sales & Marketing") & (ob.month.isin([1, 2])), "budget_opex"] += 120000   # planned Apex launch spend
ob["month_start"] = pd.to_datetime("2026-" + ob.month.astype(str).str.zfill(2) + "-01").dt.date
ob[["month_start", "department", "budget_opex"]].to_csv(OUT / "fact_opex_budget_2026.csv", index=False)
print("opex rows", len(opex), "budget rows", len(ob))

products_out = products.drop(columns="base_units").copy()
products_out["launch_date"] = products_out.launch_date.dt.date
products_out.to_csv(OUT / "dim_product.csv", index=False)
retailers.drop(columns="size_index").to_csv(OUT / "dim_retailer.csv", index=False)
cal.to_csv(OUT / "dim_date.csv", index=False)
sales.to_csv(OUT / "fact_sales_weekly.csv", index=False)
targets.to_csv(OUT / "fact_targets_monthly_2026.csv", index=False)
launches.to_csv(OUT / "product_launches.csv", index=False)
(OUT.parent / "docs").mkdir(exist_ok=True)
(OUT.parent / "docs" / "known_data_issues.txt").write_text("\n".join("- " + i for i in issues) + "\n")
print({f.name: sum(1 for _ in open(f)) - 1 for f in sorted(OUT.glob("*.csv"))})
