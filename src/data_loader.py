"""
MBTA Data Loader
Fetches and processes data from MBTA open data sources
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import json
from typing import Optional, Dict, List
import os

# MBTA API endpoints
MBTA_API_BASE = "https://api-v3.mbta.com"
MBTA_PERFORMANCE_DATA = "https://mbta-massdot.opendata.arcgis.com"

class MBTADataLoader:
    """
    Loader for MBTA ridership, schedule, and performance data.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the data loader.
        
        Args:
            api_key: Optional MBTA API key for higher rate limits
        """
        self.api_key = api_key
        self.headers = {"x-api-key": api_key} if api_key else {}
        self.cache_dir = "data/cache"
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def get_routes(self) -> pd.DataFrame:
        """Fetch all MBTA routes."""
        url = f"{MBTA_API_BASE}/routes"
        params = {"filter[type]": "0,1"}  # Light rail and subway
        
        response = requests.get(url, headers=self.headers, params=params)
        data = response.json()
        
        routes = []
        for route in data.get("data", []):
            routes.append({
                "route_id": route["id"],
                "name": route["attributes"]["long_name"],
                "color": route["attributes"]["color"],
                "type": route["attributes"]["type"],
            })
        
        return pd.DataFrame(routes)
    
    def get_stops(self, route_id: Optional[str] = None) -> pd.DataFrame:
        """
        Fetch MBTA stops/stations.
        
        Args:
            route_id: Optional filter by route (e.g., "Green-E")
        """
        url = f"{MBTA_API_BASE}/stops"
        params = {"filter[route_type]": "0,1"}  # Light rail and subway
        
        if route_id:
            params["filter[route]"] = route_id
        
        response = requests.get(url, headers=self.headers, params=params)
        data = response.json()
        
        stops = []
        for stop in data.get("data", []):
            attrs = stop["attributes"]
            stops.append({
                "stop_id": stop["id"],
                "name": attrs["name"],
                "latitude": attrs["latitude"],
                "longitude": attrs["longitude"],
                "wheelchair_boarding": attrs.get("wheelchair_boarding"),
                "municipality": attrs.get("municipality"),
            })
        
        return pd.DataFrame(stops)
    
    def generate_synthetic_ridership(self, start_year: int = 2000, end_year: int = 2025) -> pd.DataFrame:
        """
        Generate synthetic ridership data based on MBTA historical patterns.
        Covers 2000-2025 with realistic trends including COVID impact.
        
        Args:
            start_year: Starting year for data generation
            end_year: Ending year for data generation
            
        Returns:
            DataFrame with daily ridership by line
        """
        np.random.seed(42)
        
        # Historical annual ridership trends (indexed to 2000 = 1.0)
        # Based on actual MBTA data: peaked 2014, crashed 2020-2021, partial recovery
        annual_multipliers = {
            2000: 1.00, 2001: 1.01, 2002: 1.01, 2003: 1.03, 2004: 1.06,
            2005: 1.09, 2006: 1.11, 2007: 1.14, 2008: 1.16, 2009: 1.12,
            2010: 1.13, 2011: 1.16, 2012: 1.19, 2013: 1.21, 2014: 1.22,
            2015: 1.18, 2016: 1.16, 2017: 1.16, 2018: 1.17, 2019: 1.16,
            2020: 0.58, 2021: 0.23, 2022: 0.46, 2023: 0.60, 2024: 0.73,
            2025: 0.79, 2026: 0.82, 2027: 0.85, 2028: 0.87, 2029: 0.89,
        }
        
        # Base daily ridership by line (2000 baseline)
        base_ridership = {
            "Red": 160000,
            "Orange": 120000,
            "Blue": 45000,
            "Green-B": 38000,
            "Green-C": 28000,
            "Green-D": 32000,
            "Green-E": 28000,
        }
        
        # Generate date range
        start_date = datetime(start_year, 1, 1)
        end_date = datetime(end_year, 12, 31)
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        records = []
        
        for date in dates:
            year = date.year
            day_of_week = date.dayofweek
            month = date.month
            
            # Annual trend multiplier
            year_mult = annual_multipliers.get(year, 0.85)
            
            # Day of week effect (weekends ~40% of weekday)
            dow_mult = 0.40 if day_of_week >= 5 else 1.0
            
            # Seasonal multiplier
            seasonal_mult = {
                1: 0.92, 2: 0.94, 3: 0.97, 4: 0.99, 5: 1.00,
                6: 0.85, 7: 0.80, 8: 0.82, 9: 1.05, 10: 1.02,
                11: 0.98, 12: 0.88,
            }[month]
            
            # Academic calendar (Green Line specific boost)
            is_academic = month in [9, 10, 11, 12, 1, 2, 3, 4, 5]
            
            for line, base in base_ridership.items():
                mult = year_mult * dow_mult * seasonal_mult
                
                # Green Line gets university boost during academic year
                if "Green" in line and is_academic:
                    mult *= 1.08
                
                # Add noise (5-10%)
                noise = np.random.normal(1.0, 0.07)
                ridership = int(base * mult * noise)
                
                records.append({
                    "date": date,
                    "line": line,
                    "ridership": max(0, ridership),
                    "day_of_week": day_of_week,
                    "month": month,
                    "year": year,
                    "is_weekend": day_of_week >= 5,
                    "is_academic": is_academic,
                })
        
        return pd.DataFrame(records)
    
    def generate_synthetic_gated_entries(self, start_year: int = 2015, end_year: int = 2025) -> pd.DataFrame:
        """
        Generate synthetic gated entry data by station.
        Includes differential between gated and ungated stations.
        Covers 2015-2025 by default for 10 years of historical analysis.
        
        Args:
            start_year: Starting year
            end_year: Ending year
            
        Returns:
            DataFrame with daily gated entries by station
        """
        from station_metadata import ALL_STATIONS, get_station_evasion_rate
        
        np.random.seed(42)
        
        # Get line ridership for the period
        line_ridership = self.generate_synthetic_ridership(start_year, end_year)
        
        # Distribute ridership to stations
        records = []
        
        for date in line_ridership["date"].unique():
            day_data = line_ridership[line_ridership["date"] == date]
            
            for _, row in day_data.iterrows():
                line = row["line"]
                line_total = row["ridership"]
                year = row["year"]
                
                # Get stations for this line
                line_stations = [s for s in ALL_STATIONS if s.get("line") == line]
                
                if not line_stations:
                    continue
                
                # Distribute ridership across stations
                n_stations = len(line_stations)
                weights = np.random.exponential(1, n_stations)
                weights = weights / weights.sum()
                
                for i, station in enumerate(line_stations):
                    true_ridership = int(line_total * weights[i])
                    
                    hour = 9  # Peak hour
                    evasion_rate = get_station_evasion_rate(station, hour)
                    
                    gated_entries = int(true_ridership * (1 - evasion_rate))
                    evaded_entries = true_ridership - gated_entries

                    # hour = 9  # Peak hour
                    base_evasion = get_station_evasion_rate(station, hour)

                    # Add year-over-year variation
                    year_factors = {
                        2015: 0.85, 2016: 0.88, 2017: 0.90, 2018: 0.93, 2019: 0.95,
                        2020: 0.60, 2021: 0.50, 2022: 0.75, 2023: 0.90, 2024: 1.0, 2025: 1.05
                    }
                    year_factor = year_factors.get(year, 1.0)
                    evasion_rate = base_evasion * year_factor * np.random.uniform(0.9, 1.1)  # Add noise
                    
                    records.append({
                        "date": date,
                        "station": station["station"],
                        "line": line,
                        "station_type": station["type"],
                        "near_university": station.get("near_university", False),
                        "gated_entries": gated_entries,
                        "estimated_true_ridership": true_ridership,
                        "estimated_evaded": evaded_entries,
                        "evasion_rate": evasion_rate,
                        "year": year,
                    })
        
        return pd.DataFrame(records)
    
    def load_financial_data(self) -> pd.DataFrame:
        """
        Load MBTA financial data from public reports.
        Extended historical data from 2000-2025.
        
        Sources:
        - National Transit Database
        - MBTA Budget Reports
        - Massachusetts Taxpayers Foundation reports
        - Transportation for Massachusetts analysis
        
        Returns:
            DataFrame with historical financial metrics
        """
        # Historical data compiled from multiple MBTA and state sources
        financial_data = [
            # Pre-Forward Funding era baseline
            {"fiscal_year": 2000, "operating_budget": 0.711e9, "fare_revenue": 250e6, "fare_recovery_ratio": 0.352, "ridership_millions": 335, "deficit": 0, "notes": "Forward Funding begins"},
            {"fiscal_year": 2001, "operating_budget": 0.780e9, "fare_revenue": 270e6, "fare_recovery_ratio": 0.346, "ridership_millions": 340, "deficit": 50e6, "notes": "Big Dig debt transfer"},
            {"fiscal_year": 2002, "operating_budget": 0.850e9, "fare_revenue": 285e6, "fare_recovery_ratio": 0.335, "ridership_millions": 338, "deficit": 80e6, "notes": "Post-9/11 decline"},
            {"fiscal_year": 2003, "operating_budget": 0.920e9, "fare_revenue": 300e6, "fare_recovery_ratio": 0.326, "ridership_millions": 345, "deficit": 100e6, "notes": ""},
            {"fiscal_year": 2004, "operating_budget": 0.980e9, "fare_revenue": 320e6, "fare_recovery_ratio": 0.327, "ridership_millions": 355, "deficit": 90e6, "notes": ""},
            {"fiscal_year": 2005, "operating_budget": 1.02e9, "fare_revenue": 340e6, "fare_recovery_ratio": 0.333, "ridership_millions": 365, "deficit": 85e6, "notes": ""},
            {"fiscal_year": 2006, "operating_budget": 1.08e9, "fare_revenue": 365e6, "fare_recovery_ratio": 0.338, "ridership_millions": 372, "deficit": 90e6, "notes": ""},
            {"fiscal_year": 2007, "operating_budget": 1.15e9, "fare_revenue": 400e6, "fare_recovery_ratio": 0.348, "ridership_millions": 382, "deficit": 95e6, "notes": "Fare increase"},
            {"fiscal_year": 2008, "operating_budget": 1.22e9, "fare_revenue": 430e6, "fare_recovery_ratio": 0.352, "ridership_millions": 390, "deficit": 100e6, "notes": "Peak pre-recession"},
            {"fiscal_year": 2009, "operating_budget": 1.30e9, "fare_revenue": 420e6, "fare_recovery_ratio": 0.323, "ridership_millions": 375, "deficit": 130e6, "notes": "Great Recession impact"},
            {"fiscal_year": 2010, "operating_budget": 1.35e9, "fare_revenue": 440e6, "fare_recovery_ratio": 0.326, "ridership_millions": 380, "deficit": 160e6, "notes": "Sales tax increase to 6.25%"},
            {"fiscal_year": 2011, "operating_budget": 1.40e9, "fare_revenue": 470e6, "fare_recovery_ratio": 0.336, "ridership_millions": 390, "deficit": 140e6, "notes": "Recovery begins"},
            {"fiscal_year": 2012, "operating_budget": 1.48e9, "fare_revenue": 510e6, "fare_recovery_ratio": 0.345, "ridership_millions": 398, "deficit": 120e6, "notes": "July fare increase"},
            {"fiscal_year": 2013, "operating_budget": 1.55e9, "fare_revenue": 560e6, "fare_recovery_ratio": 0.361, "ridership_millions": 405, "deficit": 160e6, "notes": "Fare hike to $2.50"},
            {"fiscal_year": 2014, "operating_budget": 1.62e9, "fare_revenue": 577e6, "fare_recovery_ratio": 0.356, "ridership_millions": 410, "deficit": 100e6, "notes": "Peak ridership year"},
            {"fiscal_year": 2015, "operating_budget": 1.70e9, "fare_revenue": 590e6, "fare_recovery_ratio": 0.347, "ridership_millions": 395, "deficit": 110e6, "notes": "Winter 2015 crisis"},
            {"fiscal_year": 2016, "operating_budget": 1.78e9, "fare_revenue": 615e6, "fare_recovery_ratio": 0.346, "ridership_millions": 390, "deficit": 95e6, "notes": "Fare increase"},
            {"fiscal_year": 2017, "operating_budget": 1.88e9, "fare_revenue": 640e6, "fare_recovery_ratio": 0.340, "ridership_millions": 388, "deficit": 80e6, "notes": ""},
            {"fiscal_year": 2018, "operating_budget": 2.04e9, "fare_revenue": 695e6, "fare_recovery_ratio": 0.341, "ridership_millions": 392, "deficit": 0, "notes": "Budget balanced"},
            {"fiscal_year": 2019, "operating_budget": 2.14e9, "fare_revenue": 710e6, "fare_recovery_ratio": 0.332, "ridership_millions": 389, "deficit": 0, "notes": "Fare increase"},
            {"fiscal_year": 2020, "operating_budget": 2.19e9, "fare_revenue": 420e6, "fare_recovery_ratio": 0.192, "ridership_millions": 195, "deficit": 200e6, "notes": "COVID-19 begins March"},
            {"fiscal_year": 2021, "operating_budget": 2.20e9, "fare_revenue": 180e6, "fare_recovery_ratio": 0.082, "ridership_millions": 78, "deficit": 400e6, "notes": "COVID low point"},
            {"fiscal_year": 2022, "operating_budget": 2.35e9, "fare_revenue": 340e6, "fare_recovery_ratio": 0.145, "ridership_millions": 155, "deficit": 450e6, "notes": "Federal relief funds"},
            {"fiscal_year": 2023, "operating_budget": 2.50e9, "fare_revenue": 450e6, "fare_recovery_ratio": 0.180, "ridership_millions": 200, "deficit": 500e6, "notes": "Recovery stalls"},
            {"fiscal_year": 2024, "operating_budget": 2.65e9, "fare_revenue": 557e6, "fare_recovery_ratio": 0.210, "ridership_millions": 245, "deficit": 516e6, "notes": "Fare Transformation"},
            {"fiscal_year": 2025, "operating_budget": 2.84e9, "fare_revenue": 590e6, "fare_recovery_ratio": 0.208, "ridership_millions": 265, "deficit": 583e6, "notes": "Projected"},
        ]
        
        return pd.DataFrame(financial_data)
    
    def get_fare_data(self) -> Dict:
        """
        Get current MBTA fare structure (as of 2024).
        
        Returns:
            Dict with fare prices
        """
        return {
            "subway_single": 2.40,
            "subway_charlie_card": 2.40,
            "subway_charlie_ticket": 2.40,
            "bus_single": 1.70,
            "bus_charlie_card": 1.70,
            "monthly_linkpass": 90.00,
            "weekly_linkpass": 22.50,
            "daily_linkpass": 11.00,
            "reduced_fare_subway": 1.10,
            "reduced_fare_bus": 0.85,
            "student_monthly": 30.00,
        }
    
    def save_to_csv(self, df: pd.DataFrame, filename: str):
        """Save DataFrame to CSV in data directory."""
        filepath = f"data/{filename}"
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_csv(filepath, index=False)
        print(f"Saved {len(df)} records to {filepath}")
    
    def load_from_csv(self, filename: str) -> pd.DataFrame:
        """Load DataFrame from CSV."""
        filepath = f"data/{filename}"
        return pd.read_csv(filepath)


def generate_all_synthetic_data():
    """Generate all synthetic datasets for analysis."""
    loader = MBTADataLoader()
    
    print("Generating synthetic ridership data (2015-2025)...")
    ridership = loader.generate_synthetic_ridership(start_year=2015, end_year=2025)
    loader.save_to_csv(ridership, "ridership_daily.csv")
    
    print("Generating synthetic gated entries data (2015-2025)...")
    gated = loader.generate_synthetic_gated_entries(start_year=2015, end_year=2025)
    loader.save_to_csv(gated, "gated_entries_daily.csv")
    
    print("Loading financial data (2000-2025)...")
    financials = loader.load_financial_data()
    loader.save_to_csv(financials, "financial_history.csv")
    
    print("\nData generation complete!")
    print(f"  Ridership: {len(ridership)} records ({ridership['year'].min()}-{ridership['year'].max()})")
    print(f"  Gated entries: {len(gated)} records")
    print(f"  Financial history: {len(financials)} records ({financials['fiscal_year'].min()}-{financials['fiscal_year'].max()})")
    
    return ridership, gated, financials


if __name__ == "__main__":
    generate_all_synthetic_data()
