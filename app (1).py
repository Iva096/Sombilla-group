from datetime import date

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="College Students Commuting Expenses Tracker",
    page_icon="🚌",
    layout="wide",
)

COLUMNS = ["Date", "Mode", "From", "To", "Purpose", "Trips", "Fare per Trip", "Total"]
MODES = [
    "Jeepney", "Bus", "Train / Metro", "UV Express / Van", "Tricycle",
    "Taxi / Ride-hailing", "Motorcycle", "Car / Fuel", "Bicycle", "Walking", "Other",
]
PURPOSES = [
    "Classes", "Org / Club Activity", "Part-time Job / Internship",
    "Research / Library", "Personal / Leisure", "Other",
]
DATA_FILE = "expenses.csv"


# ---------- Data helpers ----------
def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Make sure a dataframe has the right columns and types."""
    df = df.copy()
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = None
    df = df[COLUMNS]
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
    df = df.dropna(subset=["Date"])
    df["Trips"] = pd.to_numeric(df["Trips"], errors="coerce").fillna(1).astype(int)
    df["Fare per Trip"] = pd.to_numeric(df["Fare per Trip"], errors="coerce").fillna(0.0)
    df["Total"] = df["Trips"] * df["Fare per Trip"]
    for col in ["Mode", "From", "To", "Purpose"]:
        df[col] = df[col].fillna("").astype(str)
    return df.reset_index(drop=True)


def load() -> pd.DataFrame:
    try:
        return clean(pd.read_csv(DATA_FILE))
    except Exception:
        return clean(pd.DataFrame(columns=COLUMNS))


def save(df: pd.DataFrame) -> None:
    try:
        df.to_csv(DATA_FILE, index=False)
    except Exception:
        pass  # read-only filesystem: the session still works, use the backup button


if "df" not in st.session_state:
    st.session_state.df = load()


def money(x: float, cur: str) -> str:
    return f"{cur}{x:,.2f}"


# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    cur = st.selectbox("Currency", ["₱", "$", "€", "£", "¥", "₹", "RM", "S$"])
    budget = st.number_input(f"Monthly commuting budget ({cur})", min_value=0.0,
                             value=2000.0, step=100.0)

    st.divider()
    st.subheader("💾 Backup")
    st.caption("Free hosting can reset saved files. Download a backup now and then, "
               "and restore it here when needed.")
    st.download_button(
        "⬇️ Download all data (CSV)",
        st.session_state.df.to_csv(index=False).encode("utf-8"),
        file_name="commuting_expenses_backup.csv",
        mime="text/csv",
        use_container_width=True,
    )
    uploaded = st.file_uploader("Restore from CSV", type="csv")
    if uploaded is not None and st.button("Restore / merge data", use_container_width=True):
        try:
            new = clean(pd.read_csv(uploaded))
            merged = pd.concat([st.session_state.df, new]).drop_duplicates()
            st.session_state.df = clean(merged)
            save(st.session_state.df)
            st.success(f"Loaded {len(new)} records.")
            st.rerun()
        except Exception as e:
            st.error(f"Could not read that file: {e}")

# ---------- Header ----------
st.title("🚌 College Students Commuting Expenses Tracker")
st.caption("Log your daily fares, see where your allowance goes, and stay within budget.")

df = st.session_state.df
today = date.today()

# Budget status for the current month
if len(df):
    dts = pd.to_datetime(df["Date"])
    month_spent = df.loc[(dts.dt.month == today.month) & (dts.dt.year == today.year), "Total"].sum()
else:
    month_spent = 0.0

b1, b2, b3 = st.columns(3)
b1.metric(f"Spent in {today.strftime('%B %Y')}", money(month_spent, cur))
b2.metric("Monthly budget", money(budget, cur))
b3.metric("Remaining", money(budget - month_spent, cur),
          delta=None if budget == 0 else f"{(budget - month_spent) / budget:.0%} left")
if budget > 0:
    st.progress(min(month_spent / budget, 1.0))
    if month_spent > budget:
        st.error("You're over your monthly commuting budget.")
    elif month_spent > 0.8 * budget:
        st.warning("You've used over 80% of your monthly budget.")

tab_add, tab_dash, tab_records = st.tabs(["➕ Add Expense", "📊 Dashboard", "🗂️ Records"])

# ---------- Add expense ----------
with tab_add:
    with st.form("add_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        d = c1.date_input("Date", value=today)
        mode = c2.selectbox("Mode of transport", MODES)
        purpose = c3.selectbox("Purpose", PURPOSES)

        c4, c5 = st.columns(2)
        origin = c4.text_input("From", placeholder="e.g. Home")
        dest = c5.text_input("To", placeholder="e.g. University")

        c6, c7 = st.columns(2)
        trips = c6.number_input("Number of trips (2 = round trip)", min_value=1, value=2, step=1)
        fare = c7.number_input(f"Fare per trip ({cur})", min_value=0.0, value=0.0, step=1.0)

        if st.form_submit_button("Add expense", type="primary"):
            row = pd.DataFrame([{
                "Date": d, "Mode": mode, "From": origin.strip(), "To": dest.strip(),
                "Purpose": purpose, "Trips": int(trips), "Fare per Trip": float(fare),
                "Total": int(trips) * float(fare),
            }])
            st.session_state.df = clean(pd.concat([st.session_state.df, row]))
            save(st.session_state.df)
            st.success(f"Added {money(int(trips) * float(fare), cur)} for {mode} on {d}.")
            st.rerun()

# ---------- Dashboard ----------
with tab_dash:
    if df.empty:
        st.info("No expenses yet. Add your first one in the **Add Expense** tab.")
    else:
        dmin, dmax = min(df["Date"]), max(df["Date"])
        r1, r2 = st.columns(2)
        start = r1.date_input("From date", value=dmin, min_value=dmin, max_value=dmax, key="d_start")
        end = r2.date_input("To date", value=dmax, min_value=dmin, max_value=dmax, key="d_end")
        f = df[(df["Date"] >= start) & (df["Date"] <= end)]

        if f.empty:
            st.warning("No records in this date range.")
        else:
            days = f["Date"].nunique()
            total = f["Total"].sum()
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total spent", money(total, cur))
            m2.metric("Commuting days", days)
            m3.metric("Average per day", money(total / days, cur))
            m4.metric("Total trips", int(f["Trips"].sum()))

            g1, g2 = st.columns(2)
            with g1:
                st.subheader("Spending by transport mode")
                st.bar_chart(f.groupby("Mode")["Total"].sum().sort_values(ascending=False))
            with g2:
                st.subheader("Spending by purpose")
                st.bar_chart(f.groupby("Purpose")["Total"].sum().sort_values(ascending=False))

            st.subheader("Daily spending")
            daily = f.groupby("Date")["Total"].sum()
            daily.index = pd.to_datetime(daily.index)
            st.line_chart(daily)

            st.subheader("Monthly totals")
            monthly = f.assign(Month=pd.to_datetime(f["Date"]).dt.to_period("M").astype(str))
            st.bar_chart(monthly.groupby("Month")["Total"].sum())

            routes = f[(f["From"] != "") & (f["To"] != "")]
            if not routes.empty:
                st.subheader("Most expensive routes")
                top = (routes.assign(Route=routes["From"] + " → " + routes["To"])
                       .groupby("Route")["Total"].agg(["sum", "count"])
                       .rename(columns={"sum": "Total spent", "count": "Entries"})
                       .sort_values("Total spent", ascending=False).head(5))
                st.dataframe(top, use_container_width=True)

# ---------- Records ----------
with tab_records:
    if df.empty:
        st.info("Nothing to show yet.")
    else:
        mode_filter = st.multiselect("Filter by mode", MODES, default=[])
        view = df if not mode_filter else df[df["Mode"].isin(mode_filter)]
        view = view.sort_values("Date", ascending=False).copy()
        view.insert(0, "Delete", False)

        edited = st.data_editor(
            view,
            hide_index=True,
            use_container_width=True,
            disabled=COLUMNS,
            column_config={
                "Delete": st.column_config.CheckboxColumn("🗑️"),
                "Fare per Trip": st.column_config.NumberColumn(format="%.2f"),
                "Total": st.column_config.NumberColumn(format="%.2f"),
            },
            key="records_editor",
        )
        to_delete = edited.index[edited["Delete"]]
        if st.button(f"Delete selected ({len(to_delete)})", disabled=len(to_delete) == 0):
            st.session_state.df = clean(st.session_state.df.drop(index=to_delete))
            save(st.session_state.df)
            st.rerun()

        st.caption(f"Showing {len(view)} record(s) · Total {money(view['Total'].sum(), cur)}")

        if st.button("Clear ALL records"):
            st.session_state.confirm_clear = True
        if st.session_state.get("confirm_clear"):
            st.warning("This deletes every record. Download a backup first if you need one.")
            y, n = st.columns(2)
            if y.button("Yes, delete everything", type="primary"):
                st.session_state.df = clean(pd.DataFrame(columns=COLUMNS))
                save(st.session_state.df)
                st.session_state.confirm_clear = False
                st.rerun()
            if n.button("Cancel"):
                st.session_state.confirm_clear = False
                st.rerun()
