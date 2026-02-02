"""
MBTA Revenue Forecasting Dashboard
Comprehensive analytics for fare evasion and revenue optimization

Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.station_metadata import (
    ALL_STATIONS, FARE_PRICES, BASELINE_EVASION_RATES,
    GREEN_LINE_E_SURFACE, GREEN_LINE_B_SURFACE,
    get_station_evasion_rate
)
from src.revenue_model import MBTARevenueModel
from src.data_loader import MBTADataLoader

st.set_page_config(
    page_title="MBTA Revenue Model",
    page_icon="T",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: bold; color: #1E3A5F; margin-bottom: 0; }
    .sub-header { font-size: 1.2rem; color: #666; margin-top: 0; }
    .metric-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px; color: white; }
    .stMetric { background-color: #f8f9fa; padding: 15px; border-radius: 10px; border-left: 4px solid #00843D; }
    div[data-testid="stMetricValue"] { font-size: 1.8rem; }
</style>
""", unsafe_allow_html=True)

LINE_COLORS = {
    "Red": "#DA291C", "Orange": "#ED8B00", "Blue": "#003DA5",
    "Green-B": "#00843D", "Green-C": "#00843D", "Green-D": "#00843D", "Green-E": "#00843D",
}

@st.cache_resource
def load_model():
    return MBTARevenueModel()

@st.cache_data
def load_data():
    loader = MBTADataLoader()
    try:
        ridership = loader.load_from_csv("ridership_daily.csv")
        ridership['date'] = pd.to_datetime(ridership['date'])
        gated = loader.load_from_csv("gated_entries_daily.csv")
        gated['date'] = pd.to_datetime(gated['date'])
        financial = loader.load_financial_data()
    except:
        ridership = loader.generate_synthetic_ridership(start_year=2015, end_year=2025)
        gated = loader.generate_synthetic_gated_entries(start_year=2015, end_year=2025)
        financial = loader.load_financial_data()
    return ridership, gated, financial

model = load_model()
ridership_df, gated_df, financial_df = load_data()

# Sidebar
st.sidebar.markdown("# MBTA Revenue Model")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    ["Executive Summary", "Ridership Trends", "Line Analysis", "Station Deep Dive", 
     "Scenario Simulator", "Combined Scenarios", "Historical Financials", 
     "University Corridor", "Data Explorer", "ML Models"]
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Data Coverage**")
st.sidebar.markdown(f"Ridership: {ridership_df['year'].min()}-{ridership_df['year'].max()}")
st.sidebar.markdown(f"Financial: {financial_df['fiscal_year'].min()}-{financial_df['fiscal_year'].max()}")
st.sidebar.markdown("---")
st.sidebar.markdown("**Built by:** Atharva Keskar")

# ============== PAGE: EXECUTIVE SUMMARY ==============
if page == "Executive Summary":
    st.markdown('<p class="main-header">MBTA Revenue Forecasting Model</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Executive Dashboard - Key Performance Indicators</p>', unsafe_allow_html=True)
    st.markdown("---")
    
    loss_results = model.calculate_daily_revenue_loss()
    
    # Top KPIs
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Annual Loss", f"${loss_results['annual_loss_estimate']/1e6:.1f}M", delta="-$55.8K/day", delta_color="inverse")
    with col2:
        st.metric("Evaded Rides/Day", f"{loss_results['total_evaded_rides']:,.0f}")
    with col3:
        max_line = max(loss_results['by_line'].items(), key=lambda x: x[1]['evasion_rate'])
        st.metric("Highest Evasion", f"{max_line[0]}", delta=f"{max_line[1]['evasion_rate']:.1%}")
    with col4:
        st.metric("Fare Recovery", f"{financial_df[financial_df['fiscal_year']==2024]['fare_recovery_ratio'].values[0]*100:.1f}%")
    with col5:
        st.metric("FY2024 Deficit", "$516M", delta="+$16M YoY", delta_color="inverse")
    
    st.markdown("---")
    
    # Row 2: Main charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Evasion Rate by Line")
        lines = list(loss_results['by_line'].keys())
        rates = [loss_results['by_line'][l]['evasion_rate'] * 100 for l in lines]
        colors = [LINE_COLORS.get(l, '#666') for l in lines]
        sorted_data = sorted(zip(lines, rates, colors), key=lambda x: x[1], reverse=True)
        lines, rates, colors = zip(*sorted_data)
        
        fig = go.Figure(go.Bar(x=rates, y=lines, orientation='h', marker_color=colors,
                               text=[f'{r:.1f}%' for r in rates], textposition='outside'))
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(range=[0, max(rates)*1.3]))
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("25-Year Fare Recovery Trend")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=financial_df['fiscal_year'], y=financial_df['fare_recovery_ratio']*100,
                                 mode='lines+markers', fill='tozeroy', line=dict(color='#003DA5', width=2)))
        fig.add_vrect(x0=2020, x1=2022, fillcolor="red", opacity=0.1)
        fig.add_hline(y=35, line_dash="dash", line_color="green", annotation_text="Healthy (35%)")
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(range=[0, 45]))
        st.plotly_chart(fig, use_container_width=True)
    
    # Row 3: More charts
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("Daily Loss by Line")
        losses = [loss_results['by_line'][l]['daily_revenue_loss'] for l in loss_results['by_line']]
        fig = go.Figure(go.Pie(labels=list(loss_results['by_line'].keys()), values=losses,
                               marker_colors=[LINE_COLORS.get(l, '#666') for l in loss_results['by_line']], hole=0.4))
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Monthly Ridership (2024)")
        monthly = ridership_df[ridership_df['year'] == 2024].groupby('month')['ridership'].sum().reset_index()
        fig = go.Figure(go.Bar(x=monthly['month'], y=monthly['ridership']/1e6, marker_color='#00843D'))
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="Month", yaxis_title="Ridership (M)")
        st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        st.subheader("Station Types")
        stations_df = pd.DataFrame(ALL_STATIONS)
        type_counts = stations_df['type'].value_counts()
        fig = go.Figure(go.Pie(labels=['Gated', 'Ungated'], values=[type_counts.get('gated', 0), type_counts.get('ungated', 0)],
                               marker_colors=['#003DA5', '#DA291C'], hole=0.4))
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)
    
    # Row 4: Key insights
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Key Findings")
        st.markdown("""
        - **$20.4M** estimated annual revenue loss from fare evasion
        - **Green Line B** has highest evasion at 20.1% (ungated surface stops)
        - **University corridor** (Heath St to Northeastern) peaks at 35% evasion
        - Fare recovery dropped from 35% pre-pandemic to 21% in FY2024
        - Operating costs grew 4x since 2000 while fares grew 2.4x
        """)
    
    with col2:
        st.subheader("Scenario Impact Summary")
        scenarios = {
            "Gate All Stops": model.run_scenario("gate_all").get("annual_improvement", 0) / 1e6,
            "Enforcement +50%": model.run_scenario("increase_enforcement", {"reduction_pct": 0.5}).get("annual_improvement", 0) / 1e6,
            "Fare +10%": model.run_scenario("fare_increase", {"increase_pct": 0.1}).get("annual_revenue_change", 0) / 1e6,
        }
        for name, impact in scenarios.items():
            st.markdown(f"- **{name}**: +${impact:.1f}M/year")

