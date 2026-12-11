"""
simulate_data.py
================
Generates data_raw.csv for the project
"Improving Parking Efficiency and Reducing Visitor Waiting Time at MEGA
Shopping Malls in Kazakhstan: A Data Analytics Study".

IMPORTANT - THIS IS SIMULATED DATA.
MEGA does not publish operational parking data (entries per hour, occupancy,
queue times). No such dataset exists on data.egov.kz or stat.gov.kz.
This script therefore builds a SIMULATED hourly parking log whose structure
and scale are anchored to real public figures (listed below with sources).
None of the rows are real MEGA records.

Every parameter is tagged:
  [REAL]       taken directly from a public source (URL in README / data_note)
  [DERIVED]    calculated from real figures with a stated formula
  [ASSUMPTION] analyst assumption, stated openly, not verified

How it works (3 stages):
  1. simulate_panel()  - simulates every opening hour (10:00-21:59) of every
                         day of 2025 for the 3 malls (3 x 365 x 12 = 13,140
                         mall-hours) with a simple queue / stock-flow model.
  2. sample_log()      - draws 2 random hour-slots per mall per day
                         (= 2,190 observations), i.e. an "observation log".
  3. add_raw_noise()   - adds realistic recording problems (mixed formats,
                         units, typos, missing values, duplicates, impossible
                         values) so that cleaning can be demonstrated.

Run:  python simulate_data.py      -> writes data_raw.csv
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 2025  # single documented random seed; every random draw derives from it

# --------------------------------------------------------------------------
# 1. PARAMETERS
# --------------------------------------------------------------------------
STUDY_START = "2025-01-01"
STUDY_END = "2025-12-31"
OPEN_HOURS = list(range(10, 22))  # hour slots 10:00 ... 21:00 (mall open 10-22) [REAL, 2GIS listing]

MALLS = {
    # capacity: [REAL] MEGA Alma-Ata 1,740 and MEGA Park 1,119 spaces (BES.media, 16.07.2024);
    #           MEGA Silk Way 440 own + 1,700 adjacent = 2,140 (Astana Dept. of Motor Roads via WEproject, 04.03.2017)
    # mean_daily_cars: [ASSUMPTION, cross-checked against REAL revenue] - see calibration_check()
    # lanes: number of entry lanes [ASSUMPTION]
    # long_stay: cars of staff / long-stay users occupying spaces all day [ASSUMPTION]
    "MEGA Alma-Ata": dict(city="Almaty", capacity=1740, mean_daily_cars=5600, lanes=6, long_stay=350),
    "MEGA Park": dict(city="Almaty", capacity=1119, mean_daily_cars=3500, lanes=4, long_stay=250),
    "MEGA Silk Way": dict(city="Astana", capacity=2140, mean_daily_cars=4400, lanes=6, long_stay=300),
}

MEAN_STAY_MIN = 112  # [REAL] average visit length, Kapital.kz 20.02.2026
P_LEAVE_OLD = 1 - np.exp(-60 / MEAN_STAY_MIN)  # share of cars present at start of hour that leave within the hour
P_LEAVE_NEW = 1 - np.exp(-30 / MEAN_STAY_MIN)  # share of newly admitted cars that leave within the same hour
GATE_RATE_PER_LANE = 360  # cars/hour per lane = 10 s per car at barrier [ASSUMPTION]
BALK_SHARE = 0.35         # share of cars that give up when no space is available [ASSUMPTION]
QUEUE_MAX = 150           # max cars that physically fit in the entry queue [ASSUMPTION]

# Day-of-week demand factors [ASSUMPTION, anchored on REAL ratio]:
# Astana Dept. of Motor Roads expected 30,000 visitors on weekdays vs 45,000 on weekends
# for MEGA Silk Way (ratio 1.5) -> Saturday 1.50, Sunday 1.40.
DOW_FACTOR = {0: 1.00, 1: 1.00, 2: 1.00, 3: 1.00, 4: 1.12, 5: 1.50, 6: 1.40}
HOLIDAY_FACTOR = 1.40  # public holiday on a weekday behaves like a Sunday [ASSUMPTION]

# Monthly seasonality [ASSUMPTION] - December shopping peak, quieter late winter
MONTH_FACTOR = {1: 0.90, 2: 0.88, 3: 0.98, 4: 0.95, 5: 0.97, 6: 0.95,
                7: 0.97, 8: 1.00, 9: 0.98, 10: 1.00, 11: 1.08, 12: 1.20}

# Share of daily arrivals by hour slot 10..21 [ASSUMPTION]
PROFILE_WORKDAY = [0.045, 0.055, 0.075, 0.085, 0.080, 0.080, 0.085, 0.100, 0.115, 0.110, 0.095, 0.075]
PROFILE_DAYOFF = [0.040, 0.060, 0.095, 0.110, 0.110, 0.105, 0.100, 0.095, 0.090, 0.080, 0.065, 0.050]

# Official days off in Kazakhstan, 2025 (five-day week) [REAL]
# Source: Law of RK "On holidays" + Ministry of Labour transfer orders, compiled by bcc.kz;
# 3 Jan transfer confirmed on gov.kz (Ministry of Labour).
PUBLIC_HOLIDAYS_2025 = [
    "2025-01-01", "2025-01-02", "2025-01-03", "2025-01-04", "2025-01-07",
    "2025-03-08", "2025-03-10", "2025-03-21", "2025-03-22", "2025-03-23", "2025-03-24", "2025-03-25",
    "2025-05-01", "2025-05-07", "2025-05-09", "2025-06-06",
    "2025-07-06", "2025-07-07", "2025-08-30", "2025-09-01",
    "2025-10-25", "2025-10-27", "2025-12-16",
]
WORKING_WEEKENDS_2025 = ["2025-01-05"]  # Sunday 5 Jan 2025 was a working day (transfer) [REAL]

# Special event days
#  sale_event   : MEGA Black Friday sale ran 1-29 Nov 2025 (BES.media, 26.11.2025) [REAL];
#                 the final two days (Black Friday 28 Nov + 29 Nov) are treated as event days.
#  pre_new_year : 26-30 Dec 2025, pre-New-Year gift shopping [dates REAL calendar, effect ASSUMPTION]
#  mall_event   : concerts / sport broadcasts / shows. MEGA holds 300+ events a year across
#                 3 malls (Kapital.kz) [REAL]; we assume 24 "major" event days per mall,
#                 2 per month, with RANDOM dates [ASSUMPTION - dates are simulated]
SALE_DAYS = ["2025-11-28", "2025-11-29"]
PRE_NY_DAYS = ["2025-12-26", "2025-12-27", "2025-12-28", "2025-12-29", "2025-12-30"]
SALE_FACTOR = 1.35          # [ASSUMPTION]
PRE_NY_FACTOR = 1.30        # [ASSUMPTION]
EVENT_EVENING_FACTOR = 1.45  # extra arrivals 17:00-21:59 on a mall-event day [ASSUMPTION]
EVENT_EVENING_HOURS = [17, 18, 19, 20, 21]
EVENTS_PER_MONTH = 2


def calibration_check() -> dict:
    """Triangulates the daily car volumes used in MALLS against real figures.

    (a) Visitors -> cars:
        47 mln visits in 2025 across 3 malls [REAL, Kapital.kz 20.02.2026].
        Simulated car entries = 13,500/day = 4.93 mln/yr -> 0.105 cars per visit,
        i.e. ~19% of visitors arriving by private car at 1.8 persons per car [ASSUMPTION].
    (b) Paid-ticket lower bound for the two Almaty malls:
        parking revenue 2023 = 1.2 bn KZT [REAL, Mega Center Management consolidated
        financial statements, reported by BES.media 16.07.2024]; revenue under IFRS is
        shown without 12% VAT -> 1.344 bn KZT gross [DERIVED];
        average paid ticket 560 KZT under the 2023 tariff (500 KZT up to 2 h, 700 KZT
        2-4 h, ...) [ASSUMPTION]; traffic growth 2023->2025 +17.5% [ASSUMPTION; 2024 = 43 mln+,
        2025 = 47 mln, REAL].
        If simulated Almaty entries exceed the paid lower bound by 10-30%, the gap is
        consistent with free (<15 min) and validated stays.
    """
    sim_daily_total = sum(m["mean_daily_cars"] for m in MALLS.values())
    sim_year_total = sim_daily_total * 365
    cars_per_visit = sim_year_total / 47e6
    gross_rev_2023 = 1.2e9 * 1.12
    paid_entries_2023 = gross_rev_2023 / 560
    paid_entries_2025 = paid_entries_2023 * 1.175
    sim_almaty_year = (MALLS["MEGA Alma-Ata"]["mean_daily_cars"] + MALLS["MEGA Park"]["mean_daily_cars"]) * 365
    return {
        "simulated_car_entries_per_year_all_malls": round(sim_year_total),
        "cars_per_visit": round(cars_per_visit, 3),
        "paid_entries_lower_bound_2025_almaty": round(paid_entries_2025),
        "simulated_entries_2025_almaty": round(sim_almaty_year),
        "ratio_simulated_to_paid_lower_bound": round(sim_almaty_year / paid_entries_2025, 2),
    }


# --------------------------------------------------------------------------
# 2. CALENDAR
# --------------------------------------------------------------------------
def build_calendar(rng: np.random.Generator) -> pd.DataFrame:
    dates = pd.date_range(STUDY_START, STUDY_END, freq="D")
    hol = set(pd.to_datetime(PUBLIC_HOLIDAYS_2025))
    work_we = set(pd.to_datetime(WORKING_WEEKENDS_2025))
    rows = []
    for mall in MALLS:
        # random mall-event dates: 2 per month, preferring Fri/Sat/Sun (60%)
        ev_dates = set()
        for m in range(1, 13):
            month_days = [d for d in dates if d.month == m
                          and d.strftime("%Y-%m-%d") not in SALE_DAYS + PRE_NY_DAYS]
            weights = np.array([3.0 if d.dayofweek >= 4 else 1.0 for d in month_days])
            pick = rng.choice(len(month_days), size=EVENTS_PER_MONTH, replace=False, p=weights / weights.sum())
            ev_dates.update(month_days[i] for i in pick)
        for d in dates:
            is_weekend = int(d.dayofweek >= 5)
            is_hol = int(d in hol)
            is_day_off = int((is_weekend or is_hol) and d not in work_we)
            ds = d.strftime("%Y-%m-%d")
            if ds in SALE_DAYS:
                ev = "sale_event"
            elif ds in PRE_NY_DAYS:
                ev = "pre_new_year"
            elif d in ev_dates:
                ev = "mall_event"
            else:
                ev = "none"
            rows.append(dict(date=d, mall=mall, is_weekend=is_weekend, is_public_holiday=is_hol,
                             is_day_off=is_day_off, event_type=ev))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 3. HOURLY STOCK-FLOW + QUEUE MODEL
# --------------------------------------------------------------------------
def simulate_panel(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cal = build_calendar(rng)

    # daily demand factor
    f = []
    for r in cal.itertuples():
        base = HOLIDAY_FACTOR if (r.is_public_holiday and r.date.dayofweek < 5) else DOW_FACTOR[r.date.dayofweek]
        if not r.is_day_off and r.date.dayofweek >= 5:  # working weekend (5 Jan)
            base = DOW_FACTOR[0]
        base *= MONTH_FACTOR[r.date.month]
        if r.event_type == "sale_event":
            base *= SALE_FACTOR
        elif r.event_type == "pre_new_year":
            base *= PRE_NY_FACTOR
        f.append(base)
    cal["demand_factor"] = f
    cal["day_noise"] = rng.lognormal(0.0, 0.10, len(cal))

    out = []
    for mall, p in MALLS.items():
        sub = cal[cal.mall == mall].copy()
        # scale so that the annual mean of daily cars equals mean_daily_cars
        raw_factor = sub.demand_factor * sub.day_noise
        sub["daily_cars"] = p["mean_daily_cars"] * raw_factor / raw_factor.mean()
        cap, lanes = p["capacity"], p["lanes"]
        gate_cap = lanes * GATE_RATE_PER_LANE
        for r in sub.itertuples():
            profile = PROFILE_DAYOFF if r.is_day_off else PROFILE_WORKDAY
            long_stay = int(round(p["long_stay"] * rng.uniform(0.85, 1.15)))
            occ_v = r.daily_cars * 0.01           # visitor cars already inside at 10:00
            queue = 0.0
            for i, h in enumerate(OPEN_HOURS):
                lam = r.daily_cars * profile[i]
                if r.event_type == "mall_event" and h in EVENT_EVENING_HOURS:
                    lam *= EVENT_EVENING_FACTOR
                arrivals = rng.poisson(lam * rng.lognormal(0.0, 0.08))

                dep_old = occ_v * P_LEAVE_OLD
                free_start = cap - long_stay - occ_v
                space_flow = max(free_start + dep_old, 0.0)
                demand = arrivals + queue
                adm_cap = min(gate_cap, space_flow / (1 - P_LEAVE_NEW))
                admitted = min(demand, adm_cap)
                excess = demand - admitted
                queue_new = min(excess * (1 - BALK_SHARE), QUEUE_MAX)
                dep_new = admitted * P_LEAVE_NEW
                occ_v_end = min(occ_v - dep_old + admitted - dep_new, cap - long_stay)

                occupied = long_stay + (occ_v + occ_v_end) / 2       # mid-hour snapshot
                occupied = int(round(min(occupied, cap)))
                occ_rate_end = (long_stay + occ_v_end) / cap

                # waiting time at the entrance (minutes)
                rho = min(min(demand, gate_cap) / gate_cap, 0.95)
                gate_wait = rho / (1 - rho) / 6                     # M/M/1 per lane, 10 s service
                approach = 0.8                                       # access road + barrier routine
                near_full = 6.0 * max(0.0, (occ_rate_end - 0.80) / 0.20) ** 2
                q_avg = (queue + queue_new) / 2 + 0.25 * excess
                release_per_min = max(admitted / 60, 1.0)
                overflow = q_avg / release_per_min if excess > 0.5 or queue > 0.5 else 0.0
                wait = (approach + gate_wait + near_full + overflow) * rng.lognormal(0.0, 0.18)
                wait = float(min(wait, 120.0))

                occ_rate_mid = occupied / cap
                search = (1.0 + 7.0 * occ_rate_mid ** 6) * rng.lognormal(0.0, 0.20)

                out.append(dict(date=r.date, mall=mall, city=p["city"], hour=h,
                                is_public_holiday=r.is_public_holiday, event_type=r.event_type,
                                cars_in_hour=int(arrivals), capacity=cap, occupied=occupied,
                                free_spaces=cap - occupied, entry_wait=round(wait, 1),
                                search_time=round(float(search), 1)))
                occ_v, queue = occ_v_end, queue_new
    return pd.DataFrame(out)


# --------------------------------------------------------------------------
# 4. SAMPLE AN OBSERVATION LOG (2 random hour-slots per mall per day)
# --------------------------------------------------------------------------
def sample_log(panel: pd.DataFrame, seed: int = SEED, per_day: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 1)
    idx = []
    for _, g in panel.groupby(["mall", "date"], sort=True):
        idx.extend(rng.choice(g.index.values, size=per_day, replace=False))
    log = panel.loc[sorted(idx)].sort_values(["date", "mall", "hour"]).reset_index(drop=True)
    log.insert(0, "record_id", [f"OBS-{i:05d}" for i in range(1, len(log) + 1)])
    return log


# --------------------------------------------------------------------------
# 5. ADD REALISTIC RECORDING PROBLEMS -> RAW FILE
# --------------------------------------------------------------------------
MALL_VARIANTS = {
    "MEGA Alma-Ata": ["Mega Alma-Ata", "MEGA Alma Ata", " mega alma-ata", "МЕГА Алма-Ата", "Mega Almaty"],
    "MEGA Park": ["Mega Park", "MEGA PARK ", "mega park", "МЕГА Парк"],
    "MEGA Silk Way": ["MEGA Silkway", "Mega Silk Way", "mega silk way ", "МЕГА Силк Вэй"],
}


def add_raw_noise(log: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 2)
    n = len(log)
    raw = pd.DataFrame()
    raw["record_id"] = log["record_id"]

    # dates: 80% ISO, 20% Kazakh/Russian format dd.mm.yyyy
    iso = log["date"].dt.strftime("%Y-%m-%d")
    ru = log["date"].dt.strftime("%d.%m.%Y")
    raw["obs_date"] = np.where(rng.random(n) < 0.20, ru, iso)

    # time slot: "18:00", sometimes "18.00" or "18-00"
    t = log["hour"].map(lambda h: f"{h:02d}:00")
    u = rng.random(n)
    raw["obs_time"] = np.where(u < 0.08, t.str.replace(":", "."),
                               np.where(u < 0.13, t.str.replace(":", "-"), t))

    # mall names: 18% spelling variants
    raw["mall"] = [rng.choice(MALL_VARIANTS[m]) if rng.random() < 0.18 else m for m in log["mall"]]

    # event flag in mixed encodings
    ev = (log["event_type"] != "none").astype(int)
    yes = np.array(["1", "yes", "Y", "TRUE", "да"])
    no = np.array(["0", "no", "N", "FALSE", "нет"])
    pick = rng.integers(0, 5, n)
    use_alt = rng.random(n) < 0.25
    raw["event_flag"] = [(yes[k] if e else no[k]) if a else ("1" if e else "0")
                         for e, k, a in zip(ev, pick, use_alt)]
    raw["event_type"] = log["event_type"].where(rng.random(n) > 0.10, log["event_type"].str.upper())
    raw["holiday_flag"] = log["is_public_holiday"].astype(str)

    raw["cars_in_hour"] = log["cars_in_hour"].astype(float)
    # capacity sometimes typed with the unit
    cap_str = log["capacity"].astype(str)
    raw["capacity"] = np.where(rng.random(n) < 0.06, cap_str + " spaces", cap_str)
    raw["occupied"] = log["occupied"].astype(float)
    raw["free_spaces"] = log["free_spaces"].astype(float)

    # occupancy: 75% share (0-1), 25% percent string
    occ = log["occupied"] / log["capacity"]
    raw["occupancy"] = np.where(rng.random(n) < 0.25,
                                (occ * 100).round(1).astype(str) + "%",
                                occ.round(3).astype(str))

    # waiting time: minutes, sometimes "x min", sometimes seconds "x sec"
    w = log["entry_wait"]
    u = rng.random(n)
    raw["entry_wait"] = np.where(u < 0.05, (w * 60).round(0).astype(int).astype(str) + " sec",
                                 np.where(u < 0.15, w.astype(str) + " min", w.astype(str)))
    raw["search_time_min"] = log["search_time"].astype(float)
    raw["data_origin"] = "SIMULATED"

    # ---- missing values (MCAR) ----
    def blank(col, share):
        k = int(round(share * n))
        rows = rng.choice(n, size=k, replace=False)
        raw.loc[rows, col] = np.nan
        return rows

    blank("cars_in_hour", 0.015)
    blank("occupied", 0.020)        # recoverable from capacity - free_spaces
    blank("entry_wait", 0.012)
    blank("search_time_min", 0.010)
    blank("occupancy", 0.020)

    # ---- impossible values ----
    r = rng.choice(n, 6, replace=False)
    raw.loc[r, "entry_wait"] = ["-3.0", "-1.5", "-0.4", "-2.2", "-5", "-1"]
    r = rng.choice(n, 5, replace=False)
    raw.loc[r, "occupied"] = raw.loc[r, "occupied"] * 10          # extra zero typed
    r = rng.choice(n, 3, replace=False)
    raw.loc[r, "cars_in_hour"] = 99999                              # counter overflow

    # ---- out-of-scope rows (test records outside study period / hours) ----
    extra = raw.sample(6, random_state=seed).copy()
    extra["record_id"] = [f"TEST-{i}" for i in range(1, 7)]
    extra["obs_date"] = ["2024-12-31", "2024-12-31", "2024-12-30", "31.12.2024", "2024-12-29", "2024-12-31"]
    raw = pd.concat([raw, extra], ignore_index=True)

    # ---- duplicates ----
    exact = raw.sample(45, random_state=seed + 3)                    # exact copies
    reentered = raw.sample(15, random_state=seed + 4).copy()        # re-entered by 2nd collector:
    reentered["record_id"] = [f"OBS-R{i:03d}" for i in range(1, 16)]  # new id + different spelling
    reentered["mall"] = [rng.choice(MALL_VARIANTS[m.strip()]) if m.strip() in MALL_VARIANTS else m.lower()
                         for m in reentered["mall"]]
    raw = pd.concat([raw, exact, reentered], ignore_index=True)
    raw = raw.sample(frac=1.0, random_state=seed + 5).reset_index(drop=True)  # shuffle row order
    return raw


def generate_raw(seed: int = SEED) -> pd.DataFrame:
    panel = simulate_panel(seed)
    log = sample_log(panel, seed)
    return add_raw_noise(log, seed)


if __name__ == "__main__":
    raw = generate_raw()
    raw.to_csv("data_raw.csv", index=False)
    print(f"data_raw.csv written: {raw.shape[0]} rows x {raw.shape[1]} columns")
    print(calibration_check())
