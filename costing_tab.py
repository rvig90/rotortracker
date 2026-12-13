"""Costing screen for the Streamlit app. The maths lives in mr_enterprises_costing.py."""
import pandas as pd
import streamlit as st

from mr_enterprises_costing import ProductInputs, calculate_cost

# You type your own figures. Only the aluminium rate is filled in.
COMMON = {
    "steel_sheet_rate": 0.0, "steel_scrap_percent": 0.0, "steel_scrap_rate": 0.0,
    "conversion_cost": 0.0, "conversion_basis": "input",
    "aluminium_rate": 100.0, "aluminium_scrap_percent": 0.0, "aluminium_scrap_rate": 0.0,
    "die_casting_conversion_per_finished_kg": 0.0, "labour_overheads_per_finished_kg": 0.0,
    "margin_percent": 0.0, "bundle_weight_kg": 0.0,
}

# (name, is die cast)
PRODUCTS = [
    ("V3 Loose", False), ("V3 Aluminium Die Cast", True),
    ("V4 Loose", False), ("V4 Aluminium Die Cast", True),
]


def _number(product, field, label, default, maximum=None):
    """Number box that keeps its value when you switch to another screen."""
    key = f"costing_{product}_{field}"
    saved = st.session_state.setdefault("costing_saved", {})
    if key not in st.session_state:
        st.session_state[key] = saved.get(key, float(default))
    saved[key] = st.number_input(label, min_value=0.0, max_value=maximum, key=key)
    return saved[key]


def _product_form(name, die_cast):
    values = dict(COMMON)
    left, right = st.columns(2)

    def ask(field, label, default=None, maximum=None):
        default = COMMON[field] if default is None else default
        values[field] = _number(name, field, label, default, maximum)

    with left:
        st.markdown("**Steel**")
        ask("steel_sheet_rate", "CRC sheet rate (₹/kg)")
        ask("steel_scrap_percent", "Steel scrap (% of sheet weight)", maximum=99.99)
        ask("steel_scrap_rate", "Steel scrap selling rate (₹/kg)")
        ask("steel_kg_per_finished_kg", "Steel in 1 kg finished product (kg)",
            0.0 if die_cast else 1.0)
        ask("conversion_cost", "Stamping conversion cost (₹/kg)")

        key = f"costing_{name}_basis"
        saved = st.session_state.setdefault("costing_saved", {})
        if key not in st.session_state:
            st.session_state[key] = saved.get(key, COMMON["conversion_basis"])
        saved[key] = st.radio(
            "Conversion cost is charged per kg of", ["input", "finished"], key=key,
            format_func={"input": "Sheet put in", "finished": "Finished steel"}.get,
            horizontal=True,
        )
        values["conversion_basis"] = saved[key]

    with right:
        if die_cast:
            st.markdown("**Aluminium**")
            ask("aluminium_kg_per_finished_kg", "Aluminium in 1 kg finished product (kg)", 0.0)
            ask("aluminium_rate", "Aluminium rate (₹/kg)")
            ask("aluminium_scrap_percent", "Runner / scrap (% of aluminium input)", maximum=99.99)
            ask("aluminium_scrap_rate", "Aluminium scrap recovery rate (₹/kg)")
            ask("die_casting_conversion_per_finished_kg", "Die-casting cost (₹/kg finished)")
        else:
            values["aluminium_kg_per_finished_kg"] = 0.0
        st.markdown("**Overheads and margin**")
        ask("labour_overheads_per_finished_kg", "Labour + power + packing + overheads (₹/kg)")
        ask("margin_percent", "Profit margin (% of selling price)", maximum=99.99)
        ask("bundle_weight_kg", "Bundle weight (kg)")

    return ProductInputs(name=name, **values)


def _v4_die_cast():
    """V4 die casting, following the "Cost V4" Siri shortcut."""
    saved = st.session_state.setdefault("costing_saved", {})
    fields = [("steel", "Steel rate", 0.0), ("scrap", "Scrap rate", 0.0),
              ("ppl", "PPL", 0.0), ("alu", "Aluminium rate", 100.0)]

    with st.form("v4_die_cast_form"):
        v = {}
        for field, label, default in fields:
            key = f"costing_v4dc_{field}"
            if key not in st.session_state:
                st.session_state[key] = saved.get(key, default)
            v[field] = saved[key] = st.number_input(label, min_value=0.0, key=key)
        pressed = st.form_submit_button("Calculate")

    if not pressed:
        return
    if v["steel"] <= 0:
        st.warning("Enter the steel rate.")
        return

    net = v["steel"] - v["scrap"] * 514
    loose = (net + v["ppl"]) / 130
    before_alu = (net + v["ppl"] + 1500) / 123
    die_cast = before_alu + v["alu"]

    a, b = st.columns(2)
    a.metric("Die cast rate", f"\u20b9{die_cast:,.2f}")
    b.metric("Loose rate", f"\u20b9{loose:,.2f}")
    st.caption(
        f"Net steel = {v['steel']:,.2f} - ({v['scrap']:,.2f} x 514) = {net:,.2f}  \n"
        f"Loose = ({net:,.2f} + {v['ppl']:,.2f}) / 130 = {loose:,.2f}  \n"
        f"Die cast = ({net:,.2f} + {v['ppl']:,.2f} + 1500) / 123 + {v['alu']:,.2f} = {die_cast:,.2f}"
    )


def render_costing():
    st.title("💰 Costing")
    st.caption("All amounts in ₹, GST not included. Check the figures before quoting.")

    results = []
    for tab, (name, die_cast) in zip(st.tabs([n for n, _ in PRODUCTS]), PRODUCTS):
        with tab:
            if name == "V4 Aluminium Die Cast":
                _v4_die_cast()
                continue
            p = _product_form(name, die_cast)
            if die_cast and (p.aluminium_kg_per_finished_kg <= 0 or p.aluminium_rate <= 0):
                st.info("Enter the aluminium weight and rate to see the die-cast price.")
                continue
            if p.steel_sheet_rate <= 0:
                st.info("Enter your figures to see the price.")
                continue
            try:
                r = calculate_cost(p)
            except ValueError as exc:
                st.warning(str(exc))
                continue
            results.append(r)

            a, b, c = st.columns(3)
            a.metric("Cost per kg", f"₹{r.total_cost_per_kg:,.2f}")
            b.metric("Selling price per kg", f"₹{r.selling_price_per_kg:,.2f}")
            c.metric("Profit per kg", f"₹{r.profit_per_kg:,.2f}")
            if r.bundle_weight_kg > 0:
                a.metric("Cost per bundle", f"₹{r.cost_per_bundle:,.2f}")
                b.metric("Selling price per bundle", f"₹{r.selling_price_per_bundle:,.2f}")
                c.metric("Profit per bundle", f"₹{r.profit_per_bundle:,.2f}")

    if results:
        st.subheader("Summary")
        st.dataframe(pd.DataFrame([{
            "Product": r.name,
            "Cost/kg (₹)": round(r.total_cost_per_kg, 2),
            "Sell/kg (₹)": round(r.selling_price_per_kg, 2),
            "Profit/kg (₹)": round(r.profit_per_kg, 2),
            "Sell/bundle (₹)": round(r.selling_price_per_bundle, 2) if r.bundle_weight_kg > 0 else None,
        } for r in results]), hide_index=True)