# ============== PAGE: RIDERSHIP TRENDS ==============
elif page == "Ridership Trends":
    st.header("Ridership Trends Analysis")
    st.markdown("Explore 10+ years of daily ridership data with multiple visualization options.")
    st.markdown("---")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        year_range = st.slider("Year Range", int(ridership_df['year'].min()), int(ridership_df['year'].max()), 
                               (2019, 2025))
    with col2:
        selected_lines = st.multiselect("Select Lines", ridership_df['line'].unique().tolist(),
                                         default=["Red", "Orange", "Green-E"])
    with col3:
        aggregation = st.selectbox("Aggregation", ["Daily", "Weekly", "Monthly", "Yearly"])
    
    # Filter data
    filtered = ridership_df[(ridership_df['year'] >= year_range[0]) & 
                            (ridership_df['year'] <= year_range[1]) &
                            (ridership_df['line'].isin(selected_lines))]
    
    # Aggregate
    if aggregation == "Weekly":
        filtered['period'] = filtered['date'].dt.to_period('W').dt.start_time
        agg_df = filtered.groupby(['period', 'line'])['ridership'].mean().reset_index()
    elif aggregation == "Monthly":
        filtered['period'] = filtered['date'].dt.to_period('M').dt.start_time
        agg_df = filtered.groupby(['period', 'line'])['ridership'].mean().reset_index()
    elif aggregation == "Yearly":
        agg_df = filtered.groupby(['year', 'line'])['ridership'].mean().reset_index()
        agg_df['period'] = pd.to_datetime(agg_df['year'], format='%Y')
    else:
        agg_df = filtered.copy()
        agg_df['period'] = agg_df['date']
    
    st.markdown("---")
    
    # Main trend chart
    st.subheader("Ridership Over Time")
    fig = go.Figure()
    for line in selected_lines:
        line_data = agg_df[agg_df['line'] == line]
        fig.add_trace(go.Scatter(x=line_data['period'], y=line_data['ridership'],
                                 name=line, line=dict(color=LINE_COLORS.get(line, '#666'), width=2)))
    fig.add_vrect(x0="2020-03-01", x1="2021-06-01", fillcolor="red", opacity=0.1, annotation_text="COVID")
    fig.update_layout(height=400, xaxis_title="Date", yaxis_title="Ridership", legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Row 2: Analysis charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Year-over-Year Comparison")
        yoy = ridership_df.groupby('year')['ridership'].sum().reset_index()
        yoy['ridership_m'] = yoy['ridership'] / 1e9
        fig = go.Figure(go.Bar(x=yoy['year'], y=yoy['ridership_m'], 
                               marker_color=['#DA291C' if y in [2020, 2021] else '#003DA5' for y in yoy['year']]))
        fig.update_layout(height=350, xaxis_title="Year", yaxis_title="Total Ridership (Billions)")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Seasonal Pattern")
        seasonal = ridership_df.groupby('month')['ridership'].mean().reset_index()
        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        fig = go.Figure(go.Scatter(x=month_names, y=seasonal['ridership'], mode='lines+markers',
                                   fill='tozeroy', line=dict(color='#00843D', width=3)))
        fig.update_layout(height=350, xaxis_title="Month", yaxis_title="Avg Daily Ridership")
        fig.add_annotation(x='Sep', y=seasonal['ridership'].max(), text="Back to School Peak", showarrow=True)
        st.plotly_chart(fig, use_container_width=True)
    
    # Row 3: More analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Weekday vs Weekend")
        dow = ridership_df.groupby('is_weekend')['ridership'].mean().reset_index()
        fig = go.Figure(go.Bar(x=['Weekday', 'Weekend'], y=dow['ridership'],
                               marker_color=['#003DA5', '#ED8B00']))
        fig.update_layout(height=300, yaxis_title="Avg Daily Ridership")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Day of Week Pattern")
        dow_detail = ridership_df.groupby('day_of_week')['ridership'].mean().reset_index()
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        fig = go.Figure(go.Bar(x=days, y=dow_detail['ridership'],
                               marker_color=['#003DA5']*5 + ['#ED8B00']*2))
        fig.update_layout(height=300, yaxis_title="Avg Daily Ridership")
        st.plotly_chart(fig, use_container_width=True)
    
    # COVID Impact Analysis
    st.markdown("---")
    st.subheader("COVID-19 Impact Analysis")
    
    col1, col2, col3 = st.columns(3)
    
    pre_covid = ridership_df[ridership_df['year'] == 2019]['ridership'].mean()
    covid_low = ridership_df[ridership_df['year'] == 2021]['ridership'].mean()
    current = ridership_df[ridership_df['year'] == 2024]['ridership'].mean()
    
    with col1:
        st.metric("Pre-COVID Avg (2019)", f"{pre_covid:,.0f}", delta="Baseline")
    with col2:
        pct_drop = (covid_low - pre_covid) / pre_covid * 100
        st.metric("COVID Low (2021)", f"{covid_low:,.0f}", delta=f"{pct_drop:.0f}%", delta_color="inverse")
    with col3:
        recovery = (current - covid_low) / (pre_covid - covid_low) * 100
        st.metric("Current (2024)", f"{current:,.0f}", delta=f"{recovery:.0f}% recovered")
    
    # Line comparison
    st.subheader("Line-by-Line Recovery")
    line_recovery = []
    for line in ridership_df['line'].unique():
        pre = ridership_df[(ridership_df['year'] == 2019) & (ridership_df['line'] == line)]['ridership'].mean()
        curr = ridership_df[(ridership_df['year'] == 2024) & (ridership_df['line'] == line)]['ridership'].mean()
        line_recovery.append({'Line': line, 'Pre-COVID': pre, 'Current': curr, 'Recovery %': curr/pre*100})
    
    recovery_df = pd.DataFrame(line_recovery).sort_values('Recovery %', ascending=True)
    
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Pre-COVID (2019)', y=recovery_df['Line'], x=recovery_df['Pre-COVID'], orientation='h', marker_color='#003DA5'))
    fig.add_trace(go.Bar(name='Current (2024)', y=recovery_df['Line'], x=recovery_df['Current'], orientation='h', marker_color='#00843D'))
    fig.update_layout(height=350, barmode='group', xaxis_title="Avg Daily Ridership", legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True)

# ============== PAGE: LINE ANALYSIS ==============
elif page == "Line Analysis":
    st.header("Analysis by Transit Line")
    st.markdown("---")
    
    loss_results = model.calculate_daily_revenue_loss()
    selected_line = st.selectbox("Select Line", list(loss_results['by_line'].keys()), index=3)
    
    line_data = loss_results['by_line'][selected_line]
    stations_df = pd.DataFrame(ALL_STATIONS)
    line_stations = stations_df[stations_df['line'] == selected_line]
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Evasion Rate", f"{line_data['evasion_rate']:.1%}")
    with col2:
        st.metric("Daily Loss", f"${line_data['daily_revenue_loss']:,.0f}")
    with col3:
        st.metric("Evaded Rides/Day", f"{line_data['evaded_rides']:,.0f}")
    with col4:
        st.metric("Ungated Stations", line_data['ungated_stations'])
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader(f"{selected_line} Daily Ridership (2015-2025)")
        line_ridership = ridership_df[ridership_df['line'] == selected_line]
        monthly = line_ridership.groupby(line_ridership['date'].dt.to_period('M'))['ridership'].mean().reset_index()
        monthly['date'] = monthly['date'].dt.to_timestamp()
        
        fig = go.Figure(go.Scatter(x=monthly['date'], y=monthly['ridership'], mode='lines',
                                   fill='tozeroy', line=dict(color=LINE_COLORS.get(selected_line, '#666'), width=2)))
        fig.add_vrect(x0="2020-03-01", x1="2021-06-01", fillcolor="red", opacity=0.1)
        fig.update_layout(height=350, xaxis_title="Date", yaxis_title="Avg Daily Ridership")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Station Breakdown")
        display_df = line_stations[['station', 'type', 'near_university']].copy()
        display_df['Evasion Rate'] = display_df.apply(
            lambda x: f"{get_station_evasion_rate(x.to_dict(), 9)*100:.0f}%", axis=1)
        display_df.columns = ['Station', 'Type', 'Near University', 'Evasion Rate']
        st.dataframe(display_df, use_container_width=True, hide_index=True, height=350)
    
    # All lines comparison
    st.markdown("---")
    st.subheader("All Lines Comparison")
    
    comparison_df = pd.DataFrame([
        {'Line': ln, 'Evasion Rate': data['evasion_rate']*100, 'Daily Loss': data['daily_revenue_loss'],
         'Evaded Rides': data['evaded_rides'], 'Ungated': data['ungated_stations']}
        for ln, data in loss_results['by_line'].items()
    ])
    
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Evasion Rate (%)", "Daily Loss ($)", "Evaded Rides"))
    colors = [LINE_COLORS.get(l, '#666') for l in comparison_df['Line']]
    
    fig.add_trace(go.Bar(x=comparison_df['Line'], y=comparison_df['Evasion Rate'], marker_color=colors), row=1, col=1)
    fig.add_trace(go.Bar(x=comparison_df['Line'], y=comparison_df['Daily Loss'], marker_color=colors), row=1, col=2)
    fig.add_trace(go.Bar(x=comparison_df['Line'], y=comparison_df['Evaded Rides'], marker_color=colors), row=1, col=3)
    fig.update_layout(height=350, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

# ============== PAGE: STATION DEEP DIVE ==============
elif page == "Station Deep Dive":
    st.header("Station-Level Analysis")
    st.markdown("---")
    
    stations_df = pd.DataFrame(ALL_STATIONS)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        line_filter = st.multiselect("Filter by Line", stations_df['line'].unique().tolist(), default=['Green-E', 'Green-B'])
    with col2:
        type_filter = st.multiselect("Filter by Type", ['gated', 'ungated'], default=['ungated'])
    with col3:
        uni_filter = st.checkbox("Only near universities", value=False)
    
    filtered = stations_df[(stations_df['line'].isin(line_filter)) & (stations_df['type'].isin(type_filter))]
    if uni_filter:
        filtered = filtered[filtered['near_university'] == True]
    
    filtered['evasion_rate'] = filtered.apply(lambda x: get_station_evasion_rate(x.to_dict(), 9) * 100, axis=1)
    filtered = filtered.sort_values('evasion_rate', ascending=False)
    
    st.markdown(f"**Showing {len(filtered)} stations**")
    
    if not filtered.empty:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            fig = go.Figure(go.Bar(
                x=filtered['evasion_rate'], y=filtered['station'], orientation='h',
                marker_color=[LINE_COLORS.get(l, '#666') for l in filtered['line']],
                text=[f"{r:.0f}%" for r in filtered['evasion_rate']], textposition='outside'
            ))
            fig.update_layout(height=max(400, len(filtered)*25), margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Station Data")
            st.dataframe(
                filtered[['station', 'line', 'type', 'evasion_rate']].rename(columns={
                    'station': 'Station', 'line': 'Line', 'type': 'Type', 'evasion_rate': 'Evasion %'
                }),
                use_container_width=True, hide_index=True, height=400
            )
    
    # Heatmap
    if 'year' in gated_df.columns:
        st.markdown("---")
        st.subheader("Station Evasion Heatmap (Top 15 Stations)")
        
        top_stations = gated_df.groupby('station')['evasion_rate'].mean().nlargest(15).index.tolist()
        heatmap_data = gated_df[gated_df['station'].isin(top_stations)].groupby(['station', 'year'])['evasion_rate'].mean().unstack()
        
        fig = go.Figure(data=go.Heatmap(
            z=heatmap_data.values * 100,
            x=heatmap_data.columns,
            y=heatmap_data.index,
            colorscale='RdYlGn_r',
            colorbar=dict(title="Evasion %")
        ))
        fig.update_layout(height=450, xaxis_title="Year", yaxis_title="Station")
        st.plotly_chart(fig, use_container_width=True)

# ============== PAGE: SCENARIO SIMULATOR ==============
elif page == "Scenario Simulator":
    st.header("Single Scenario Simulator")
    st.markdown("Test individual interventions and see their impact.")
    st.markdown("---")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        scenario = st.selectbox("Select Scenario", 
                                ["Baseline", "Gate All Surface Stops", "Increase Enforcement", "Fare Increase", "Dynamic Pricing"])
        
        st.markdown("---")
        
        if scenario == "Increase Enforcement":
            enforcement_pct = st.slider("Evasion Reduction (%)", 10, 90, 50, 10)
            params = {"reduction_pct": enforcement_pct / 100}
            scenario_key = "increase_enforcement"
        elif scenario == "Fare Increase":
            fare_increase = st.slider("Fare Increase (%)", 5, 50, 10, 5)
            elasticity = st.slider("Price Elasticity", -0.5, -0.1, -0.3, 0.05)
            params = {"increase_pct": fare_increase / 100, "elasticity": elasticity}
            scenario_key = "fare_increase"
        elif scenario == "Dynamic Pricing":
            base_fare = st.slider("Base Fare ($)", 0.50, 2.00, 1.00, 0.25)
            per_stop = st.slider("Per Stop ($)", 0.10, 0.50, 0.30, 0.05)
            params = {"base_fare": base_fare, "per_stop_fare": per_stop}
            scenario_key = "dynamic_pricing"
        elif scenario == "Gate All Surface Stops":
            params = {}
            scenario_key = "gate_all"
        else:
            params = {}
            scenario_key = "baseline"
    
    with col2:
        st.subheader("Results")
        result = model.run_scenario(scenario_key, params)
        
        if scenario_key == "baseline":
            col_a, col_b = st.columns(2)
            with col_a:
                st.metric("Current Annual Loss", f"${result.get('annual_loss', 0)/1e6:.1f}M")
            with col_b:
                st.metric("Annual Evaded Rides", f"{result.get('annual_evaded_rides', 0):,.0f}")
        elif "annual_improvement" in result:
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("Annual Revenue Recovery", f"${result['annual_improvement']/1e6:.1f}M", delta=f"+${result['annual_improvement']/1e6:.1f}M")
            with col_b:
                st.metric("Rides Recovered/Year", f"{result.get('rides_recovered', 0):,.0f}")
            with col_c:
                st.metric("New Evasion Rate", f"~{result.get('new_evasion_rate', 0.05)*100:.0f}%")
        elif "annual_revenue_change" in result:
            change = result['annual_revenue_change']
            col_a, col_b = st.columns(2)
            with col_a:
                st.metric("Annual Revenue Change", f"${abs(change)/1e6:.1f}M",
                          delta=f"{'+' if change >= 0 else '-'}${abs(change)/1e6:.1f}M",
                          delta_color="normal" if change >= 0 else "inverse")
            with col_b:
                if 'new_fare' in result:
                    st.metric("New Fare", f"${result['new_fare']:.2f}")
    
    st.markdown("---")
    st.subheader("All Single Scenarios Comparison")
    
    scenarios_list = [
        ("Baseline", model.run_scenario("baseline")),
        ("Gate All", model.run_scenario("gate_all")),
        ("Enforcement +30%", model.run_scenario("increase_enforcement", {"reduction_pct": 0.3})),
        ("Enforcement +50%", model.run_scenario("increase_enforcement", {"reduction_pct": 0.5})),
        ("Enforcement +70%", model.run_scenario("increase_enforcement", {"reduction_pct": 0.7})),
        ("Fare +5%", model.run_scenario("fare_increase", {"increase_pct": 0.05})),
        ("Fare +10%", model.run_scenario("fare_increase", {"increase_pct": 0.1})),
        ("Fare +20%", model.run_scenario("fare_increase", {"increase_pct": 0.2})),
    ]
    
    names, impacts = [], []
    for name, res in scenarios_list:
        names.append(name)
        if "annual_improvement" in res:
            impacts.append(res["annual_improvement"] / 1e6)
        elif "annual_revenue_change" in res:
            impacts.append(res["annual_revenue_change"] / 1e6)
        else:
            impacts.append(0)
    
    colors = ["#00843D" if i >= 0 else "#DA291C" for i in impacts]
    
    fig = go.Figure(go.Bar(x=names, y=impacts, marker_color=colors,
                           text=[f"{'+'if i>=0 else ''}${i:.1f}M" for i in impacts], textposition='outside'))
    fig.update_layout(yaxis_title="Annual Revenue Impact ($ Millions)", height=400)
    fig.add_hline(y=0, line_color="black", line_width=1)
    st.plotly_chart(fig, use_container_width=True)

# ============== PAGE: COMBINED SCENARIOS ==============
elif page == "Combined Scenarios":
    st.header("Combined Scenario Builder")
    st.markdown("Mix and match multiple interventions to see compound effects.")
    st.markdown("---")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Configure Interventions")
        
        gate_all = st.checkbox("Gate All Surface Stops", value=True)
        st.caption("Install fare gates at all 54 ungated Green Line stops")
        
        st.markdown("---")
        
        enforcement = st.slider("Enforcement Level", 0, 100, 30, 10, format="%d%%")
        st.caption("Additional fare inspector deployment")
        
        st.markdown("---")
        
        fare_increase = st.slider("Fare Increase", 0, 30, 0, 5, format="%d%%")
        elasticity = st.slider("Price Elasticity", -0.5, -0.1, -0.3, 0.05)
        st.caption("Higher elasticity = more riders lost to fare increase")
    
    with col2:
        st.subheader("Combined Impact Analysis")
        
        params = {
            "gate_all": gate_all,
            "enforcement_reduction": enforcement / 100,
            "fare_increase_pct": fare_increase / 100,
            "elasticity": elasticity
        }
        
        result = model.run_scenario("combined", params)
        
        # Key metrics
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.metric("Annual Revenue Change", f"${result.get('annual_revenue_change', 0)/1e6:.1f}M",
                      delta=f"+${result.get('annual_revenue_change', 0)/1e6:.1f}M")
        with col_b:
            st.metric("Net Annual Benefit", f"${result.get('net_annual_benefit', 0)/1e6:.1f}M")
        with col_c:
            payback = result.get('payback_years', float('inf'))
            st.metric("Capital Payback", f"{payback:.1f} years" if payback < 100 else "N/A")
        
        # Breakdown
        st.markdown("---")
        st.subheader("Revenue Breakdown")
        
        breakdown = result.get('breakdown', {})
        
        fig = go.Figure(go.Waterfall(
            name="Revenue Impact",
            orientation="v",
            x=["Gating", "Enforcement", "Fare Increase", "Lost to Elasticity", "Net Change"],
            y=[
                breakdown.get('revenue_from_gating', 0) / 1e6,
                breakdown.get('revenue_from_enforcement', 0) / 1e6,
                breakdown.get('revenue_from_fare_increase', 0) / 1e6,
                breakdown.get('revenue_lost_to_elasticity', 0) / 1e6,
                result.get('annual_revenue_change', 0) / 1e6
            ],
            measure=["relative", "relative", "relative", "relative", "total"],
            connector={"line": {"color": "rgb(63, 63, 63)"}},
            increasing={"marker": {"color": "#00843D"}},
            decreasing={"marker": {"color": "#DA291C"}},
            totals={"marker": {"color": "#003DA5"}}
        ))
        fig.update_layout(height=400, yaxis_title="$ Millions")
        st.plotly_chart(fig, use_container_width=True)
        
        # Ridership impact
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Ridership Changes")
            st.markdown(f"- Rides recovered from gating: **{result.get('rides_from_gating', 0):,.0f}**/day")
            st.markdown(f"- Rides recovered from enforcement: **{result.get('rides_from_enforcement', 0):,.0f}**/day")
            st.markdown(f"- Rides lost to elasticity: **{result.get('rides_lost_to_elasticity', 0):,.0f}**/day")
            st.markdown(f"- **Net change: {result.get('net_ridership_change', 0):,.0f}**/day")
        
        with col_b:
            st.subheader("Cost Analysis")
            st.markdown(f"- Capital cost (gates): **${result.get('gating_capital_cost', 0)/1e6:.1f}M**")
            st.markdown(f"- Annual enforcement cost: **${result.get('enforcement_annual_cost', 0)/1e6:.1f}M**")
            st.markdown(f"- New fare: **${result.get('new_fare', 2.40):.2f}**")
    
    # Preset scenarios comparison
    st.markdown("---")
    st.subheader("Preset Combined Scenarios")
    
    presets = [
        ("Baseline", {"gate_all": False, "enforcement_reduction": 0, "fare_increase_pct": 0}),
        ("Gate Only", {"gate_all": True, "enforcement_reduction": 0, "fare_increase_pct": 0}),
        ("Gate + Enforcement", {"gate_all": True, "enforcement_reduction": 0.5, "fare_increase_pct": 0}),
        ("Gate + Fare +10%", {"gate_all": True, "enforcement_reduction": 0, "fare_increase_pct": 0.1}),
        ("Enforcement + Fare", {"gate_all": False, "enforcement_reduction": 0.5, "fare_increase_pct": 0.1}),
        ("All Three", {"gate_all": True, "enforcement_reduction": 0.3, "fare_increase_pct": 0.1}),
        ("Aggressive", {"gate_all": True, "enforcement_reduction": 0.7, "fare_increase_pct": 0.2}),
    ]
    
    preset_results = []
    for name, p in presets:
        r = model.run_scenario("combined", p)
        preset_results.append({
            'Scenario': name,
            'Annual Revenue': r.get('annual_revenue_change', 0) / 1e6,
            'Net Benefit': r.get('net_annual_benefit', 0) / 1e6,
            'Capital Cost': r.get('gating_capital_cost', 0) / 1e6,
            'Payback Years': min(r.get('payback_years', 999), 99)
        })
    
    preset_df = pd.DataFrame(preset_results)
    
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Annual Revenue', x=preset_df['Scenario'], y=preset_df['Annual Revenue'], marker_color='#003DA5'))
    fig.add_trace(go.Bar(name='Net Benefit', x=preset_df['Scenario'], y=preset_df['Net Benefit'], marker_color='#00843D'))
    fig.update_layout(barmode='group', height=400, yaxis_title="$ Millions", legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True)
    
    st.dataframe(preset_df.round(1), use_container_width=True, hide_index=True)

# ============== PAGE: HISTORICAL FINANCIALS ==============
elif page == "Historical Financials":
    st.header("Historical Financial Analysis (2000-2025)")
    st.markdown("25 years of MBTA financial data.")
    st.markdown("---")
    
    tab1, tab2, tab3, tab4 = st.tabs(["Fare Recovery", "Ridership", "Budget Gap", "Deficit"])
    
    with tab1:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=financial_df['fiscal_year'], y=financial_df['fare_recovery_ratio']*100,
                                 mode='lines+markers', fill='tozeroy', line=dict(color='#003DA5', width=3)))
        fig.add_hline(y=35, line_dash="dash", line_color="green", annotation_text="Healthy (35%)")
        fig.add_vrect(x0=2020, x1=2022, fillcolor="red", opacity=0.1, annotation_text="COVID")
        fig.update_layout(title="Fare Recovery Ratio", height=450, yaxis=dict(range=[0, 45]), xaxis_title="Fiscal Year", yaxis_title="%")
        st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=financial_df['fiscal_year'], y=financial_df['ridership_millions'],
                                 mode='lines+markers', fill='tozeroy', line=dict(color='#00843D', width=3)))
        fig.add_vrect(x0=2020, x1=2022, fillcolor="red", opacity=0.1)
        fig.add_annotation(x=2014, y=410, text="Peak: 410M", showarrow=True)
        fig.add_annotation(x=2021, y=78, text="COVID Low", showarrow=True, font=dict(color="red"))
        fig.update_layout(title="Annual Ridership", height=450, xaxis_title="Fiscal Year", yaxis_title="Millions")
        st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=financial_df['fiscal_year'], y=financial_df['operating_budget']/1e9,
                                 mode='lines+markers', name='Operating Budget', line=dict(color='#DA291C', width=3)))
        fig.add_trace(go.Scatter(x=financial_df['fiscal_year'], y=financial_df['fare_revenue']/1e9,
                                 mode='lines+markers', name='Fare Revenue', line=dict(color='#00843D', width=3)))
        fig.update_layout(title="Budget vs Fare Revenue", height=450, xaxis_title="Fiscal Year", yaxis_title="$ Billions")
        st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        colors = ['#DA291C' if d > 200e6 else '#ED8B00' if d > 0 else '#00843D' for d in financial_df['deficit']]
        fig = go.Figure(go.Bar(x=financial_df['fiscal_year'], y=financial_df['deficit']/1e6, marker_color=colors))
        fig.add_hline(y=400, line_dash="dash", line_color="red", annotation_text="Crisis Level")
        fig.update_layout(title="Annual Deficit", height=450, xaxis_title="Fiscal Year", yaxis_title="$ Millions")
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.subheader("Historical Data Table")
    display_df = financial_df.copy()
    display_df['operating_budget'] = display_df['operating_budget'].apply(lambda x: f"${x/1e9:.2f}B")
    display_df['fare_revenue'] = display_df['fare_revenue'].apply(lambda x: f"${x/1e6:.0f}M")
    display_df['fare_recovery_ratio'] = display_df['fare_recovery_ratio'].apply(lambda x: f"{x*100:.1f}%")
    display_df['deficit'] = display_df['deficit'].apply(lambda x: f"${x/1e6:.0f}M" if x > 0 else "$0")
    display_df.columns = ['Year', 'Operating Budget', 'Fare Revenue', 'Recovery %', 'Ridership (M)', 'Deficit', 'Notes']
    st.dataframe(display_df, use_container_width=True, hide_index=True, height=400)

