"""
MBTA Revenue Model Visualizations
Comprehensive charts and graphs for analysis
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from datetime import datetime
import os

# Set style
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

# Create output directory
os.makedirs("outputs/figures", exist_ok=True)

# MBTA line colors
LINE_COLORS = {
    "Red": "#DA291C",
    "Orange": "#ED8B00", 
    "Blue": "#003DA5",
    "Green-B": "#00843D",
    "Green-C": "#00843D",
    "Green-D": "#00843D",
    "Green-E": "#00843D",
    "Green": "#00843D",
}


def plot_evasion_by_line(model_results: dict, save_path: str = "outputs/figures/evasion_by_line.png"):
    """
    Bar chart showing fare evasion rates by transit line.
    
    Args:
        model_results: Output from MBTARevenueModel.calculate_daily_revenue_loss()
        save_path: Path to save figure
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    
    lines = []
    rates = []
    colors = []
    
    for line, data in model_results["by_line"].items():
        lines.append(line)
        rates.append(data["evasion_rate"] * 100)
        colors.append(LINE_COLORS.get(line, "#666666"))
    
    # Sort by evasion rate
    sorted_idx = np.argsort(rates)[::-1]
    lines = [lines[i] for i in sorted_idx]
    rates = [rates[i] for i in sorted_idx]
    colors = [colors[i] for i in sorted_idx]
    
    bars = ax.barh(lines, rates, color=colors, edgecolor='white', linewidth=1.5)
    
    # Add value labels
    for bar, rate in zip(bars, rates):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2, 
                f'{rate:.1f}%', va='center', fontsize=11, fontweight='bold')
    
    ax.set_xlabel('Estimated Fare Evasion Rate (%)', fontsize=12)
    ax.set_title('MBTA Fare Evasion Rate by Line\n(Green Line surface stops show highest evasion)', 
                 fontsize=14, fontweight='bold')
    ax.set_xlim(0, max(rates) * 1.2)
    
    # Add annotation
    ax.annotate('Ungated surface stops', xy=(18, 3.5), fontsize=10, 
                color='#00843D', style='italic')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_daily_revenue_loss(model_results: dict, save_path: str = "outputs/figures/daily_revenue_loss.png"):
    """
    Stacked bar chart showing daily revenue loss by line.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    
    lines = list(model_results["by_line"].keys())
    losses = [model_results["by_line"][l]["daily_revenue_loss"] for l in lines]
    colors = [LINE_COLORS.get(l, "#666666") for l in lines]
    
    # Sort by loss
    sorted_idx = np.argsort(losses)[::-1]
    lines = [lines[i] for i in sorted_idx]
    losses = [losses[i] for i in sorted_idx]
    colors = [colors[i] for i in sorted_idx]
    
    bars = ax.bar(lines, losses, color=colors, edgecolor='white', linewidth=1.5)
    
    # Add value labels
    for bar, loss in zip(bars, losses):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 200, 
                f'${loss:,.0f}', ha='center', fontsize=10, fontweight='bold')
    
    ax.set_ylabel('Daily Revenue Loss ($)', fontsize=12)
    ax.set_xlabel('Transit Line', fontsize=12)
    ax.set_title(f'Estimated Daily Revenue Loss from Fare Evasion\nTotal: ${model_results["total_daily_loss"]:,.0f}/day', 
                 fontsize=14, fontweight='bold')
    
    # Format y-axis as currency
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_scenario_comparison(scenarios: list, save_path: str = "outputs/figures/scenario_comparison.png"):
    """
    Bar chart comparing different intervention scenarios.
    
    Args:
        scenarios: List of scenario result dicts
    """
    fig, ax = plt.subplots(figsize=(12, 6))
    
    names = []
    improvements = []
    colors = []
    
    color_map = {
        "baseline": "#CCCCCC",
        "gate_all": "#00843D",
        "increase_enforcement": "#003DA5",
        "fare_increase": "#ED8B00",
        "dynamic_pricing": "#DA291C",
    }
    
    for scenario in scenarios:
        name = scenario.get("scenario", "Unknown")
        names.append(name.replace("_", " ").title())
        
        if "annual_improvement" in scenario:
            improvements.append(scenario["annual_improvement"] / 1e6)
        elif "annual_revenue_change" in scenario:
            improvements.append(scenario["annual_revenue_change"] / 1e6)
        else:
            improvements.append(0)
        
        colors.append(color_map.get(name, "#666666"))
    
    bars = ax.bar(names, improvements, color=colors, edgecolor='white', linewidth=1.5)
    
    # Add value labels
    for bar, imp in zip(bars, improvements):
        label = f'+${imp:.1f}M' if imp >= 0 else f'-${abs(imp):.1f}M'
        color = 'green' if imp >= 0 else 'red'
        y_pos = bar.get_height() + 0.3 if imp >= 0 else bar.get_height() - 0.8
        ax.text(bar.get_x() + bar.get_width()/2, y_pos, label, 
                ha='center', fontsize=11, fontweight='bold', color=color)
    
    ax.axhline(y=0, color='black', linewidth=0.5)
    ax.set_ylabel('Annual Revenue Impact ($ Millions)', fontsize=12)
    ax.set_title('Scenario Analysis: Potential Revenue Impact\nof Different Interventions', 
                 fontsize=14, fontweight='bold')
    
    plt.xticks(rotation=15, ha='right')
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_deficit_projection(projection_df: pd.DataFrame, save_path: str = "outputs/figures/deficit_projection.png"):
    """
    Line chart showing deficit projection over time.
    """
    fig, ax = plt.subplots(figsize=(12, 6))
    
    years = projection_df["year"]
    deficit = projection_df["deficit_millions"]
    
    ax.fill_between(years, deficit, alpha=0.3, color='#DA291C')
    ax.plot(years, deficit, marker='o', linewidth=2.5, markersize=8, color='#DA291C')
    
    # Add value labels
    for x, y in zip(years, deficit):
        ax.annotate(f'${y:.0f}M', (x, y), textcoords="offset points", 
                    xytext=(0, 10), ha='center', fontsize=10, fontweight='bold')
    
    ax.set_xlabel('Fiscal Year', fontsize=12)
    ax.set_ylabel('Projected Deficit ($ Millions)', fontsize=12)
    ax.set_title('MBTA Deficit Projection (2024-2029)\nWithout Intervention', 
                 fontsize=14, fontweight='bold')
    
    ax.set_ylim(0, max(deficit) * 1.2)
    
    # Add danger zone
    ax.axhspan(700, max(deficit) * 1.2, alpha=0.1, color='red')
    ax.text(2029, 750, 'Critical deficit zone', fontsize=10, color='red', style='italic')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_station_heatmap(gated_entries_df: pd.DataFrame, line: str = "Green-E", 
                         save_path: str = "outputs/figures/station_heatmap.png"):
    """
    Heatmap showing evasion rates by station and time.
    """
    # Filter to specific line
    line_data = gated_entries_df[gated_entries_df["line"] == line].copy()
    
    if line_data.empty:
        print(f"No data for line {line}")
        return
    
    # Aggregate by station
    station_stats = line_data.groupby("station").agg({
        "gated_entries": "mean",
        "estimated_evaded": "mean",
        "evasion_rate": "mean",
        "station_type": "first",
        "near_university": "first",
    }).reset_index()
    
    # Sort by evasion rate
    station_stats = station_stats.sort_values("evasion_rate", ascending=False)
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Create color based on evasion rate
    colors = ['#DA291C' if r > 0.20 else '#ED8B00' if r > 0.10 else '#00843D' 
              for r in station_stats["evasion_rate"]]
    
    bars = ax.barh(station_stats["station"], station_stats["evasion_rate"] * 100, 
                   color=colors, edgecolor='white')
    
    # Add markers for university proximity
    for i, (_, row) in enumerate(station_stats.iterrows()):
        if row["near_university"]:
            ax.scatter(row["evasion_rate"] * 100 + 1, i, marker='*', 
                       s=150, color='gold', zorder=5)
    
    ax.set_xlabel('Estimated Evasion Rate (%)', fontsize=12)
    ax.set_title(f'{line} Line: Evasion Rate by Station\n(★ = Near University)', 
                 fontsize=14, fontweight='bold')
    
    # Legend
    high_patch = mpatches.Patch(color='#DA291C', label='High (>20%)')
    med_patch = mpatches.Patch(color='#ED8B00', label='Medium (10-20%)')
    low_patch = mpatches.Patch(color='#00843D', label='Low (<10%)')
    ax.legend(handles=[high_patch, med_patch, low_patch], loc='lower right')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_ridership_trends(ridership_df: pd.DataFrame, save_path: str = "outputs/figures/ridership_trends.png"):
    """
    Multi-line chart showing ridership trends over time.
    """
    fig, ax = plt.subplots(figsize=(14, 7))
    
    # Aggregate by month and line
    ridership_df["date"] = pd.to_datetime(ridership_df["date"])
    ridership_df["month"] = ridership_df["date"].dt.to_period("M")
    
    monthly = ridership_df.groupby(["month", "line"])["ridership"].mean().reset_index()
    monthly["month"] = monthly["month"].dt.to_timestamp()
    
    for line in monthly["line"].unique():
        line_data = monthly[monthly["line"] == line]
        color = LINE_COLORS.get(line, "#666666")
        ax.plot(line_data["month"], line_data["ridership"], 
                label=line, color=color, linewidth=2, marker='o', markersize=4)
    
    ax.set_xlabel('Month', fontsize=12)
    ax.set_ylabel('Average Daily Ridership', fontsize=12)
    ax.set_title('MBTA Ridership Trends by Line\n(Synthetic Data Based on Historical Patterns)', 
                 fontsize=14, fontweight='bold')
    
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x/1000:.0f}K'))
    
    # Add annotations for key events
    ax.axvline(x=pd.Timestamp('2025-09-01'), color='gray', linestyle='--', alpha=0.5)
    ax.text(pd.Timestamp('2025-09-01'), ax.get_ylim()[1] * 0.95, 'Fall Semester\nStart', 
            fontsize=9, ha='center')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_financial_history(financial_df: pd.DataFrame, save_path: str = "outputs/figures/financial_history.png"):
    """
    Dual-axis chart showing fare recovery ratio, ridership, and deficit over time.
    Extended to show full 2000-2025 history.
    """
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    years = financial_df["fiscal_year"]
    
    # ===== TOP LEFT: Fare Recovery Ratio =====
    ax1 = axes[0, 0]
    ax1.fill_between(years, financial_df["fare_recovery_ratio"] * 100, alpha=0.3, color='#003DA5')
    ax1.plot(years, financial_df["fare_recovery_ratio"] * 100, color='#003DA5', linewidth=2.5, marker='o', markersize=4)
    ax1.axhline(y=35, color='green', linestyle='--', alpha=0.7, label='Healthy threshold (35%)')
    ax1.axvspan(2020, 2022, alpha=0.2, color='red', label='COVID-19')
    ax1.set_xlabel('Fiscal Year', fontsize=11)
    ax1.set_ylabel('Fare Recovery Ratio (%)', fontsize=11)
    ax1.set_title('Fare Recovery Ratio (2000-2025)\nShare of Operating Costs Covered by Fares', fontsize=12, fontweight='bold')
    ax1.legend(loc='upper right', fontsize=9)
    ax1.set_ylim(0, 45)
    ax1.grid(True, alpha=0.3)
    
    # ===== TOP RIGHT: Annual Ridership =====
    ax2 = axes[0, 1]
    if 'ridership_millions' in financial_df.columns:
        ax2.fill_between(years, financial_df["ridership_millions"], alpha=0.3, color='#00843D')
        ax2.plot(years, financial_df["ridership_millions"], color='#00843D', linewidth=2.5, marker='o', markersize=4)
        ax2.axvspan(2020, 2022, alpha=0.2, color='red')
        
        # Annotate key events
        ax2.annotate('Peak\n(2014)', xy=(2014, 410), xytext=(2010, 420),
                     arrowprops=dict(arrowstyle='->', color='gray'), fontsize=9)
        ax2.annotate('COVID\nLow', xy=(2021, 78), xytext=(2017, 100),
                     arrowprops=dict(arrowstyle='->', color='red'), fontsize=9)
        
    ax2.set_xlabel('Fiscal Year', fontsize=11)
    ax2.set_ylabel('Annual Ridership (Millions)', fontsize=11)
    ax2.set_title('MBTA Annual Ridership (2000-2025)\nTotal Unlinked Passenger Trips', fontsize=12, fontweight='bold')
    ax2.grid(True, alpha=0.3)
    
    # ===== BOTTOM LEFT: Operating Budget vs Fare Revenue =====
    ax3 = axes[1, 0]
    ax3.plot(years, financial_df["operating_budget"] / 1e9, color='#DA291C', linewidth=2.5, 
             marker='s', markersize=4, label='Operating Budget')
    ax3.plot(years, financial_df["fare_revenue"] / 1e9, color='#00843D', linewidth=2.5, 
             marker='o', markersize=4, label='Fare Revenue')
    ax3.fill_between(years, financial_df["operating_budget"] / 1e9, financial_df["fare_revenue"] / 1e9,
                     alpha=0.2, color='#DA291C', label='Gap')
    ax3.axvspan(2020, 2022, alpha=0.2, color='red')
    ax3.set_xlabel('Fiscal Year', fontsize=11)
    ax3.set_ylabel('$ Billions', fontsize=11)
    ax3.set_title('Operating Budget vs Fare Revenue (2000-2025)\nThe Growing Gap', fontsize=12, fontweight='bold')
    ax3.legend(loc='upper left', fontsize=9)
    ax3.grid(True, alpha=0.3)
    
    # ===== BOTTOM RIGHT: Deficit =====
    ax4 = axes[1, 1]
    colors = ['#DA291C' if d > 200e6 else '#ED8B00' if d > 0 else '#00843D' 
              for d in financial_df["deficit"]]
    ax4.bar(years, financial_df["deficit"] / 1e6, color=colors, alpha=0.8, edgecolor='white')
    ax4.axhline(y=0, color='black', linewidth=0.5)
    ax4.axvspan(2020, 2022, alpha=0.2, color='red')
    
    # Highlight critical years
    ax4.axhline(y=400, color='red', linestyle='--', alpha=0.5, label='Critical threshold')
    
    ax4.set_xlabel('Fiscal Year', fontsize=11)
    ax4.set_ylabel('Deficit ($ Millions)', fontsize=11)
    ax4.set_title('Annual Operating Deficit (2000-2025)\nRed = Crisis Level (>$400M)', fontsize=12, fontweight='bold')
    ax4.legend(loc='upper left', fontsize=9)
    ax4.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_long_term_trends(financial_df: pd.DataFrame, save_path: str = "outputs/figures/long_term_trends.png"):
    """
    Create a comprehensive long-term trend analysis chart.
    """
    fig, ax = plt.subplots(figsize=(16, 8))
    
    years = financial_df["fiscal_year"]
    
    # Normalize all metrics to 2000 baseline = 100
    base_year = financial_df[financial_df['fiscal_year'] == 2000].iloc[0]
    
    budget_indexed = (financial_df["operating_budget"] / base_year["operating_budget"]) * 100
    fare_indexed = (financial_df["fare_revenue"] / base_year["fare_revenue"]) * 100
    if 'ridership_millions' in financial_df.columns:
        ridership_indexed = (financial_df["ridership_millions"] / base_year["ridership_millions"]) * 100
    
    ax.plot(years, budget_indexed, color='#DA291C', linewidth=3, marker='s', markersize=5, label='Operating Budget')
    ax.plot(years, fare_indexed, color='#00843D', linewidth=3, marker='o', markersize=5, label='Fare Revenue')
    if 'ridership_millions' in financial_df.columns:
        ax.plot(years, ridership_indexed, color='#003DA5', linewidth=3, marker='^', markersize=5, label='Ridership')
    
    # Reference line at 100
    ax.axhline(y=100, color='gray', linestyle='--', alpha=0.5, label='2000 Baseline')
    
    # COVID shading
    ax.axvspan(2020, 2022, alpha=0.15, color='red')
    ax.text(2021, 50, 'COVID-19', fontsize=10, ha='center', color='red', style='italic')
    
    # Key events
    events = [
        (2000, "Forward\nFunding"),
        (2007, "Fare\nIncrease"),
        (2010, "Sales Tax\nIncrease"),
        (2012, "Major\nFare Hike"),
        (2015, "Winter\nCrisis"),
    ]
    for year, label in events:
        ax.axvline(x=year, color='gray', linestyle=':', alpha=0.5)
        ax.text(year, ax.get_ylim()[1] * 0.95, label, fontsize=8, ha='center', rotation=0)
    
    ax.set_xlabel('Fiscal Year', fontsize=12)
    ax.set_ylabel('Index (2000 = 100)', fontsize=12)
    ax.set_title('MBTA Long-Term Trends: 25 Years of Change (2000-2025)\nAll Metrics Indexed to FY2000 Baseline', 
                 fontsize=14, fontweight='bold')
    ax.legend(loc='upper left', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0, max(budget_indexed) * 1.1)
    
    # Add annotation for key insight
    ax.annotate('Operating costs grew 4x\nwhile fares grew 2.4x', 
                xy=(2024, budget_indexed.iloc[-1]), 
                xytext=(2018, budget_indexed.iloc[-1] + 50),
                arrowprops=dict(arrowstyle='->', color='#DA291C'),
                fontsize=10, color='#DA291C', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_gated_vs_ungated_comparison(save_path: str = "outputs/figures/gated_vs_ungated.png"):
    """
    Comparison chart showing gated vs ungated station statistics.
    """
    from station_metadata import ALL_STATIONS, BASELINE_EVASION_RATES
    
    gated = [s for s in ALL_STATIONS if s["type"] == "gated"]
    ungated = [s for s in ALL_STATIONS if s["type"] == "ungated"]
    ungated_uni = [s for s in ungated if s.get("near_university")]
    ungated_other = [s for s in ungated if not s.get("near_university")]
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Station count
    categories = ['Gated\nStations', 'Ungated\n(Other)', 'Ungated\n(Near Univ.)']
    counts = [len(gated), len(ungated_other), len(ungated_uni)]
    colors = ['#003DA5', '#ED8B00', '#DA291C']
    
    axes[0].bar(categories, counts, color=colors, edgecolor='white', linewidth=1.5)
    for i, (cat, count) in enumerate(zip(categories, counts)):
        axes[0].text(i, count + 1, str(count), ha='center', fontsize=12, fontweight='bold')
    
    axes[0].set_ylabel('Number of Stations', fontsize=12)
    axes[0].set_title('MBTA Stations by Type', fontsize=14, fontweight='bold')
    
    # Right: Evasion rates
    evasion_categories = ['Gated', 'Ungated\n(Regular)', 'Ungated\n(University)', 'Ungated\n(Univ. Peak)']
    evasion_rates = [
        BASELINE_EVASION_RATES["gated"] * 100,
        BASELINE_EVASION_RATES["ungated_regular"] * 100,
        BASELINE_EVASION_RATES["ungated_university"] * 100,
        BASELINE_EVASION_RATES["ungated_university_peak"] * 100,
    ]
    colors = ['#003DA5', '#ED8B00', '#DA291C', '#8B0000']
    
    bars = axes[1].bar(evasion_categories, evasion_rates, color=colors, edgecolor='white', linewidth=1.5)
    for bar, rate in zip(bars, evasion_rates):
        axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, 
                     f'{rate:.0f}%', ha='center', fontsize=12, fontweight='bold')
    
    axes[1].set_ylabel('Estimated Evasion Rate (%)', fontsize=12)
    axes[1].set_title('Fare Evasion by Station Type', fontsize=14, fontweight='bold')
    axes[1].set_ylim(0, 45)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_green_line_map(save_path: str = "outputs/figures/green_line_map.png"):
    """
    Schematic map of Green Line showing gated vs ungated stops.
    """
    fig, ax = plt.subplots(figsize=(16, 10))
    
    # Simplified schematic positions for Green Line branches
    # Format: (x, y, name, is_gated, near_university)
    
    branches = {
        "E": [
            (0, 5, "Heath Street", False, False),
            (1, 5, "Back of the Hill", False, False),
            (2, 5, "Riverway", False, False),
            (3, 5, "Brigham Circle", False, False),
            (4, 5, "Longwood Med.", False, True),
            (5, 5, "MFA", False, True),
            (6, 5, "Northeastern", False, True),
            (7, 5, "Symphony", False, True),
            (8, 5, "Prudential", True, False),
            (9, 5, "Copley", True, False),
        ],
        "D": [
            (0, 3, "Riverside", False, False),
            (2, 3, "Newton Ctr", False, False),
            (4, 3, "Reservoir", False, False),
            (6, 3, "Fenway", False, True),
            (8, 3, "Kenmore", True, True),
        ],
        "C": [
            (0, 1, "Cleveland Cir.", False, False),
            (2, 1, "Coolidge Corner", False, False),
            (4, 1, "St. Mary's", False, False),
            (6, 1, "Hawes St", False, False),
            (8, 1, "Kenmore", True, True),
        ],
        "B": [
            (0, -1, "Boston College", False, True),
            (2, -1, "BU West", False, True),
            (4, -1, "BU Central", False, True),
            (6, -1, "BU East", False, True),
            (8, -1, "Kenmore", True, True),
        ],
    }
    
    # Central stations (shared)
    central = [
        (9, 2, "Copley", True, False),
        (10, 2, "Boylston", True, False),
        (11, 2, "Park Street", True, False),
        (12, 2, "Gov't Center", True, False),
        (13, 2, "North Station", True, False),
    ]
    
    # Plot branches
    branch_colors = {"E": "#00843D", "D": "#00843D", "C": "#00843D", "B": "#00843D"}
    
    for branch, stops in branches.items():
        xs = [s[0] for s in stops]
        ys = [s[1] for s in stops]
        ax.plot(xs, ys, color=branch_colors[branch], linewidth=4, alpha=0.6, zorder=1)
        
        for x, y, name, is_gated, near_uni in stops:
            color = '#003DA5' if is_gated else '#DA291C'
            marker = 's' if is_gated else 'o'
            size = 150 if is_gated else 120
            
            ax.scatter(x, y, c=color, s=size, marker=marker, zorder=2, edgecolors='white', linewidth=1.5)
            
            # Add star for university
            if near_uni and not is_gated:
                ax.scatter(x, y + 0.3, marker='*', s=100, c='gold', zorder=3)
            
            # Label
            ax.text(x, y - 0.5, name, ha='center', fontsize=8, rotation=45)
        
        # Branch label
        ax.text(stops[0][0] - 0.5, stops[0][1], f"Branch {branch}", fontsize=10, fontweight='bold', 
                color=branch_colors[branch])
    
    # Plot central line
    xs = [s[0] for s in central]
    ys = [s[1] for s in central]
    ax.plot(xs, ys, color='#00843D', linewidth=4, alpha=0.6, zorder=1)
    
    for x, y, name, is_gated, near_uni in central:
        ax.scatter(x, y, c='#003DA5', s=150, marker='s', zorder=2, edgecolors='white', linewidth=1.5)
        ax.text(x, y - 0.5, name, ha='center', fontsize=8, rotation=45)
    
    # Legend
    gated_patch = plt.Line2D([0], [0], marker='s', color='w', markerfacecolor='#003DA5', 
                              markersize=10, label='Gated (Low Evasion)')
    ungated_patch = plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='#DA291C', 
                                markersize=10, label='Ungated (High Evasion)')
    uni_patch = plt.Line2D([0], [0], marker='*', color='w', markerfacecolor='gold', 
                            markersize=12, label='Near University')
    ax.legend(handles=[gated_patch, ungated_patch, uni_patch], loc='upper right', fontsize=10)
    
    ax.set_xlim(-2, 15)
    ax.set_ylim(-3, 7)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Green Line Schematic: Gated vs Ungated Stations\n(Red = High Evasion Risk, ★ = Near University)', 
                 fontsize=14, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def plot_university_corridor_focus(save_path: str = "outputs/figures/university_corridor.png"):
    """
    Focused analysis of the Heath St → Northeastern corridor.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # E-line corridor stations
    corridor_stations = [
        ("Heath Street", 0.15, False),
        ("Back of the Hill", 0.15, False),
        ("Riverway", 0.15, False),
        ("Brigham Circle", 0.18, False),
        ("Longwood Med.", 0.25, True),
        ("MFA", 0.28, True),
        ("Northeastern", 0.35, True),
        ("Symphony", 0.05, True),
    ]
    
    names = [s[0] for s in corridor_stations]
    rates = [s[1] * 100 for s in corridor_stations]
    is_uni = [s[2] for s in corridor_stations]
    colors = ['#DA291C' if u else '#ED8B00' for u in is_uni]
    
    # Left: Evasion rates along corridor
    bars = axes[0].barh(names, rates, color=colors, edgecolor='white')
    
    for bar, rate, uni in zip(bars, rates, is_uni):
        label = f'{rate:.0f}%'
        if uni:
            label += ' ★'
        axes[0].text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2, 
                     label, va='center', fontsize=10, fontweight='bold')
    
    axes[0].set_xlabel('Evasion Rate (%)', fontsize=12)
    axes[0].set_title('Heath St → Symphony Corridor\nEvasion Rates (★ = University Area)', 
                      fontsize=12, fontweight='bold')
    axes[0].set_xlim(0, 45)
    
    # Right: Time of day pattern (hypothetical)
    hours = list(range(6, 23))
    base_evasion = 0.20
    
    # Higher during class change times
    evasion_by_hour = []
    for h in hours:
        if h in [8, 9, 10, 11, 12, 14, 15, 16, 17]:
            evasion_by_hour.append(base_evasion * 1.5)  # 50% higher during class times
        elif h in [18, 19, 20]:
            evasion_by_hour.append(base_evasion * 1.2)  # Slightly higher evening
        else:
            evasion_by_hour.append(base_evasion)
    
    axes[1].fill_between(hours, [e * 100 for e in evasion_by_hour], alpha=0.3, color='#DA291C')
    axes[1].plot(hours, [e * 100 for e in evasion_by_hour], color='#DA291C', linewidth=2.5)
    
    # Highlight class change times
    for h in [9, 12, 15, 17]:
        axes[1].axvline(x=h, color='gray', linestyle='--', alpha=0.3)
    
    axes[1].set_xlabel('Hour of Day', fontsize=12)
    axes[1].set_ylabel('Evasion Rate (%)', fontsize=12)
    axes[1].set_title('Estimated Evasion Pattern by Time\n(Near University Stations)', 
                      fontsize=12, fontweight='bold')
    axes[1].set_xticks(hours[::2])
    axes[1].set_xticklabels([f'{h}:00' for h in hours[::2]], rotation=45)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")


