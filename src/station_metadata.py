"""
MBTA Station Metadata
Contains station classifications, fare info, and proximity data
"""

# Current MBTA fare structure (as of 2024)
FARE_PRICES = {
    "subway_single": 2.40,
    "bus_single": 1.70,
    "monthly_pass": 90.00,
    "weekly_pass": 22.50,
    "daily_pass": 11.00,
    "reduced_subway": 1.10,
    "reduced_bus": 0.85,
    "student_monthly": 30.00,
}

# Green Line E Branch - UNGATED SURFACE STOPS (your key focus area)
# These are the stops between Heath Street and Copley where fare evasion is highest
GREEN_LINE_E_SURFACE = [
    {"station": "Heath Street", "type": "ungated", "line": "Green-E", "near_university": False, "notes": "Terminus, minimal enforcement"},
    {"station": "Back of the Hill", "type": "ungated", "line": "Green-E", "near_university": False, "notes": "Surface stop"},
    {"station": "Riverway", "type": "ungated", "line": "Green-E", "near_university": False, "notes": "Surface stop"},
    {"station": "Mission Park", "type": "ungated", "line": "Green-E", "near_university": False, "notes": "Surface stop"},
    {"station": "Fenwood Road", "type": "ungated", "line": "Green-E", "near_university": False, "notes": "Near hospitals"},
    {"station": "Brigham Circle", "type": "ungated", "line": "Green-E", "near_university": False, "notes": "Hospital area, high traffic"},
    {"station": "Longwood Medical Area", "type": "ungated", "line": "Green-E", "near_university": True, "notes": "Harvard Medical, heavy commuter traffic"},
    {"station": "Museum of Fine Arts", "type": "ungated", "line": "Green-E", "near_university": True, "notes": "Near NEU"},
    {"station": "Northeastern", "type": "ungated", "line": "Green-E", "near_university": True, "notes": "HIGH STUDENT TRAFFIC - key evasion point"},
    {"station": "Symphony", "type": "gated", "line": "Green-E", "near_university": True, "notes": "Near NEU, Berklee"},
    {"station": "Prudential", "type": "gated", "line": "Green-E", "near_university": False, "notes": "Underground, gated"},
    {"station": "Copley", "type": "gated", "line": "Green-E", "near_university": False, "notes": "Underground, gated"},
]

# Green Line B Branch - Surface stops (BU/BC corridor)
GREEN_LINE_B_SURFACE = [
    {"station": "Boston College", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "Terminus, BC students"},
    {"station": "South Street", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "BC area"},
    {"station": "Chestnut Hill Avenue", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "BC area"},
    {"station": "Chiswick Road", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Sutherland Road", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Washington Street", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Warren Street", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Allston Street", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Griggs Street", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Harvard Avenue", "type": "ungated", "line": "Green-B", "near_university": False, "notes": "Surface"},
    {"station": "Packards Corner", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "Near BU"},
    {"station": "Babcock Street", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "BU campus"},
    {"station": "Pleasant Street", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "BU campus"},
    {"station": "St. Paul Street (B)", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "BU campus"},
    {"station": "BU West", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "HIGH STUDENT TRAFFIC"},
    {"station": "BU Central", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "HIGH STUDENT TRAFFIC"},
    {"station": "BU East", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "HIGH STUDENT TRAFFIC"},
    {"station": "Blandford Street", "type": "ungated", "line": "Green-B", "near_university": True, "notes": "Near BU"},
    {"station": "Kenmore", "type": "gated", "line": "Green-B", "near_university": True, "notes": "Underground, gated"},
]