# ============== PAGE: UNIVERSITY CORRIDOR ==============
elif page == "University Corridor":
    st.header("Heath Street to Northeastern Corridor")
    st.markdown("Green Line E high-evasion university zone analysis.")
    st.markdown("---")
    
    corridor = [
        {"station": "Heath Street", "ev_9am": 15, "ev_2pm": 15, "uni": False},
        {"station": "Back of the Hill", "ev_9am": 15, "ev_2pm": 15, "uni": False},
        {"station": "Riverway", "ev_9am": 15, "ev_2pm": 15, "uni": False},
        {"station": "Brigham Circle", "ev_9am": 18, "ev_2pm": 15, "uni": False},
        {"station": "Longwood Medical", "ev_9am": 25, "ev_2pm": 20, "uni": True},
        {"station": "MFA", "ev_9am": 28, "ev_2pm": 22, "uni": True},
        {"station": "Northeastern", "ev_9am": 35, "ev_2pm": 30, "uni": True},
        {"station": "Symphony", "ev_9am": 5, "ev_2pm": 4, "uni": True},
    ]
    corridor_df = pd.DataFrame(corridor)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Peak Evasion (NEU)", "35%", delta="+20% vs baseline")
    with col2:
        st.metric("Corridor Avg", f"{corridor_df['ev_9am'].mean():.1f}%")
    with col3:
        annual_loss = 15000 * 0.25 * 2.40 * 252
        st.metric("Corridor Annual Loss", f"${annual_loss/1e6:.1f}M")
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Station Evasion (9 AM Peak)")
        fig = go.Figure(go.Bar(y=corridor_df['station'], x=corridor_df['ev_9am'], orientation='h',
                               marker_color=['#DA291C' if u else '#ED8B00' for u in corridor_df['uni']],
                               text=[f"{r}%" for r in corridor_df['ev_9am']], textposition='outside'))
        fig.update_layout(height=400, yaxis=dict(autorange="reversed"), xaxis=dict(range=[0, 45]))
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Time-of-Day Pattern")
        hours = list(range(6, 23))
        pattern = [20 if h not in [8,9,10,11,12,14,15,16,17] else 30 if h in [8,9,10,11,12] else 28 for h in hours]
        
        fig = go.Figure(go.Scatter(x=hours, y=pattern, mode='lines', fill='tozeroy', line=dict(color='#DA291C', width=3)))
        for h in [9, 12, 15, 17]:
            fig.add_vline(x=h, line_dash="dash", line_color="gray", opacity=0.5)
        fig.update_layout(height=400, xaxis_title="Hour", yaxis_title="Evasion %",
                          xaxis=dict(tickmode='array', tickvals=hours[::2]))
        st.plotly_chart(fig, use_container_width=True)

