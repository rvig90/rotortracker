"""Costing screen: die cast and loose rates for V3 and V4."""
import streamlit as st


def calculate(steel, scrap, ppl, die_casting):
    """steel and scrap are rupees per kg. Returns (die cast rate, loose rate)."""
    net = steel * 1000 - scrap * 514
    loose = (net + ppl + 1500) / 495
    die_cast = (((net + ppl + 1500) / 123) + die_casting) / 130
    return die_cast, loose


def _costing_form(model):
    saved = st.session_state.setdefault("costing_saved", {})
    fields = [("steel", "Sheet rate (₹ per kg)", 0.0), ("scrap", "Scrap rate (₹ per kg)", 0.0),
              ("ppl", "PPL", 0.0), ("alu", "Die casting cost", 100.0)]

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

    die_cast, loose = calculate(v["steel"], v["scrap"], v["ppl"], v["alu"])
    a, b = st.columns(2)
    a.metric("Die cast rate", f"₹{die_cast:,.2f}")
    b.metric("Loose rate", f"₹{loose:,.2f}")


def render_costing():
    st.title("\U0001F4B0 Costing")
    for tab, model in zip(st.tabs(["V3", "V4"]), ["V3", "V4"]):
        with tab:
            _costing_form(model)
