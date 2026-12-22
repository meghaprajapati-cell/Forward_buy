import copy
import io

import pandas as pd
import streamlit as st

from calculations import calculate_option, line_detail
from data_defaults import LINES, SETTINGS


st.set_page_config(page_title="Inventory Purchase Optimizer", layout="wide")

if "settings" not in st.session_state:
    st.session_state.settings = copy.deepcopy(SETTINGS)
if "lines" not in st.session_state:
    st.session_state.lines = copy.deepcopy(LINES)
if "option_names" not in st.session_state:
    st.session_state.option_names = ["Full request", "Option 2", "Recommended"]

st.markdown("""
<style>
.block-container { max-width: 1180px; padding-top: 2rem; padding-bottom: 3rem; }
header[data-testid="stHeader"] { background: rgba(255,255,255,0); }
[data-testid="stAppViewContainer"] { background: #f7f9fc; }
.app-title { font-size: 2.25rem; font-weight: 800; color: #17233c; margin-bottom: 0.15rem; }
.app-subtitle { color: #61748f; font-size: 1.05rem; margin-bottom: 1.25rem; }
.card { background: white; border: 1px solid #dde5ef; border-radius: 14px; padding: 1.1rem 1.25rem; box-shadow: 0 2px 8px rgba(31,48,73,.04); }
.metric-label { color: #61748f; font-size: 1rem; margin-bottom: .35rem; }
.metric-value { color: #17233c; font-size: 1.75rem; font-weight: 800; }
.metric-sub { color: #7a8ba3; margin-top: .2rem; }
.green { color: #198754; } .red { color: #c96a31; }
.section-title { color: #17233c; font-size: 1.35rem; font-weight: 760; margin: 1.35rem 0 .75rem; }
.insight { border-left: 5px solid #2f66ed; background: #eef4ff; border-radius: 12px; padding: 1rem 1.15rem; }
.insight-good { border-left-color: #198754; background: #edf8f1; }
.small-note { color: #7a8ba3; font-size: .9rem; }
[data-testid="stMetric"] { background: white; border: 1px solid #dde5ef; border-radius: 14px; padding: 1rem; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="app-title">Inventory Purchase Optimizer</div>', unsafe_allow_html=True)
st.markdown('<div class="app-subtitle">Scenario comparison and inventory coverage • Supply planning business case</div>', unsafe_allow_html=True)


def money(value: float) -> str:
    return f"${value:,.0f}"


def trucks_total(option: str, selected_lines: list) -> int:
    return sum(int(line["options"].get(option, 0)) for line in selected_lines)


def calculate_results(selected_lines: list = None):
    selected_lines = st.session_state.lines if selected_lines is None else selected_lines
    results = {}
    for option in st.session_state.option_names:
        trucks = {line["name"]: line["options"].get(option, 0) for line in selected_lines}
        results[option] = calculate_option(selected_lines, trucks, st.session_state.settings)
    return results


results = calculate_results()
recommended = results["Recommended"]

overview, products, doh_tab, settings_tab = st.tabs(["Overview", "Product lines and options", "Line detail", "Settings"])

with overview:
    line_names = ["All product lines"] + [line["name"] for line in st.session_state.lines]
    dropdowns = st.columns(2)
    with dropdowns[0]:
        selected_line = st.selectbox("Product line", line_names, key="overview_product_line_selector")
    with dropdowns[1]:
        selected_option = st.selectbox("Purchase option", st.session_state.option_names, index=2 if "Recommended" in st.session_state.option_names else 0, key="overview_purchase_option_selector")

    selected_lines = st.session_state.lines if selected_line == "All product lines" else [
        line for line in st.session_state.lines if line["name"] == selected_line
    ]
    results = calculate_results(selected_lines)
    selected = results[selected_option]
    recommended = results["Recommended"]

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="card"><div class="metric-label">Selected spend</div>'
                    f'<div class="metric-value">{money(selected["spend"])}</div>'
                    f'<div class="metric-sub">{trucks_total(selected_option, selected_lines)} trucks • {selected_option}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="card"><div class="metric-label">Net benefit</div>'
                    f'<div class="metric-value green">+{money(selected["net_benefit"])}</div>'
                    '<div class="metric-sub">Savings less carrying cost</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="card"><div class="metric-label">Required approval</div>'
                    f'<div class="metric-value">{selected["approver"]}</div>'
                    f'<div class="metric-sub">{selected_option} option</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Purchase option comparison</div>', unsafe_allow_html=True)
    rows = []
    for option in st.session_state.option_names:
        r = results[option]
        rows.append({
            "Measure": "",
            option: "",
        })

    comparison = pd.DataFrame([
        {"Measure": "Total trucks", **{option: trucks_total(option, selected_lines) for option in st.session_state.option_names}},
        {"Measure": "Spend", **{option: money(results[option]["spend"]) for option in st.session_state.option_names}},
        {"Measure": "Carrying cost", **{option: money(results[option]["carrying_cost"]) for option in st.session_state.option_names}},
        {"Measure": "Stock after 365 days", **{option: money(results[option]["still_on_hand"]) for option in st.session_state.option_names}},
        {"Measure": "Savings", **{option: money(results[option]["savings"]) for option in st.session_state.option_names}},
        {"Measure": "Net benefit", **{option: money(results[option]["net_benefit"]) for option in st.session_state.option_names}},
        {"Measure": "Approval", **{option: results[option]["approver"] for option in st.session_state.option_names}},
    ])
    st.dataframe(comparison, use_container_width=True, hide_index=True)

    st.markdown('<div class="section-title">Financial comparison</div>', unsafe_allow_html=True)
    benefit_values = [results[option]["net_benefit"] for option in st.session_state.option_names]
    max_benefit = max(benefit_values)
    chart_rows = []
    for option in st.session_state.option_names:
        benefit = results[option]["net_benefit"]
        width = max(2, 100 * benefit / max_benefit if max_benefit else 0)
        chart_rows.append(f'<div style="display:grid;grid-template-columns:180px 1fr 130px;align-items:center;margin:.7rem 0;"><div>{option}</div><div style="background:#edf1f7;height:13px;border-radius:8px;"><div style="width:{width:.1f}%;height:13px;background:#2f66ed;border-radius:8px;"></div></div><div style="text-align:right;font-weight:700;">{money(benefit)}</div></div>')
    st.markdown('<div class="card">' + "".join(chart_rows) + '</div>', unsafe_allow_html=True)

    full = results["Full request"]
    benefit_gap = abs(full["net_benefit"] - selected["net_benefit"])
    spend_gap = abs(full["spend"] - selected["spend"])
    exposure = selected["still_on_hand"]
    exposure_text = "No year-end exposure" if exposure == 0 else f"{money(exposure)} of year-end exposure"
    st.markdown('<div class="section-title">Planning insight</div>', unsafe_allow_html=True)
    if selected["net_benefit"] >= full["net_benefit"]:
        comparison_text = f"{selected_option} delivers {money(benefit_gap)} more net benefit than the Full request"
    else:
        comparison_text = f"Full request delivers {money(benefit_gap)} more net benefit than {selected_option}"
    st.markdown(f'<div class="insight"><strong>{comparison_text}</strong>, with {money(spend_gap)} of spend difference and {exposure_text}.<br><br>'
                f'<span style="display:inline-block;background:#e4f3e8;color:#176b38;padding:.45rem .7rem;border-radius:8px;font-weight:750;">Selected: {selected_option}</span></div>', unsafe_allow_html=True)

with products:
    st.markdown('<div class="section-title">Product line planning</div>', unsafe_allow_html=True)
    st.caption("Select a line to inspect its recommended-option inventory coverage. Truck allocations and unit costs require the source workbook to reproduce exact financial calculations.")

    selected_line = st.selectbox(
        "Product line",
        [line["name"] for line in st.session_state.lines],
        key="planning_product_line_selector",
    )
    line = next(item for item in st.session_state.lines if item["name"] == selected_line)
    recommended_trucks = int(line["options"].get("Recommended", 0))
    detail = line_detail(line, recommended_trucks, st.session_state.settings)

    basis_names = {
        "ttm": "TTM",
        "120": "120-day",
        "f12m": "F12M",
    }

    def doh_display(value):
        return "n/a" if value is None else f"{value:.0f}"

    preferred = st.session_state.settings.setdefault("preferred_basis", "Last 120 days")
    if preferred == "Trailing 12 months":
        preferred_key = "ttm"
    elif preferred == "Next 12-month forecast":
        preferred_key = "f12m"
    else:
        preferred_key = "120"

    current_doh = detail["before"][preferred_key]
    after_doh = detail["after"][preferred_key]
    months = detail["months"]

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Current DOH • {basis_names[preferred_key]}", doh_display(current_doh))
    k2.metric(f"After purchase • {basis_names[preferred_key]}", doh_display(after_doh))
    k3.metric("Months to sell", months if isinstance(months, str) else f"{months:.1f}")

    st.markdown('<div class="card" style="margin-top:1rem;"><div class="section-title" style="margin-top:0">Line-level comparison</div>', unsafe_allow_html=True)
    basis_rows = pd.DataFrame([
        {"Sales basis": "TTM", "Today DOH": doh_display(detail["before"]["ttm"]), "After DOH": doh_display(detail["after"]["ttm"])},
        {"Sales basis": "120 days", "Today DOH": doh_display(detail["before"]["120"]), "After DOH": doh_display(detail["after"]["120"])},
        {"Sales basis": "F12M", "Today DOH": doh_display(detail["before"]["f12m"]), "After DOH": doh_display(detail["after"]["f12m"])},
    ])
    st.dataframe(basis_rows, use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)

    with st.expander("Edit line inputs"):
        line_key = line["name"].replace(" ", "_")
        line["cost_per_truck"] = st.number_input("Cost per truck", 0, None, int(line["cost_per_truck"]), 1000, key=f"line_cost_{line_key}")
        line["on_hand"] = st.number_input("Stock on hand", 0, None, int(line["on_hand"]), 1000, key=f"line_on_hand_{line_key}")
        line["ttm"] = st.number_input("TTM annual sales", 0, None, int(line["ttm"]), 1000, key=f"line_ttm_{line_key}")
        line["annual_120"] = st.number_input("120-day annual sales", 0, None, int(line["annual_120"]), 1000, key=f"line_120_{line_key}")
        line["f12m"] = st.number_input("F12M annual sales", 0, None, int(line["f12m"]), 1000, key=f"line_f12m_{line_key}")
        for option in st.session_state.option_names:
            line["options"][option] = st.number_input(
                f"{option} trucks", 0, 1000,
                int(line["options"].get(option, 0)), 1,
                key=f"line_trucks_{line_key}_{option}",
            )

    st.markdown('<div class="section-title">Selected line — purchase options</div>', unsafe_allow_html=True)

    results = calculate_results()
    detail_rows = []
    for option in st.session_state.option_names:
        trucks = int(line["options"].get(option, 0))
        detail_result = calculate_option([line], {line["name"]: trucks}, st.session_state.settings)
        detail_rows.append({
            "Option": option,
            "Trucks": trucks,
            "Spend": detail_result["spend"],
            "Carrying cost": detail_result["carrying_cost"],
            "Savings": detail_result["savings"],
            "Net benefit": detail_result["net_benefit"],
            "Stock after 365 days": detail_result["still_on_hand"],
        })
    detail_df = pd.DataFrame(detail_rows)
    money_columns = [c for c in detail_df.columns if c not in ("Line", "Option", "Trucks")]
    st.dataframe(detail_df.style.format({c: "${:,.0f}" for c in money_columns}), use_container_width=True, hide_index=True)

    new_option = st.text_input("Add another purchase option")
    if st.button("Add option") and new_option.strip():
        name = new_option.strip()
        if name not in st.session_state.option_names:
            st.session_state.option_names.append(name)
            for line in st.session_state.lines:
                line["options"][name] = 0
            st.rerun()

with doh_tab:
    st.markdown('<div class="section-title">Days of stock by product line</div>', unsafe_allow_html=True)

    # line_names = ["All product lines"] + [line["name"] for line in st.session_state.lines]
    # selected_doh_line = st.selectbox("Choose product line", line_names, key="doh_product_line_selector")
    # visible_doh_lines = st.session_state.lines if selected_doh_line == "All product lines" else [
    #     line for line in st.session_state.lines if line["name"] == selected_doh_line
    # ]

    doh_rows = []
    for line in st.session_state.lines:
    # for line in visible_doh_lines:
        recommended_trucks = int(line["options"].get("Recommended", 0))
        detail = line_detail(line, recommended_trucks, st.session_state.settings)

        def fmt(value):
            return "n/a" if value is None else f"{value:.0f}"

        doh_rows.append({
            "Product line": line["name"],
            "Today — TTM": fmt(detail["before"]["ttm"]),
            "Today — 120d": fmt(detail["before"]["120"]),
            "Today — F12M": fmt(detail["before"]["f12m"]),
            "After — TTM": fmt(detail["after"]["ttm"]),
            "After — 120d": fmt(detail["after"]["120"]),
            "After — F12M": fmt(detail["after"]["f12m"]),
            "Months to sell": detail["months"] if isinstance(detail["months"], str) else f"{detail['months']:.1f}",
        })
    st.dataframe(pd.DataFrame(doh_rows), use_container_width=True, hide_index=True)

    green, amber, red = st.columns(3)
    green.metric("Healthy", "< 365 days", "Review standard")
    amber.metric("Excess", "365–730 days", "Approval review")
    red.metric("Significant exposure", "> 730 days", "Planning escalation")

with settings_tab:
    st.markdown('<div class="section-title">Model settings</div>', unsafe_allow_html=True)

    s = st.session_state.settings
    # st.markdown('<div class="card"><div class="section-title" style="margin-top:0">Model assumptions</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        s["cost_of_capital"] = st.number_input(
            "Annual cost of capital (%)", 0.0, 100.0,
            float(s["cost_of_capital"] * 100), 0.1,
            format="%.1f",
            key="setting_cost_capital",
        ) / 100.0
    with c2:
        s["savings_rate"] = st.number_input(
            "Deal savings rate (%)", 0.0, 100.0,
            float(s["savings_rate"] * 100), 0.1,
            format="%.1f",
            key="setting_savings_rate",
        ) / 100.0
    with c3:
        s["floor_days"] = st.number_input(
            "Minimum stock floor (days)", 0.0, 3650.0,
            float(s["floor_days"]), 1.0,
            key="setting_floor_days",
        )

    s["preferred_basis"] = st.selectbox(
        "Preferred sales basis",
        ["Last 120 days", "Trailing 12 months", "Next 12-month forecast"],
        index=["Last 120 days", "Trailing 12 months", "Next 12-month forecast"].index(
            s.get("preferred_basis", "Last 120 days")
        ),
        key="setting_preferred_basis",
    )

    # if st.button("Restore default settings", key="restore_default_settings"):
    #     st.session_state.settings = copy.deepcopy(SETTINGS)
    #     st.session_state.settings["preferred_basis"] = "Last 120 days"
    #     st.success("Default settings restored.")
    #     st.rerun()

    def restore_default_settings():
        defaults = copy.deepcopy(SETTINGS)
        defaults["preferred_basis"] = "Last 120 days"
        st.session_state.settings = defaults

        # Match actual widget keys and display units
        if "cost_of_capital" in defaults:
            st.session_state["setting_cost_capital"] = float(defaults["cost_of_capital"]) * 100
        if "savings_rate" in defaults:
            st.session_state["setting_savings_rate"] = float(defaults["savings_rate"]) * 100
        if "floor_days" in defaults:
            st.session_state["setting_floor_days"] = float(defaults["floor_days"])
        if "preferred_basis" in defaults:
            st.session_state["setting_preferred_basis"] = defaults["preferred_basis"]

        st.session_state.settings_restored = True

    st.button(
        "Restore default settings",
        key="restore_default_settings",
        on_click=restore_default_settings,
    )

    if st.session_state.pop("settings_restored", False):
        st.success("Default settings restored.")

    st.markdown('</div>', unsafe_allow_html=True)

    with st.expander("Advanced approval and model settings"):
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            s["write_off_days"] = st.number_input("Write-off line (days)", 1.0, 3650.0, float(s["write_off_days"]), 1.0)
        with ac2:
            s["vp_limit"] = st.number_input("CSCO / CPO minimum spend", 0.0, None, float(s["vp_limit"]), 10000.0)
        with ac3:
            s["coo_limit"] = st.number_input("COO minimum spend", 0.0, None, float(s["coo_limit"]), 10000.0)

        s["item_level_zero_truck_limit"] = st.number_input(
            "Item-level picking: zero write-off at this many trucks or fewer",
            0, 100, int(s["item_level_zero_truck_limit"]), 1,
        )

        st.markdown("""
| Spend threshold | Approver |
|---|---|
| Below CSCO / CPO minimum | VP |
| From CSCO / CPO minimum to COO minimum | CSCO / CPO |
| Above COO minimum | COO |
""")

    if "comparison" in locals():
        st.markdown('<div class="section-title">Export business case</div>', unsafe_allow_html=True)
        st.download_button("Download comparison CSV", comparison.to_csv(index=False).encode("utf-8"),
                           file_name="forward_buy_comparison.csv", mime="text/csv")
