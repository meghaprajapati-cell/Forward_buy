import copy
import pandas as pd
import streamlit as st

from calculations import calculate_option, line_detail
from data_defaults import LINES, SETTINGS


st.set_page_config(page_title="Forward Buy Workbench", layout="wide")

if "settings" not in st.session_state:
    st.session_state.settings = copy.deepcopy(SETTINGS)
if "lines" not in st.session_state:
    st.session_state.lines = copy.deepcopy(LINES)
if "option_names" not in st.session_state:
    st.session_state.option_names = ["Full request", "Option 2", "Recommended"]

st.sidebar.title("Forward Buy Workbench")
screen = st.sidebar.radio("Screen", ["Settings", "Lines and options", "Compare options", "Line detail"])

if screen == "Settings":
    st.header("Settings")
    s = st.session_state.settings
    s["cost_of_capital"] = st.number_input("Cost of capital", 0.0, 1.0, float(s["cost_of_capital"]), 0.001, format="%.3f")
    s["savings_rate"] = st.number_input("Savings rate", 0.0, 1.0, float(s["savings_rate"]), 0.001, format="%.3f")
    s["floor_days"] = st.number_input("Floor stock kept (days)", 0.0, 3650.0, float(s["floor_days"]), 1.0)
    s["write_off_days"] = st.number_input("Write-off line (days)", 1.0, 3650.0, float(s["write_off_days"]), 1.0)
    st.subheader("Approval tiers")
    s["vp_limit"] = st.number_input("CSCS / CPO minimum spend", 0.0, None, float(s["vp_limit"]), 10000.0)
    s["coo_limit"] = st.number_input("COO minimum spend", 0.0, None, float(s["coo_limit"]), 10000.0)
    s["item_level_zero_truck_limit"] = st.number_input("Item-level picking: zero write-off at this many trucks or fewer", 0, 100, int(s["item_level_zero_truck_limit"]), 1)

elif screen == "Lines and options":
    st.header("Lines and options")
    new_option = st.text_input("Add an option name")
    if st.button("Add option") and new_option.strip():
        name = new_option.strip()
        if name not in st.session_state.option_names:
            st.session_state.option_names.append(name)
            for line in st.session_state.lines:
                line["options"][name] = 0

    rows = []
    for line in st.session_state.lines:
        with st.expander(line["name"], expanded=False):
            line["cost_per_truck"] = st.number_input("Cost per truck", 0, None, int(line["cost_per_truck"]), 1000, key=line["name"]+"cost")
            line["on_hand"] = st.number_input("Stock on hand", 0, None, int(line["on_hand"]), 1000, key=line["name"]+"stock")
            line["annual_120"] = st.number_input("Annual last-120-day rate", 0, None, int(line["annual_120"]), 1000, key=line["name"]+"120")
            line["ttm"] = st.number_input("Last 12 months annual sales", 0, None, int(line["ttm"]), 1000, key=line["name"]+"ttm")
            line["f12m"] = st.number_input("12-month forecast", 0, None, int(line["f12m"]), 1000, key=line["name"]+"f12")
            for option in st.session_state.option_names:
                line["options"][option] = st.number_input(option + " trucks", 0, 1000, int(line["options"].get(option, 0)), 1, key=line["name"]+option)

        rows.append({"Line": line["name"], "Cost/truck": line["cost_per_truck"], "On hand": line["on_hand"],
                     "TTM": line["ttm"], "120-day annual": line["annual_120"], "F12M": line["f12m"]})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

elif screen == "Compare options":
    st.header("Compare options")
    results = []
    for option in st.session_state.option_names:
        trucks = {line["name"]: line["options"].get(option, 0) for line in st.session_state.lines}
        result = calculate_option(st.session_state.lines, trucks, st.session_state.settings)
        results.append({
            "Option": option,
            "Spend": result["spend"],
            "Carrying cost": result["carrying_cost"],
            "Still on hand after 365 days": result["still_on_hand"],
            "Savings": result["savings"],
            "Net benefit": result["net_benefit"],
            "Approver": result["approver"],
        })
    df = pd.DataFrame(results)
    if not df.empty:
        money = [c for c in df.columns if c not in ("Option", "Approver")]
        st.dataframe(df.style.format({c: "${:,.0f}" for c in money}), use_container_width=True, hide_index=True)

elif screen == "Line detail":
    st.header("Line detail")
    names = [line["name"] for line in st.session_state.lines]
    selected = st.selectbox("Product line", names)
    line = next(item for item in st.session_state.lines if item["name"] == selected)
    recommended = line["options"].get("Recommended", 0)
    detail = line_detail(line, recommended, st.session_state.settings)

    def display(value):
        if value is None:
            return "n/a"
        return f"{value:.0f}"

    display_row = {
        "Basis": ["TTM", "120 days", "F12M"],
        "DOH before": [display(detail["before"]["ttm"]), display(detail["before"]["120"]), display(detail["before"]["f12m"])],
        "DOH after": [display(detail["after"]["ttm"]), display(detail["after"]["120"]), display(detail["after"]["f12m"])],
    }
    st.dataframe(pd.DataFrame(display_row), use_container_width=True, hide_index=True)
    if isinstance(detail["months"], (int, float)):
        st.metric("Months until new stock sells", f"{detail['months']:.1f}")
    else:
        st.metric("Months until new stock sells", str(detail["months"]))
