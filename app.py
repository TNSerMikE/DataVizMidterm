import streamlit as st
import streamlit.components.v1 as components
import wbdata
import pandas as pd
import plotly.express as px
from datetime import datetime
import numpy as np

# CSS
st.set_page_config(
    page_title="Global Development Explorer",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* ── Dark background ── */
    .stApp {
        background-color: #0f0f0f;
        color: #e8e8e8;
    }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background-color: #181818;
        border-right: 1px solid #272727;
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown li,
    section[data-testid="stSidebar"] label {
        color: #c4c4c4 !important;
    }

    /* ── Titles ── */
    .main-title {
        font-family: 'Segoe UI', sans-serif;
        font-size: 2.2rem;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 0;
        letter-spacing: -0.5px;
    }
    .sub-title {
        font-family: 'Segoe UI', sans-serif;
        font-size: 1rem;
        color: #717171;
        margin-top: 4px;
        margin-bottom: 24px;
    }

    /* ── Metric cards ── */
    div[data-testid="stMetric"] {
        background: #181818;
        border: 1px solid #272727;
        border-radius: 12px;
        padding: 14px 18px;
    }
    div[data-testid="stMetric"] label {
        color: #717171 !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #ffffff !important;
    }

    /* ── Slider track ── */
    .stSlider > div > div > div > div {
        background-color: #3884ff !important;
    }

    /* ── Multiselect tags ── */
    span[data-baseweb="tag"] {
        background-color: #272727 !important;
        color: #e8e8e8 !important;
    }

    /* ── Hide footer only (keep header for sidebar toggle) ── */
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Data loading (cached)
@st.cache_data(show_spinner="Fetching World Bank data...")
def load_world_bank_data():
    """Fetch and clean World Bank indicators for selected countries."""

    indicators = {
        "SE.XPD.TOTL.GD.ZS": "Education Spending (% of GDP)",
        "SP.DYN.LE00.IN":    "Life Expectancy (years)",
        "NY.GDP.PCAP.CD":    "GDP per Capita (USD)",
        "SH.XPD.CHEX.GD.ZS": "Health Spending (% of GDP)",
        "SP.POP.TOTL":       "Population",
        "EN.ATM.CO2E.PC":    "CO2 Emissions (metric tons per capita)",
    }

    countries = [
        "USA", "CHN", "IND", "BRA", "ZAF", "DEU", "JPN",
        "GBR", "FRA", "NGA", "MEX", "KOR", "AUS", "CAN",
        "ARG", "IDN", "RUS", "SAU", "SWE", "KEN",
    ]

    data_date = (datetime(2000, 1, 1), datetime(2022, 12, 31))
    df_list = []

    for indicator_code, indicator_name in indicators.items():
        try:
            raw = wbdata.get_data(indicator_code, country=countries, date=data_date)
            df = pd.DataFrame(raw)
            df["country"] = df["country"].apply(lambda x: x["value"])
            df["date"] = pd.to_datetime(df["date"])
            df["year"] = df["date"].dt.year
            df["indicator"] = indicator_name
            df_list.append(df)
        except Exception:
            pass

    combined = pd.concat(df_list, ignore_index=True)

    pivot = combined.pivot_table(
        index=["country", "year"],
        columns="indicator",
        values="value",
    ).reset_index()

    pivot = pivot.sort_values(["country", "year"])
    for col in pivot.columns:
        if col not in ("country", "year"):
            pivot[col] = pivot.groupby("country")[col].transform(
                lambda s: s.ffill().bfill()
            )

    return pivot, list(indicators.values())


pivot_df, available_indicators = load_world_bank_data()

axis_indicators = [i for i in available_indicators if i != "Population"]
bubble_options = ["Population", "GDP per Capita (USD)", "Fixed Size"]


def get_unit(indicator_name):
    """Extract parenthetical unit, e.g. '% of GDP'."""
    if "(" in indicator_name and ")" in indicator_name:
        return indicator_name.split("(")[1].split(")")[0]
    return ""


# Side Nav
with st.sidebar:
    st.markdown("## Mike's Midterm Visualization")
    st.markdown("---")

    all_countries = sorted(pivot_df["country"].unique())
    selected_countries = st.multiselect(
        "Select Countries",
        options=all_countries,
        default=["United States", "China", "India", "Brazil",
                 "Germany", "Japan", "Nigeria", "South Africa"],
        help="Choose which countries to display on the chart",
    )

    st.markdown("---")

    x_axis = st.selectbox(
        "X-Axis Indicator",
        options=axis_indicators,
        index=axis_indicators.index("Education Spending (% of GDP)")
            if "Education Spending (% of GDP)" in axis_indicators else 0,
    )

    y_axis = st.selectbox(
        "Y-Axis Indicator",
        options=axis_indicators,
        index=axis_indicators.index("Life Expectancy (years)")
            if "Life Expectancy (years)" in axis_indicators else 1,
    )

    bubble_size = st.selectbox(
        "Bubble Size",
        options=bubble_options,
        index=0,
    )

    st.markdown("---")
    st.markdown(
        "<p style='color:#555; font-size:0.75rem;'>"
        "Data: World Bank Open Data | 2000-2022</p>",
        unsafe_allow_html=True,
    )


# Main & Metric Cards
st.markdown('<p class="main-title">Global Development Explorer</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-title">Visualizing relationships between education, health, economy '
    'and environment across 20 countries | 2000-2022</p>',
    unsafe_allow_html=True,
)

# Year Slider
years = sorted(pivot_df["year"].unique())
if len(years) > 1:
    selected_year = st.slider(
        "Year",
        min_value=int(min(years)),
        max_value=int(max(years)),
        value=int(max(years)),
        step=1,
    )
else:
    selected_year = years[0]

# Filter data
filtered = pivot_df[
    (pivot_df["country"].isin(selected_countries)) &
    (pivot_df["year"] == selected_year)
].copy()

# Metric cards with units
if not filtered.empty:
    x_unit = get_unit(x_axis)
    y_unit = get_unit(y_axis)
    x_short = x_axis.split("(")[0].strip()
    y_short = y_axis.split("(")[0].strip()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        avg_x = filtered[x_axis].mean()
        if x_unit == "USD":
            st.metric(label=f"Avg {x_short}", value=f"${avg_x:,.0f}")
        else:
            st.metric(label=f"Avg {x_short}", value=f"{avg_x:.1f} {x_unit}")
    with col2:
        avg_y = filtered[y_axis].mean()
        if y_unit == "USD":
            st.metric(label=f"Avg {y_short}", value=f"${avg_y:,.0f}")
        else:
            st.metric(label=f"Avg {y_short}", value=f"{avg_y:.1f} {y_unit}")
    with col3:
        st.metric(label="Countries Shown", value=len(filtered))
    with col4:
        st.metric(label="Year", value=selected_year)


# Chart
if filtered.empty or x_axis not in filtered.columns or y_axis not in filtered.columns:
    st.warning("No data available for the current selection. Try adjusting the filters.")
else:
    # Bubble sizes
    if bubble_size == "Fixed Size":
        filtered["_size"] = 20
        size_col = "_size"
        size_max = 20
    elif bubble_size == "Population" and "Population" in filtered.columns:
        filtered["_size"] = filtered["Population"].fillna(0)
        size_col = "_size"
        size_max = 55
    elif bubble_size == "GDP per Capita (USD)" and "GDP per Capita (USD)" in filtered.columns:
        filtered["_size"] = filtered["GDP per Capita (USD)"].fillna(0)
        size_col = "_size"
        size_max = 55
    else:
        filtered["_size"] = 20
        size_col = "_size"
        size_max = 20

    color_sequence = [
        "#3884ff", "#ff4d6a", "#00e5a0", "#ffb547", "#b45aff",
        "#00c8ff", "#ff6f3c", "#3ddc84", "#ff85c8", "#7ecfff",
        "#ffd166", "#06d6a0", "#e63946", "#457b9d", "#f4a261",
        "#2ec4b6", "#e76f51", "#264653", "#a8dadc", "#ffafcc",
    ]

    hover_cols = [c for c in available_indicators if c in filtered.columns]

    fig = px.scatter(
        filtered,
        x=x_axis,
        y=y_axis,
        color="country",
        size=size_col,
        size_max=size_max,
        hover_name="country",
        hover_data={c: ":.2f" for c in hover_cols},
        color_discrete_sequence=color_sequence,
    )

    # chart layout and styling
    fig.update_layout(
        plot_bgcolor="#101014",
        paper_bgcolor="#101014",
        font=dict(family="Segoe UI, sans-serif", size=13, color="#c4c4c4"),
        title=dict(text=""),
        showlegend=True,
        legend=dict(
            title=dict(text="Country", font=dict(color="#888")),
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            font=dict(color="#c4c4c4"),
        ),
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis=dict(
            title=dict(text=x_axis, font=dict(size=14, color="#888")),
            showgrid=True,
            gridcolor="#1e1e24",
            gridwidth=1,
            zeroline=False,
            color="#888",
        ),
        yaxis=dict(
            title=dict(text=y_axis, font=dict(size=14, color="#888")),
            showgrid=True,
            gridcolor="#1e1e24",
            gridwidth=1,
            zeroline=False,
            color="#888",
        ),
        hoverlabel=dict(
            bgcolor="#222",
            font_size=12,
            font_color="#eee",
            bordercolor="#444",
        ),
        height=520,
    )

    fig.update_traces(
        marker=dict(
            line=dict(width=1, color="rgba(255,255,255,0.12)"),
            opacity=0.88,
        )
    )

    # Render chart as HTML with blue ambient glow baked in
    # Convert the Plotly figure to a standalone HTML string,
    # then wrap it in a div that has the glow box-shadow.
    # Using st.components.v1.html bypasses Streamlit's overflow clipping.
    chart_html = fig.to_html(
        include_plotlyjs="cdn",
        full_html=False,
        config={"displayModeBar": False},
    )

    glow_html = f"""
    <div style="
        padding: 14px;
        border-radius: 18px;
        background: #101014;
        border: 1px solid #1c2a40;
        box-shadow:
            0 0 40px 10px rgba(56, 120, 255, 0.15),
            0 0 80px 30px rgba(56, 120, 255, 0.08),
            0 0 140px 50px rgba(40, 100, 220, 0.05);
        margin: 12px 0 24px 0;
    ">
        {chart_html}
    </div>
    """

    components.html(glow_html, height=580, scrolling=False)

    # Data Table
    with st.expander("View Raw Data"):
        display_cols = ["country", "year"] + [c for c in available_indicators if c in filtered.columns]
        st.dataframe(
            filtered[display_cols].reset_index(drop=True),
            use_container_width=True,
            height=300,
        )