# Green Line C Branch - Surface stops (Coolidge Corner area)
GREEN_LINE_C_SURFACE = [
    {"station": "Cleveland Circle", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Terminus"},
    {"station": "Englewood Avenue", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Dean Road", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Tappan Street", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Washington Square", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Fairbanks Street", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Brandon Hall", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Summit Avenue", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Coolidge Corner", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "High traffic area"},
    {"station": "St. Paul Street (C)", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Kent Street", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Hawes Street", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "St. Marys Street", "type": "ungated", "line": "Green-C", "near_university": False, "notes": "Surface"},
    {"station": "Kenmore", "type": "gated", "line": "Green-C", "near_university": True, "notes": "Underground, gated"},
]

# Green Line D Branch - Surface stops (Riverside)
GREEN_LINE_D_SURFACE = [
    {"station": "Riverside", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Terminus, parking lot"},
    {"station": "Woodland", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Waban", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Eliot", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Newton Highlands", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Newton Centre", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Chestnut Hill", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Reservoir", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Beaconsfield", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Brookline Hills", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Brookline Village", "type": "ungated", "line": "Green-D", "near_university": False, "notes": "Surface"},
    {"station": "Longwood", "type": "ungated", "line": "Green-D", "near_university": True, "notes": "Medical area"},
    {"station": "Fenway", "type": "ungated", "line": "Green-D", "near_university": True, "notes": "Near colleges"},
    {"station": "Kenmore", "type": "gated", "line": "Green-D", "near_university": True, "notes": "Underground, gated"},
]

# Gated stations (Red, Orange, Blue, Green underground)
GATED_STATIONS = [
    # Red Line (all gated)
    {"station": "Alewife", "type": "gated", "line": "Red", "near_university": False},
    {"station": "Davis", "type": "gated", "line": "Red", "near_university": True, "notes": "Tufts"},
    {"station": "Porter", "type": "gated", "line": "Red", "near_university": False},
    {"station": "Harvard", "type": "gated", "line": "Red", "near_university": True, "notes": "Harvard - highest ridership"},
    {"station": "Central", "type": "gated", "line": "Red", "near_university": True, "notes": "MIT"},
    {"station": "Kendall/MIT", "type": "gated", "line": "Red", "near_university": True, "notes": "MIT"},
    {"station": "Charles/MGH", "type": "gated", "line": "Red", "near_university": False},
    {"station": "Park Street", "type": "gated", "line": "Red", "near_university": False, "notes": "Major hub"},
    {"station": "Downtown Crossing", "type": "gated", "line": "Red", "near_university": False, "notes": "Major hub"},
    {"station": "South Station", "type": "gated", "line": "Red", "near_university": False, "notes": "Commuter rail hub"},
    {"station": "Broadway", "type": "gated", "line": "Red", "near_university": False},
    {"station": "Andrew", "type": "gated", "line": "Red", "near_university": False},
    {"station": "JFK/UMass", "type": "gated", "line": "Red", "near_university": True, "notes": "UMass Boston"},
    # Orange Line (all gated)
    {"station": "Oak Grove", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Malden Center", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Wellington", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Assembly", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Sullivan Square", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Community College", "type": "gated", "line": "Orange", "near_university": True},
    {"station": "North Station", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Haymarket", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "State", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Downtown Crossing", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Chinatown", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Tufts Medical Center", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Back Bay", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Massachusetts Avenue", "type": "gated", "line": "Orange", "near_university": True, "notes": "Near NEU, Berklee"},
    {"station": "Ruggles", "type": "gated", "line": "Orange", "near_university": True, "notes": "Northeastern main"},
    {"station": "Roxbury Crossing", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Jackson Square", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Stony Brook", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Green Street", "type": "gated", "line": "Orange", "near_university": False},
    {"station": "Forest Hills", "type": "gated", "line": "Orange", "near_university": False},
    # Blue Line (all gated)
    {"station": "Wonderland", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Revere Beach", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Beachmont", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Suffolk Downs", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Orient Heights", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Wood Island", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Airport", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Maverick", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Aquarium", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "State", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Government Center", "type": "gated", "line": "Blue", "near_university": False},
    {"station": "Bowdoin", "type": "gated", "line": "Blue", "near_university": False},
]

# Combine all stations
ALL_STATIONS = (
    GREEN_LINE_E_SURFACE + 
    GREEN_LINE_B_SURFACE + 
    GREEN_LINE_C_SURFACE + 
    GREEN_LINE_D_SURFACE + 
    GATED_STATIONS
)

# Estimated evasion rates by category (based on transit research)
# These are starting estimates - the model will refine them
BASELINE_EVASION_RATES = {
    "gated": 0.02,  # 2% - some tailgating, broken gates
    "ungated_regular": 0.15,  # 15% - typical ungated surface stop
    "ungated_university": 0.25,  # 25% - higher near universities
    "ungated_university_peak": 0.35,  # 35% - during class change times
}

# Time periods for analysis
TIME_PERIODS = {
    "early_morning": (5, 7),  # 5am-7am
    "morning_rush": (7, 10),  # 7am-10am
    "midday": (10, 15),  # 10am-3pm
    "afternoon_rush": (15, 19),  # 3pm-7pm
    "evening": (19, 23),  # 7pm-11pm
    "night": (23, 5),  # 11pm-5am
}

# University class change times (higher evasion expected)
UNIVERSITY_PEAK_TIMES = [
    (8, 9),   # 8-9am morning classes start
    (9, 10),  # 9-10am
    (11, 12), # 11am-12pm
    (12, 13), # 12-1pm lunch
    (14, 15), # 2-3pm
    (16, 17), # 4-5pm classes end
    (17, 18), # 5-6pm
]

def get_station_evasion_rate(station_info, hour=None):
    """
    Calculate estimated evasion rate for a station based on its characteristics.
    
    Args:
        station_info: dict with station metadata
        hour: int, hour of day (0-23) for time-based adjustment
    
    Returns:
        float: estimated evasion rate (0-1)
    """
    station_type = station_info.get("type", "gated")
    near_university = station_info.get("near_university", False)
    
    if station_type == "gated":
        return BASELINE_EVASION_RATES["gated"]
    
    # Ungated station
    if near_university:
        # Check if it's during university peak hours
        if hour is not None:
            for start, end in UNIVERSITY_PEAK_TIMES:
                if start <= hour < end:
                    return BASELINE_EVASION_RATES["ungated_university_peak"]
        return BASELINE_EVASION_RATES["ungated_university"]
    
    return BASELINE_EVASION_RATES["ungated_regular"]


def calculate_true_ridership(gated_entries, evasion_rate):
    """
    Estimate true ridership from gated entries and evasion rate.
    
    true_ridership = gated_entries / (1 - evasion_rate)
    
    Args:
        gated_entries: int, number of fare taps recorded
        evasion_rate: float, estimated evasion rate (0-1)
    
    Returns:
        float: estimated true ridership
    """
    if evasion_rate >= 1:
        raise ValueError("Evasion rate cannot be >= 1")
    return gated_entries / (1 - evasion_rate)


def calculate_revenue_loss(evaded_rides, fare_price=FARE_PRICES["subway_single"]):
    """
    Calculate revenue loss from fare evasion.
    
    Args:
        evaded_rides: int, number of rides without payment
        fare_price: float, fare price per ride
    
    Returns:
        float: revenue loss in dollars
    """
    return evaded_rides * fare_price


if __name__ == "__main__":
    # Quick test
    print("=== MBTA Station Metadata ===")
    print(f"Total stations tracked: {len(ALL_STATIONS)}")
    
    ungated = [s for s in ALL_STATIONS if s["type"] == "ungated"]
    gated = [s for s in ALL_STATIONS if s["type"] == "gated"]
    
    print(f"Ungated surface stops: {len(ungated)}")
    print(f"Gated stations: {len(gated)}")
    
    # Example calculation
    print("\n=== Example: Northeastern Station ===")
    neu_station = next(s for s in ALL_STATIONS if s["station"] == "Northeastern")
    print(f"Station: {neu_station['station']}")
    print(f"Type: {neu_station['type']}")
    print(f"Near university: {neu_station['near_university']}")
    
    # During peak hours
    peak_evasion = get_station_evasion_rate(neu_station, hour=9)
    print(f"Evasion rate (9am peak): {peak_evasion:.0%}")
    
    # If 1000 taps recorded, estimate true ridership
    taps = 1000
    true_riders = calculate_true_ridership(taps, peak_evasion)
    evaded = true_riders - taps
    loss = calculate_revenue_loss(evaded)
    
    print(f"\nIf {taps} taps recorded:")
    print(f"  Estimated true ridership: {true_riders:.0f}")
    print(f"  Estimated evaded rides: {evaded:.0f}")
    print(f"  Revenue loss: ${loss:.2f}")