def generate_all_visualizations():
    """Generate all visualizations for the analysis."""
    print("Generating visualizations...")
    print("=" * 50)
    
    # Import model and data
    from revenue_model import MBTARevenueModel
    from data_loader import MBTADataLoader
    
    model = MBTARevenueModel()
    loader = MBTADataLoader()
    
    # Generate data if not exists
    try:
        ridership_df = loader.load_from_csv("ridership_daily.csv")
        gated_df = loader.load_from_csv("gated_entries_daily.csv")
        financial_df = loader.load_from_csv("financial_history.csv")
    except:
        print("Generating synthetic data first...")
        ridership_df, gated_df, financial_df = loader.generate_synthetic_ridership(365), \
                                                loader.generate_synthetic_gated_entries(365), \
                                                loader.load_financial_data()
    
    # Get model results
    loss_results = model.calculate_daily_revenue_loss()
    
    # Generate scenarios
    scenarios = [
        model.run_scenario("baseline"),
        model.run_scenario("gate_all"),
        model.run_scenario("increase_enforcement", {"reduction_pct": 0.50}),
        model.run_scenario("fare_increase", {"increase_pct": 0.10}),
        model.run_scenario("dynamic_pricing"),
    ]
    
    # Generate all plots
    plot_evasion_by_line(loss_results)
    plot_daily_revenue_loss(loss_results)
    plot_scenario_comparison(scenarios)
    plot_deficit_projection(model.project_deficit(years=5))
    plot_gated_vs_ungated_comparison()
    plot_green_line_map()
    plot_university_corridor_focus()
    
    # These need the synthetic data
    try:
        plot_ridership_trends(ridership_df)
        plot_station_heatmap(gated_df, line="Green-E")
        plot_financial_history(financial_df)
        plot_long_term_trends(financial_df)
    except Exception as e:
        print(f"Skipping data-dependent plots: {e}")
    
    print("=" * 50)
    print("All visualizations generated!")


if __name__ == "__main__":
    generate_all_visualizations()