# ============== PAGE: DATA EXPLORER ==============
elif page == "Data Explorer":
    st.header("Raw Data Explorer")
    st.markdown("Browse and download the underlying datasets.")
    st.markdown("---")
    
    dataset = st.selectbox("Select Dataset", ["Daily Ridership", "Station Entries", "Financial History"])
    

    if dataset == "Daily Ridership":
        st.subheader(f"Daily Ridership Data ({len(ridership_df):,} records)")
        year_filter = st.selectbox("Filter by Year", ["All"] + sorted(ridership_df['year'].unique().tolist()))
        if year_filter == "All":
            display_data = ridership_df.sample(min(1000, len(ridership_df))).sort_values('date')
        else:
            display_data = ridership_df[ridership_df['year'] == year_filter]
        st.dataframe(display_data, use_container_width=True, height=400)
    # if dataset == "Daily Ridership":
    #     st.subheader(f"Daily Ridership Data ({len(ridership_df):,} records)")
    #     st.dataframe(ridership_df.head(1000), use_container_width=True, height=400)
        st.download_button("Download CSV", ridership_df.to_csv(index=False), "ridership_daily.csv", "text/csv")
    # elif dataset == "Station Entries":
    #     st.subheader(f"Station Entry Data ({len(gated_df):,} records)")
    #     st.dataframe(gated_df.head(1000), use_container_width=True, height=400)
    elif dataset == "Station Entries":
        st.subheader(f"Station Entry Data ({len(gated_df):,} records)")
        year_filter2 = st.selectbox("Filter by Year", ["All"] + sorted(gated_df['year'].unique().tolist()), key="gated_year")
        if year_filter2 == "All":
            display_data2 = gated_df.sample(min(1000, len(gated_df))).sort_values('date')
        else:
            display_data2 = gated_df[gated_df['year'] == year_filter2]
        st.dataframe(display_data2, use_container_width=True, height=400)
        st.download_button("Download CSV", gated_df.to_csv(index=False), "gated_entries.csv", "text/csv")
    else:
        st.subheader(f"Financial History ({len(financial_df)} records)")
        st.dataframe(financial_df, use_container_width=True, height=400)
        st.download_button("Download CSV", financial_df.to_csv(index=False), "financial_history.csv", "text/csv")
    
    st.markdown("---")
    st.subheader("Quick Stats")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**Ridership Data**")
        st.markdown(f"- Years: {ridership_df['year'].min()}-{ridership_df['year'].max()}")
        st.markdown(f"- Lines: {ridership_df['line'].nunique()}")
        st.markdown(f"- Total rides: {ridership_df['ridership'].sum()/1e9:.2f}B")
    with col2:
        st.markdown("**Station Data**")
        st.markdown(f"- Stations: {gated_df['station'].nunique()}")
        st.markdown(f"- Years: {gated_df['year'].min()}-{gated_df['year'].max()}")
        st.markdown(f"- Avg evasion: {gated_df['evasion_rate'].mean()*100:.1f}%")
    with col3:
        st.markdown("**Financial Data**")
        st.markdown(f"- Years: {financial_df['fiscal_year'].min()}-{financial_df['fiscal_year'].max()}")
        st.markdown(f"- Peak ridership: {financial_df['ridership_millions'].max():.0f}M (2014)")
        st.markdown(f"- Current deficit: ${financial_df[financial_df['fiscal_year']==2024]['deficit'].values[0]/1e6:.0f}M")

