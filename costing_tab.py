"""Costing screen: die cast and loose rates for V3 and V4."""
import streamlit as st


# ============ V3 FORMULA: change the numbers or lines here ============
def calculate_v3(steel, scrap, ppl, die_casting):
    net = steel * 1000 - scrap * 590
    loose = (net + ppl + 1800) / 410
    die_cast = (((net + ppl + 1800) / 150) + die_casting)
    return die_cast, loose
# ======================= end of V3 formula ============================


# V4 formula
def calculate_v4(steel, scrap, ppl, die_casting):
    net = steel * 1000 - scrap * 514
    loose = (net + ppl + 1500) / 495
    die_cast = (((net + ppl + 1500) / 123) + die_casting) / 130
    return die_cast, loose


def _costing_form(model):
    saved = st.session_state.setdefault("costing_saved", {})
    fields = [("steel", "Sheet rate (₹ per kg)", 77.5), ("scrap", "Scrap rate (₹ per kg)", 40.0),
              ("ppl", "Cost", 7000.0), ("alu", "Die casting cost", 100.0)]

    with st.form(f"costing_form_{model}"):
        v = {}
        for field, label, default in fields:
            key = f"costing_{model}_{field}"
            if key not in st.session_state:
                st.session_state[key] = saved.get(key, default)
            v[field] = saved[key] = st.number_input(label, min_value=0.0, key=key)
        pressed = st.form_submit_button("Calculate")

    if not pressed:
        return
    if v["steel"] <= 0:
        st.warning("Enter the sheet rate.")
        return
    if v["steel"] >= 1000:
        st.warning("Enter the sheet rate per kg, for example 77.5 (not 77500).")
        return

    calculate = calculate_v3 if model == "V3" else calculate_v4
    die_cast, loose = calculate(v["steel"], v["scrap"], v["ppl"], v["alu"])
    a, b = st.columns(2)
    a.metric("Die cast rate", f"₹{die_cast:,.2f}")
    b.metric("Loose rate", f"₹{loose:,.2f}")


def render_costing():
    st.title("\U0001F4B0 Costing")
    for tab, model in zip(st.tabs(["V3", "V4"]), ["V3", "V4"]):
        with tab:
            _costing_form(model)
