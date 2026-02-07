"""
Discounted Earnings Per Share (DEPS) Valuation — Streamlit Dashboard
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(
    page_title="DEPS Valuation",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---- SIDEBAR: Assumptions ----
st.sidebar.header("Assumptions (DEPS model)")

with st.sidebar.expander("About these inputs", expanded=False):
    st.markdown("""
    **Discount rate (cost of equity)**  
    The return you require to hold this stock. Often estimated via CAPM:  
    Risk-free rate + β × (Market return − Risk-free rate).

    **Terminal growth rate**  
    Long-run growth of EPS after the 5-year forecast. Should be less than the discount rate  
    and in line with long-run GDP (e.g. 2–3%). Used to value all earnings after year 5.
    """)

discount_rate_pct = st.sidebar.number_input(
    "Discount rate (cost of equity), %",
    min_value=1.0,
    max_value=30.0,
    value=10.0,
    step=0.5,
    format="%.1f",
    help="Your required return on equity (e.g. 10%)",
)
terminal_growth_pct = st.sidebar.number_input(
    "Terminal growth rate, %",
    min_value=-2.0,
    max_value=15.0,
    value=2.5,
    step=0.25,
    format="%.2f",
    help="Perpetual growth rate after year 5 (e.g. 2.5%)",
)

# Validate terminal growth < discount rate
if terminal_growth_pct >= discount_rate_pct:
    st.sidebar.warning(
        "Terminal growth should be below the discount rate, or the terminal value formula is invalid."
    )

st.sidebar.divider()
st.sidebar.caption("Adjust assumptions in the sidebar; inputs and results are on the main page.")

# ---- MAIN PAGE ----
st.title("Discounted Earnings Per Share (DEPS) Valuation")
st.markdown("Value a share by entering your expected EPS for the next 5 years, discounting them to today, and adding a terminal value.")

# Inputs
st.subheader("Inputs")
col_a, col_b = st.columns([1, 1])

with col_a:
    current_eps = st.number_input(
        "Current EPS (trailing or last fiscal year)",
        min_value=0.01,
        value=5.0,
        step=0.5,
        help="Reference EPS for the chart; valuation uses your Year 1–5 EPS inputs.",
    )
    margin_of_safety_pct = st.slider(
        "Margin of safety, %",
        min_value=0,
        max_value=80,
        value=25,
        step=5,
        help="Discount to intrinsic value. E.g. 50% = only pay up to half of calculated value.",
    )

with col_b:
    st.markdown("**EPS for each of the next 5 years**")
    eps_y1 = st.number_input("Year 1 EPS", min_value=0.01, value=5.75, step=0.25)
    eps_y2 = st.number_input("Year 2 EPS", min_value=0.01, value=6.44, step=0.25)
    eps_y3 = st.number_input("Year 3 EPS", min_value=0.01, value=7.08, step=0.25)
    eps_y4 = st.number_input("Year 4 EPS", min_value=0.01, value=7.65, step=0.25)
    eps_y5 = st.number_input("Year 5 EPS", min_value=0.01, value=8.11, step=0.25)

# EPS list: [current, Y1, Y2, Y3, Y4, Y5] — valuation uses Y1..Y5
eps_list = [current_eps, eps_y1, eps_y2, eps_y3, eps_y4, eps_y5]
r = discount_rate_pct / 100
g_term = terminal_growth_pct / 100

# ---- Calculations ----
# PV of each year's EPS (years 1..5) using entered EPS directly

# PV of each year's EPS (years 1..5)
pv_eps = []
for t in range(1, 6):
    pv_eps.append(eps_list[t] / ((1 + r) ** t))

# Terminal value at end of year 5: TV5 = EPS6 / (r - g) where EPS6 = EPS5 * (1+g_term)
eps_6 = eps_list[5] * (1 + g_term)
tv_5 = eps_6 / (r - g_term) if r > g_term else 0.0
pv_tv = tv_5 / ((1 + r) ** 5)

intrinsic_value = sum(pv_eps) + pv_tv
price_to_pay = intrinsic_value * (1 - margin_of_safety_pct / 100)

# ---- Collapsible: Context ----
with st.expander("What is the Discounted EPS (DEPS) method?", expanded=False):
    st.markdown("""
    **Discounted Earnings Per Share** values a share by:
    1. **Using your expected EPS** for each of the next 5 years (you enter these directly).
    2. **Discounting** each year’s EPS to present value using your required return (cost of equity).
    3. **Adding a terminal value** for all earnings after year 5, assuming they grow at a constant rate forever.
    4. **Summing** the present values to get intrinsic value per share.

    **Formula (high level):**
    - Intrinsic value = PV(EPS₁) + PV(EPS₂) + … + PV(EPS₅) + PV(Terminal value at year 5).

    **Terminal value** (perpetual growth):  
    After year 5 we assume EPS grows at the terminal rate forever.  
    TV₅ = EPS₆ / (r − g), where EPS₆ = EPS₅ × (1 + g_terminal).
    """)

# ---- Collapsible: Step 1 - Projected EPS ----
with st.expander("Step 1: Your EPS inputs (current + next 5 years)", expanded=True):
    st.markdown("""
    These are the **EPS figures you entered** for the current period and for each of the next 5 years.  
    The valuation discounts the Year 1–5 EPS to present value and adds a terminal value after Year 5.
    """)
    # Implied growth (for context only): from current to Y1, Y1 to Y2, etc.
    implied_growth = ["—"]
    for i in range(1, 6):
        if eps_list[i - 1] > 0:
            ig = (eps_list[i] / eps_list[i - 1] - 1) * 100
            implied_growth.append(f"{ig:.1f}%")
        else:
            implied_growth.append("—")
    df_eps = pd.DataFrame({
        "Period": ["Current", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
        "EPS": [round(eps_list[i], 2) for i in range(6)],
        "Implied growth (vs prior)": implied_growth,
    })
    st.dataframe(df_eps, use_container_width=True, hide_index=True)
    st.caption("Implied growth is shown for reference only; the model uses your EPS values directly.")

# ---- Collapsible: Step 2 - Present values of EPS ----
with st.expander("Step 2: Present value of each year's EPS", expanded=True):
    st.markdown("""
    Each future EPS is discounted to today using the **discount rate** (cost of equity) **r**.
    """)
    df_pv = pd.DataFrame({
        "Year": [1, 2, 3, 4, 5],
        "EPS": [round(eps_list[t], 2) for t in range(1, 6)],
        "Discount factor (1+r)^t": [round((1 + r) ** t, 4) for t in range(1, 6)],
        "PV(EPS)": [round(pv_eps[t - 1], 2) for t in range(1, 6)],
    })
    st.dataframe(df_pv, use_container_width=True, hide_index=True)
    st.latex(r"PV(EPS_t) = \frac{EPS_t}{(1+r)^t}")
    st.markdown(f"**Sum of PV of EPS (years 1–5):** {sum(pv_eps):.2f}")

# ---- Collapsible: Step 3 - Terminal value ----
with st.expander("Step 3: Terminal value (value of earnings after year 5)", expanded=True):
    st.markdown("""
    After year 5 we assume EPS grows at the **terminal growth rate** forever.  
    We value that infinite stream at the end of year 5, then discount it to today.
    """)
    st.markdown(f"- **EPS at end of year 5:** {eps_list[5]:.2f}")
    st.markdown(f"- **EPS in year 6:** EPS₅ × (1 + g_term) = {eps_list[5]:.2f} × (1 + {g_term}) = **{eps_6:.2f}**")
    st.markdown(f"- **Terminal value at end of year 5:** TV₅ = EPS₆ / (r − g) = {eps_6:.2f} / ({r} − {g_term}) = **{tv_5:.2f}**")
    st.markdown(f"- **Present value of terminal value:** PV(TV₅) = TV₅ / (1+r)⁵ = {tv_5:.2f} / {(1+r)**5:.4f} = **{pv_tv:.2f}**")
    st.latex(r"TV_5 = \frac{EPS_6}{r - g},\quad EPS_6 = EPS_5 \times (1+g_{term})")

# ---- Collapsible: Step 4 - Intrinsic value ----
with st.expander("Step 4: Intrinsic value per share", expanded=True):
    st.markdown("""
    Intrinsic value is the sum of the present values of EPS (years 1–5) plus the present value of the terminal value.
    """)
    st.markdown(f"- Sum of PV(EPS) for years 1–5: **{sum(pv_eps):.2f}**")
    st.markdown(f"- Plus PV(Terminal value): **{pv_tv:.2f}**")
    st.markdown(f"- **Intrinsic value per share:** **{intrinsic_value:.2f}**")

# ---- Collapsible: Step 5 - Margin of safety ----
with st.expander("Step 5: Price to pay (margin of safety)", expanded=True):
    st.markdown("""
    A **margin of safety** is a discount to intrinsic value. If your margin of safety is 50%,  
    you only want to pay up to 50% of the calculated intrinsic value.
    """)
    st.markdown(f"- Intrinsic value: **{intrinsic_value:.2f}**")
    st.markdown(f"- Margin of safety: **{margin_of_safety_pct}%** → multiply by (1 − {margin_of_safety_pct}/100) = **{1 - margin_of_safety_pct/100:.2f}**")
    st.markdown(f"- **Maximum price to pay per share:** **{price_to_pay:.2f}**")

# ---- Key metrics ----
st.divider()
st.subheader("Summary")
m1, m2, m3 = st.columns(3)
m1.metric("Intrinsic value per share", f"{intrinsic_value:.2f}")
m2.metric("Margin of safety", f"{margin_of_safety_pct}%")
m3.metric("Max price to pay", f"{price_to_pay:.2f}")

# ---- Charts ----
st.subheader("Charts")

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.markdown("**Projected EPS (current and next 5 years)**")
    fig_eps = go.Figure()
    fig_eps.add_trace(
        go.Bar(
            x=["Current", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
            y=[round(eps_list[i], 2) for i in range(6)],
            text=[round(eps_list[i], 2) for i in range(6)],
            textposition="outside",
        )
    )
    fig_eps.update_layout(
        xaxis_title="Period",
        yaxis_title="EPS",
        showlegend=False,
        margin=dict(t=20),
        height=350,
    )
    st.plotly_chart(fig_eps, use_container_width=True)

with chart_col2:
    st.markdown("**Valuation breakdown (present values)**")
    pv_labels = ["PV(EPS Y1)", "PV(EPS Y2)", "PV(EPS Y3)", "PV(EPS Y4)", "PV(EPS Y5)", "PV(Terminal)"]
    pv_values = [round(pv_eps[i], 2) for i in range(5)] + [round(pv_tv, 2)]
    fig_pv = go.Figure(
        go.Bar(
            x=pv_labels,
            y=pv_values,
            text=pv_values,
            textposition="outside",
        )
    )
    fig_pv.update_layout(
        xaxis_title="Component",
        yaxis_title="Present value",
        showlegend=False,
        margin=dict(t=20),
        height=350,
    )
    st.plotly_chart(fig_pv, use_container_width=True)

st.caption("DEPS Valuation Dashboard — Adjust sidebar assumptions and inputs above to recalculate.")