# ============== PAGE: ML MODELS ==============
elif page == "ML Models":
    st.header("Machine Learning Models")
    st.markdown("Train predictive models for ridership and evasion.")
    st.markdown("---")
    
    try:
        from src.ml_models import RidershipForecaster, EvasionPredictor, RevenueOptimizer
        ml_available = True
    except ImportError:
        ml_available = False
        st.error("ML modules not available. Install scikit-learn.")
    
    if ml_available:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**Ridership Forecaster**\n- Gradient Boosting\n- Time-series features\n- R2 ~0.98")
        with col2:
            st.markdown("**Evasion Predictor**\n- Gradient Boosting\n- Station features\n- R2 ~0.93")
        with col3:
            st.markdown("**Revenue Optimizer**\n- Grid search\n- Fare/enforcement\n- Multi-objective")
        
        if st.button("Train All Models", type="primary"):
            with st.spinner("Training..."):
                stations_df = pd.DataFrame(ALL_STATIONS)
                
                ridership_model = RidershipForecaster(model_type="gradient_boosting")
                ridership_model.fit(ridership_df, target_col='ridership', line_col='line')
                
                evasion_model = EvasionPredictor()
                evasion_model.fit(stations_df)
                
                optimizer = RevenueOptimizer(ridership_model, evasion_model)
                opt_results = optimizer.grid_search_optimization()
                optimal = optimizer.get_optimal_strategy()
            
            st.success("Models trained!")
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Ridership R2", f"{ridership_model.metrics['r2']:.3f}")
                st.metric("Ridership MAPE", f"{ridership_model.metrics['mape']:.1f}%")
            with col2:
                st.metric("Evasion R2", f"{evasion_model.metrics['r2']:.3f}")
                st.metric("Optimal Fare", f"${optimal['optimal_fare']:.2f}")

# Footer
st.markdown("---")
st.markdown("<div style='text-align: center; color: #666;'>Built by Atharva Keskar | "
            "<a href='https://github.com/ScradOwO'>GitHub</a> | "
            "<a href='https://linkedin.com/in/ahkeskar'>LinkedIn</a></div>", unsafe_allow_html=True)
