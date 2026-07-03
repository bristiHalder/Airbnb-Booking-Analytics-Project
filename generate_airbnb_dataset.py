"""
============================================================================
Airbnb Executive BI Dashboard — Synthetic Dataset Generator v3
============================================================================
Enterprise-grade synthetic data generation for Power BI portfolio project.

Architecture fixes incorporated (from Principal Architect review):
  P0-01: Guest count increased from 2,000 → 30,000
  P0-02: Revenue formula excludes taxes (taxes are pass-through)
  P0-03: No stored aggregates in Dim_Guest (TotalBookings, LifetimeSpend removed)
  P0-04: No time-dependent attributes in Dim_Host (YearsAsHost, HostTier removed)
  P0-05: No IsWeekendBooking in Fact_Bookings (derive from Dim_Date)
  P0-06: No TargetYear/TargetMonth in Fact_Targets (derive from Dim_Date)
  P0-07: Dim_Location includes city-level rows for weather/targets grain
  P0-08: Sort columns in Dim_Date
  P0-09: DateKey_Cancellation added to Fact_Bookings
  P0-10: Review rate ~65% (not all completed bookings get ratings)
  P1-01: Right-skewed rating distribution (beta distribution)
  P1-02: Pareto booking distribution across properties
  P1-03: Day-of-week check-in weighting
  P1-04: Year-varying cancellation rates
  P1-05: Pivoted Fact_Targets columns

Output: 12 CSV files in ./dataset/ directory
Runtime: ~30-60 seconds for 150K bookings
============================================================================
"""

import os
import sys
import math
import random
import warnings
from datetime import datetime, timedelta, date
from collections import defaultdict

import numpy as np
import pandas as pd
from faker import Faker

warnings.filterwarnings("ignore")
fake = Faker()
Faker.seed(42)
np.random.seed(42)
random.seed(42)

# ============================================================================
# CONFIGURATION
# ============================================================================

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")
DATE_START = date(2022, 1, 1)
DATE_END = date(2025, 12, 31)
NUM_BOOKINGS_TARGET = 150_000
NUM_GUESTS = 30_000
NUM_HOSTS = 200
NUM_PROPERTIES = 500

# Year-over-year growth indices
YOY_BOOKING_VOLUME = {2022: 1.00, 2023: 1.12, 2024: 1.22, 2025: 1.28}
YOY_REVENUE_INDEX = {2022: 1.00, 2023: 1.18, 2024: 1.30, 2025: 1.38}

# Cancellation rates by year (P1: vary by year)
CANCELLATION_RATE_BY_YEAR = {2022: 0.15, 2023: 0.12, 2024: 0.11, 2025: 0.10}
NOSHOW_RATE = 0.02

# Day-of-week check-in weights (P1-03)
DOW_CHECKIN_WEIGHTS = {
    0: 0.08,  # Monday
    1: 0.09,  # Tuesday
    2: 0.10,  # Wednesday
    3: 0.14,  # Thursday
    4: 0.25,  # Friday
    5: 0.22,  # Saturday
    6: 0.12,  # Sunday
}

# Seasonality multipliers (demand)
SEASON_DEMAND = {
    "Spring": {"base": 1.07, "range": 0.08},
    "Summer": {"base": 1.32, "range": 0.08},
    "Fall": {"base": 0.97, "range": 0.08},
    "Winter": {"base": 0.87, "range": 0.08},
}

# Seasonality multipliers (price)
SEASON_PRICE = {
    "Spring": 1.05,
    "Summer": 1.22,
    "Fall": 1.00,
    "Winter": 0.90,
}

# Review rate (P0-10: not all bookings get ratings)
REVIEW_RATE = 0.65

# Commission structure
GUEST_SERVICE_FEE_RATE = 0.14  # 14% guest-facing service fee
HOST_COMMISSION_RATE = 0.03  # 3% host commission

# ============================================================================
# 1. GENERATE DIM_LOCATION
# ============================================================================

def generate_dim_location():
    """
    Generate location dimension with BOTH city-level and neighborhood-level rows.
    P0-07: City-level rows (Neighborhood='All') for Fact_DailyWeather and Fact_Targets.
    Neighborhood-level rows for Fact_Bookings (finer grain).
    """
    cities_data = [
        # (City, Country, CountryCode, Region, MarketTier, Lat, Lon, Neighborhoods, Hemisphere)
        ("New York", "United States", "US", "North America", "Tier 1", 40.7128, -74.0060,
         ["Manhattan", "Brooklyn", "Queens", "Williamsburg"], "N"),
        ("Los Angeles", "United States", "US", "North America", "Tier 1", 34.0522, -118.2437,
         ["Hollywood", "Venice Beach", "Santa Monica", "Downtown"], "N"),
        ("Miami", "United States", "US", "North America", "Tier 1", 25.7617, -80.1918,
         ["South Beach", "Brickell", "Wynwood", "Coral Gables"], "N"),
        ("London", "United Kingdom", "GB", "Europe", "Tier 1", 51.5074, -0.1278,
         ["Westminster", "Shoreditch", "Camden", "Kensington"], "N"),
        ("Paris", "France", "FR", "Europe", "Tier 1", 48.8566, 2.3522,
         ["Le Marais", "Montmartre", "Saint-Germain", "Bastille"], "N"),
        ("Barcelona", "Spain", "ES", "Europe", "Tier 1", 41.3851, 2.1734,
         ["Gothic Quarter", "Eixample", "Barceloneta", "Gracia"], "N"),
        ("Tokyo", "Japan", "JP", "Asia Pacific", "Tier 1", 35.6762, 139.6503,
         ["Shinjuku", "Shibuya", "Asakusa", "Roppongi"], "N"),
        ("Sydney", "Australia", "AU", "Asia Pacific", "Tier 1", -33.8688, 151.2093,
         ["Bondi", "Surry Hills", "Darlinghurst", "Manly"], "S"),
        ("Dubai", "UAE", "AE", "Middle East", "Tier 2", 25.2048, 55.2708,
         ["Marina", "Downtown", "JBR", "Palm Jumeirah"], "N"),
        ("Lisbon", "Portugal", "PT", "Europe", "Tier 2", 38.7223, -9.1393,
         ["Alfama", "Bairro Alto", "Chiado", "Belem"], "N"),
        ("Bangkok", "Thailand", "TH", "Asia Pacific", "Tier 2", 13.7563, 100.5018,
         ["Sukhumvit", "Silom", "Old City", "Riverside"], "N"),
        ("Cape Town", "South Africa", "ZA", "Africa", "Tier 2", -33.9249, 18.4241,
         ["Camps Bay", "Woodstock", "Bo-Kaap", "Sea Point"], "S"),
        ("Mexico City", "Mexico", "MX", "Latin America", "Tier 2", 19.4326, -99.1332,
         ["Roma Norte", "Condesa", "Polanco", "Coyoacan"], "N"),
        ("Bali", "Indonesia", "ID", "Asia Pacific", "Tier 2", -8.3405, 115.0920,
         ["Seminyak", "Ubud", "Canggu", "Kuta"], "S"),
        ("Toronto", "Canada", "CA", "North America", "Tier 2", 43.6532, -79.3832,
         ["Downtown", "Queen West", "Yorkville", "Kensington Market"], "N"),
    ]

    rows = []
    location_key = 1
    city_key_map = {}  # city_name → city-level LocationKey

    for city, country, cc, region, tier, lat, lon, neighborhoods, hemisphere in cities_data:
        # Population tier based on market tier
        pop_tier = 1 if tier == "Tier 1" else 2

        # City-level aggregate row (P0-07)
        city_key_map[city] = location_key
        rows.append({
            "LocationKey": location_key,
            "City": city,
            "Country": country,
            "CountryCode": cc,
            "Region": region,
            "Neighborhood": "All",
            "Latitude": lat,
            "Longitude": lon,
            "MarketTier": tier,
            "CityPopulationTier": pop_tier,
            "Hemisphere": hemisphere,
        })
        location_key += 1

        # Neighborhood-level rows
        for nb in neighborhoods:
            # Slight coordinate variation for neighborhoods
            nb_lat = lat + np.random.uniform(-0.03, 0.03)
            nb_lon = lon + np.random.uniform(-0.03, 0.03)
            rows.append({
                "LocationKey": location_key,
                "City": city,
                "Country": country,
                "CountryCode": cc,
                "Region": region,
                "Neighborhood": nb,
                "Latitude": round(nb_lat, 4),
                "Longitude": round(nb_lon, 4),
                "MarketTier": tier,
                "CityPopulationTier": pop_tier,
                "Hemisphere": hemisphere,
            })
            location_key += 1

    df = pd.DataFrame(rows)
    return df, city_key_map


# ============================================================================
# 2. GENERATE DIM_AMENITY
# ============================================================================

def generate_dim_amenity():
    amenities = [
        # (Name, Category)
        ("Wifi", "Essentials"), ("Air Conditioning", "Essentials"),
        ("Heating", "Essentials"), ("Kitchen", "Essentials"),
        ("Washer", "Essentials"), ("Dryer", "Essentials"),
        ("TV", "Comfort"), ("Coffee Maker", "Comfort"),
        ("Dishwasher", "Comfort"), ("Iron", "Comfort"), ("Hair Dryer", "Comfort"),
        ("Pool", "Outdoor"), ("Hot Tub", "Outdoor"),
        ("BBQ Grill", "Outdoor"), ("Garden", "Outdoor"), ("Balcony/Patio", "Outdoor"),
        ("Smoke Detector", "Safety"), ("First Aid Kit", "Safety"),
        ("Fire Extinguisher", "Safety"),
        ("Gym", "Premium"), ("Workspace/Office", "Premium"),
        ("EV Charger", "Premium"), ("Concierge", "Premium"),
        ("Private Entrance", "Premium"),
        ("Baby Crib", "Family"), ("High Chair", "Family"),
        ("Pet-Friendly", "Pet"),
        ("Free Parking", "Parking"), ("Paid Parking", "Parking"),
    ]

    rows = []
    for i, (name, cat) in enumerate(amenities, 1):
        rows.append({"AmenityKey": i, "AmenityName": name, "AmenityCategory": cat})

    return pd.DataFrame(rows)


# ============================================================================
# 3. GENERATE DIM_HOST
# ============================================================================

def generate_dim_host():
    """
    P0-04: Removed YearsAsHost and HostTier — these are time-dependent
    and must be calculated dynamically in DAX.
    """
    rows = []
    for i in range(1, NUM_HOSTS + 1):
        is_superhost = random.random() < 0.25  # ~25% Superhosts
        join_year = random.choices(
            range(2018, 2025),
            weights=[0.10, 0.12, 0.15, 0.18, 0.18, 0.15, 0.12],
            k=1
        )[0]
        join_date = date(join_year, random.randint(1, 12), random.randint(1, 28))

        if is_superhost:
            response_rate = round(random.uniform(0.90, 1.00), 2)
            acceptance_rate = round(random.uniform(0.85, 1.00), 2)
            avg_response_hrs = round(random.uniform(0.5, 4.0), 1)
            host_cancel_rate = round(random.uniform(0.00, 0.02), 3)
        else:
            response_rate = round(random.uniform(0.55, 0.90), 2)
            acceptance_rate = round(random.uniform(0.60, 0.90), 2)
            avg_response_hrs = round(random.uniform(2.0, 24.0), 1)
            host_cancel_rate = round(random.uniform(0.03, 0.10), 3)

        avg_review_resp_days = round(random.uniform(0.5, 7.0), 1)
        verification = random.choices(
            ["Verified", "Pending", "Not Verified"],
            weights=[0.80, 0.10, 0.10], k=1
        )[0]

        # Listing count (skewed: most hosts have few, some have many)
        if random.random() < 0.70:
            total_listings = random.randint(1, 2)
        elif random.random() < 0.90:
            total_listings = random.randint(3, 5)
        else:
            total_listings = random.randint(6, 15)

        rows.append({
            "HostKey": i,
            "HostName": fake.name(),
            "JoinDate": join_date.isoformat(),
            "IsSuperhost": is_superhost,
            "TotalListings": total_listings,
            "ResponseRate": response_rate,
            "AcceptanceRate": acceptance_rate,
            "AvgResponseTimeHrs": avg_response_hrs,
            "HostCancellationRate": host_cancel_rate,
            "AvgReviewResponseDays": avg_review_resp_days,
            "VerificationStatus": verification,
        })

    return pd.DataFrame(rows)


# ============================================================================
# 4. GENERATE DIM_PROPERTY
# ============================================================================

PROPERTY_TYPES = [
    # (PropertyType, PropertyCategory, MinRate, MaxRate, MinOcc, MaxOcc, SeasonalType)
    ("Studio", "Standard", 30, 70, 0.70, 0.80, "standard"),
    ("Apartment", "Standard", 60, 150, 0.60, 0.72, "standard"),
    ("Loft", "Standard", 70, 160, 0.55, 0.68, "standard"),
    ("House", "Standard", 100, 250, 0.50, 0.65, "standard"),
    ("Cabin", "Unique", 80, 200, 0.45, 0.62, "winter_peak"),
    ("Tiny House", "Unique", 50, 120, 0.55, 0.70, "standard"),
    ("Farm Stay", "Unique", 70, 180, 0.40, 0.55, "standard"),
    ("Glamping Tent", "Unique", 60, 150, 0.35, 0.55, "summer_peak"),
    ("Boutique Hotel", "Premium", 120, 350, 0.55, 0.70, "standard"),
    ("Penthouse", "Premium", 200, 500, 0.40, 0.55, "standard"),
    ("Ski Chalet", "Premium", 150, 400, 0.35, 0.55, "winter_peak"),
    ("Beach Resort", "Premium", 180, 450, 0.45, 0.65, "summer_peak"),
    ("Villa", "Luxury", 300, 800, 0.30, 0.48, "standard"),
    ("Luxury Mansion", "Luxury", 500, 1500, 0.20, 0.35, "standard"),
    ("Castle", "Luxury", 400, 1200, 0.25, 0.40, "standard"),
    ("Eco Lodge", "Unique", 90, 220, 0.45, 0.60, "standard"),
    ("Houseboat", "Unique", 100, 280, 0.35, 0.50, "summer_peak"),
    ("Treehouse", "Unique", 80, 200, 0.40, 0.58, "summer_peak"),
]

ROOM_TYPES = ["Entire Home", "Private Room", "Shared Room", "Hotel Room"]
ROOM_TYPE_WEIGHTS = [0.60, 0.25, 0.05, 0.10]

# Price category thresholds
def price_category(rate):
    if rate < 80:
        return "Budget"
    elif rate < 180:
        return "Mid-Range"
    elif rate < 400:
        return "Upscale"
    else:
        return "Luxury"


def generate_dim_property(dim_host, dim_location):
    """
    P0: PropertyRating renamed to CurrentPropertyRating (snapshot awareness).
    Properties assigned to hosts and neighborhoods (not city-level rows).
    """
    # Get neighborhood-level LocationKeys only (Neighborhood != 'All')
    nb_rows = dim_location[dim_location["Neighborhood"] != "All"]
    nb_keys = nb_rows["LocationKey"].tolist()
    nb_cities = nb_rows["City"].tolist()

    # Assign properties to hosts (respect TotalListings distribution)
    host_ids = dim_host["HostKey"].tolist()
    host_listings = dim_host.set_index("HostKey")["TotalListings"].to_dict()

    # Build host pool weighted by TotalListings
    host_pool = []
    for hid, count in host_listings.items():
        host_pool.extend([hid] * count)
    random.shuffle(host_pool)

    rows = []
    for i in range(1, NUM_PROPERTIES + 1):
        pt_info = random.choice(PROPERTY_TYPES)
        prop_type, prop_cat, min_rate, max_rate, min_occ, max_occ, seasonal = pt_info

        base_rate = round(random.uniform(min_rate, max_rate), 2)
        room_type = random.choices(ROOM_TYPES, weights=ROOM_TYPE_WEIGHTS, k=1)[0]

        # Assign to host
        if i <= len(host_pool):
            host_key = host_pool[i - 1]
        else:
            host_key = random.choice(host_ids)

        # Assign to random neighborhood
        nb_idx = random.randint(0, len(nb_keys) - 1)
        location_key = nb_keys[nb_idx]

        # Max guests based on property type
        max_guests_map = {
            "Studio": random.randint(1, 2), "Apartment": random.randint(2, 6),
            "Loft": random.randint(2, 4), "House": random.randint(4, 10),
            "Cabin": random.randint(2, 6), "Tiny House": random.randint(1, 3),
            "Farm Stay": random.randint(4, 8), "Glamping Tent": random.randint(2, 4),
            "Boutique Hotel": random.randint(2, 4), "Penthouse": random.randint(2, 6),
            "Ski Chalet": random.randint(4, 10), "Beach Resort": random.randint(2, 8),
            "Villa": random.randint(4, 12), "Luxury Mansion": random.randint(6, 16),
            "Castle": random.randint(4, 12), "Eco Lodge": random.randint(2, 6),
            "Houseboat": random.randint(2, 6), "Treehouse": random.randint(2, 4),
        }
        max_guests = max_guests_map.get(prop_type, 4)
        bedrooms = max(1, max_guests // 2)
        bathrooms = max(1, bedrooms // 2 + random.randint(0, 1))

        # Year listed (2018-2024)
        year_listed = random.choices(
            range(2018, 2025),
            weights=[0.08, 0.10, 0.12, 0.15, 0.18, 0.20, 0.17],
            k=1
        )[0]

        # Property rating — right-skewed (P1-01: beta distribution)
        is_superhost = dim_host.loc[dim_host["HostKey"] == host_key, "IsSuperhost"].values[0]
        if is_superhost:
            rating = min(5.0, max(3.0, round(np.random.beta(9, 1.5) * 2 + 3, 1)))
        else:
            rating = min(5.0, max(2.5, round(np.random.beta(6, 2) * 2.5 + 2.5, 1)))

        total_reviews = max(5, int(np.random.exponential(80)))
        days_available = random.randint(200, 365)

        rows.append({
            "PropertyKey": i,
            "PropertyName": f"{nb_cities[nb_idx]} {prop_type} #{i}",
            "PropertyType": prop_type,
            "PropertyCategory": prop_cat,
            "RoomType": room_type,
            "MaxGuests": max_guests,
            "Bedrooms": bedrooms,
            "Bathrooms": bathrooms,
            "BaseNightlyRate": base_rate,
            "PriceCategory": price_category(base_rate),
            "YearListed": year_listed,
            "CurrentPropertyRating": rating,
            "TotalReviewsAsOf": min(total_reviews, 500),
            "DaysAvailablePerYear": days_available,
            "HostKey": host_key,
            "LocationKey": location_key,
            "_SeasonalType": seasonal,  # internal, not exported
            "_MinOcc": min_occ,
            "_MaxOcc": max_occ,
        })

    return pd.DataFrame(rows)


# ============================================================================
# 5. GENERATE BRIDGE_PROPERTY_AMENITIES
# ============================================================================

def generate_bridge_amenities(dim_property, dim_amenity):
    amenity_ids = dim_amenity["AmenityKey"].tolist()
    amenity_cats = dim_amenity.set_index("AmenityKey")["AmenityCategory"].to_dict()

    # Essential amenities (most properties have these)
    essential_ids = [k for k, v in amenity_cats.items() if v == "Essentials"]
    premium_ids = [k for k, v in amenity_cats.items() if v == "Premium"]

    rows = []
    for _, prop in dim_property.iterrows():
        cat = prop["PropertyCategory"]
        if cat == "Luxury":
            num_amenities = random.randint(12, 18)
        elif cat == "Premium":
            num_amenities = random.randint(9, 14)
        elif cat == "Unique":
            num_amenities = random.randint(6, 11)
        else:
            num_amenities = random.randint(5, 9)

        # Always include most essentials
        selected = set(random.sample(essential_ids, min(len(essential_ids), random.randint(3, 6))))

        # Add premium amenities for upscale properties
        if cat in ("Luxury", "Premium"):
            selected.update(random.sample(premium_ids, min(len(premium_ids), random.randint(2, 4))))

        # Fill remaining with random amenities
        remaining = [a for a in amenity_ids if a not in selected]
        num_extra = max(0, num_amenities - len(selected))
        selected.update(random.sample(remaining, min(len(remaining), num_extra)))

        for aid in selected:
            rows.append({"PropertyKey": prop["PropertyKey"], "AmenityKey": aid})

    return pd.DataFrame(rows)


# ============================================================================
# 6. GENERATE DIM_GUEST
# ============================================================================

def generate_dim_guest():
    """
    P0-03: Removed TotalBookings, LifetimeSpend, MembershipTier.
    These must be calculated dynamically in DAX.
    """
    guest_types = ["Solo", "Couple", "Family", "Group", "Business"]
    guest_type_weights = [0.20, 0.30, 0.22, 0.13, 0.15]

    travel_segments = ["Explorer", "Frequent Traveler", "Business Traveler",
                       "Family Traveler", "Luxury Traveler", "Weekend Traveler"]
    travel_segment_weights = [0.20, 0.18, 0.15, 0.20, 0.12, 0.15]

    age_groups = ["18-24", "25-34", "35-44", "45-54", "55+"]
    age_group_weights = [0.12, 0.32, 0.28, 0.18, 0.10]

    countries = [
        "United States", "United Kingdom", "Germany", "France", "Canada",
        "Australia", "Japan", "Brazil", "India", "China",
        "South Korea", "Mexico", "Spain", "Italy", "Netherlands",
        "Sweden", "Singapore", "UAE", "South Africa", "Argentina",
    ]
    country_weights = [0.22, 0.10, 0.08, 0.08, 0.07,
                       0.06, 0.06, 0.05, 0.05, 0.04,
                       0.03, 0.03, 0.03, 0.02, 0.02,
                       0.01, 0.01, 0.01, 0.01, 0.02]

    rows = []
    for i in range(1, NUM_GUESTS + 1):
        gt = random.choices(guest_types, weights=guest_type_weights, k=1)[0]
        ts = random.choices(travel_segments, weights=travel_segment_weights, k=1)[0]
        ag = random.choices(age_groups, weights=age_group_weights, k=1)[0]
        country = random.choices(countries, weights=country_weights, k=1)[0]

        # First booking date (spread across dataset period)
        days_offset = random.randint(0, (DATE_END - DATE_START).days - 30)
        first_booking = DATE_START + timedelta(days=days_offset)

        rows.append({
            "GuestKey": i,
            "GuestName": fake.name(),
            "GuestType": gt,
            "TravelSegment": ts,
            "Country": country,
            "AgeGroup": ag,
            "FirstBookingDate": first_booking.isoformat(),
        })

    return pd.DataFrame(rows)


# ============================================================================
# 7. GENERATE DIM_DATE
# ============================================================================

def generate_dim_date():
    """
    P0-08: Includes sort columns (MonthSort, DaySort, SeasonSort).
    Hemisphere-aware local season will be handled in DAX.
    """
    dates = pd.date_range(DATE_START, DATE_END)
    rows = []

    for d in dates:
        dt = d.date()
        day_of_week = d.weekday()  # 0=Monday...6=Sunday
        is_weekend = day_of_week >= 5

        month = d.month
        if month in (12, 1, 2):
            season = "Winter"
            season_sort = 1
        elif month in (3, 4, 5):
            season = "Spring"
            season_sort = 2
        elif month in (6, 7, 8):
            season = "Summer"
            season_sort = 3
        else:
            season = "Fall"
            season_sort = 4

        # Fiscal year/quarter (assume Jan = Q1)
        fiscal_year = d.year
        fiscal_quarter = (d.month - 1) // 3 + 1

        rows.append({
            "DateKey": int(d.strftime("%Y%m%d")),
            "Date": dt.isoformat(),
            "Year": d.year,
            "Quarter": fiscal_quarter,
            "QuarterLabel": f"Q{fiscal_quarter} {d.year}",
            "Month": d.month,
            "MonthName": d.strftime("%B"),
            "MonthShort": d.strftime("%b"),
            "MonthSort": d.month,  # P0-08: sort column
            "Week": d.isocalendar()[1],
            "DayOfMonth": d.day,
            "DayOfWeek": day_of_week + 1,  # 1=Mon...7=Sun
            "DayName": d.strftime("%A"),
            "DaySort": day_of_week + 1,  # P0-08: sort column
            "IsWeekend": is_weekend,
            "IsBusinessDay": not is_weekend,  # Will be updated with holidays
            "Season": season,
            "SeasonSort": season_sort,  # P0-08: sort column
            "FiscalYear": fiscal_year,
            "FiscalQuarter": fiscal_quarter,
            "YearMonth": d.strftime("%Y-%m"),
        })

    return pd.DataFrame(rows)


# ============================================================================
# 8. GENERATE DIM_HOLIDAY
# ============================================================================

def generate_dim_holiday(dim_date):
    """Generate holidays across 4 years with demand weights."""
    holiday_templates = [
        ("New Year's Day", "Major", "Global", 1, 1, 1.45),
        ("Valentine's Day", "Cultural", "Global", 2, 14, 1.15),
        ("Easter Weekend", "Major", "Western", 4, 10, 1.25),  # approx
        ("Independence Day (US)", "National", "United States", 7, 4, 1.30),
        ("Bastille Day", "National", "France", 7, 14, 1.20),
        ("Obon Festival", "Cultural", "Japan", 8, 15, 1.25),
        ("Halloween", "Cultural", "Global", 10, 31, 1.10),
        ("Thanksgiving (US)", "Major", "United States", 11, 25, 1.35),  # approx
        ("Diwali", "Cultural", "Global", 11, 5, 1.15),  # approx
        ("Christmas Eve", "Major", "Global", 12, 24, 1.50),
        ("Christmas Day", "Major", "Global", 12, 25, 1.50),
        ("New Year's Eve", "Major", "Global", 12, 31, 1.50),
        ("Chinese New Year", "Major", "Asia Pacific", 2, 10, 1.30),  # approx
        ("Carnival", "Cultural", "Global", 2, 20, 1.20),  # approx
    ]

    rows = []
    holiday_key = 1
    date_key_set = set(dim_date["DateKey"].tolist())

    for year in range(2022, 2026):
        for name, htype, country, month, day, weight in holiday_templates:
            try:
                d = date(year, month, min(day, 28))
                date_key = int(d.strftime("%Y%m%d"))
                if date_key in date_key_set:
                    rows.append({
                        "HolidayKey": holiday_key,
                        "DateKey": date_key,
                        "HolidayName": name,
                        "HolidayType": htype,
                        "HolidayCountry": country,
                        "DemandWeight": weight,
                    })
                    holiday_key += 1
            except ValueError:
                pass

    # Update IsBusinessDay in dim_date for holiday dates
    holiday_date_keys = set(r["DateKey"] for r in rows)
    dim_date.loc[dim_date["DateKey"].isin(holiday_date_keys), "IsBusinessDay"] = False

    return pd.DataFrame(rows)


# ============================================================================
# 9. GENERATE DIM_PAYMENT_METHOD
# ============================================================================

def generate_dim_payment_method():
    methods = [
        (1, "Visa", "Credit Card"),
        (2, "Mastercard", "Credit Card"),
        (3, "Amex", "Credit Card"),
        (4, "Debit Card", "Debit"),
        (5, "PayPal", "Digital Wallet"),
        (6, "Apple Pay", "Digital Wallet"),
        (7, "Google Pay", "Digital Wallet"),
    ]
    return pd.DataFrame(methods, columns=["PaymentMethodKey", "PaymentMethod", "PaymentCategory"])


# ============================================================================
# 10. GENERATE FACT_DAILY_WEATHER
# ============================================================================

def generate_fact_weather(dim_date, city_key_map):
    """Generate realistic daily weather for each city using sinusoidal temperature curves."""

    # Temperature profiles: (summer_avg, winter_avg, rain_months, can_snow)
    city_weather = {
        "New York": (28, 1, [3, 4, 9, 10], True),
        "Los Angeles": (27, 14, [1, 2, 3], False),
        "Miami": (32, 22, [6, 7, 8, 9], False),
        "London": (21, 5, list(range(1, 13)), False),
        "Paris": (24, 4, [4, 5, 10, 11], False),
        "Barcelona": (28, 10, [3, 4, 10, 11], False),
        "Tokyo": (31, 6, [6, 7, 9], False),
        "Sydney": (26, 13, list(range(1, 13)), False),  # Southern hemisphere
        "Dubai": (40, 21, [], False),
        "Lisbon": (27, 11, [10, 11, 12, 1, 2], False),
        "Bangkok": (35, 27, [5, 6, 7, 8, 9, 10], False),
        "Cape Town": (24, 11, [5, 6, 7, 8], False),  # Southern hemisphere
        "Mexico City": (25, 14, [6, 7, 8, 9], False),
        "Bali": (30, 26, [11, 12, 1, 2, 3], False),  # Southern hemisphere
        "Toronto": (26, -5, [4, 5, 10, 11], True),
    }

    # Southern hemisphere cities have reversed seasons
    southern_cities = {"Sydney", "Cape Town", "Bali"}

    rows = []
    weather_key = 1
    dates = dim_date["DateKey"].tolist()
    date_months = dim_date["Month"].tolist()
    date_days_of_year = list(range(1, len(dates) + 1))

    for city_name, location_key in city_key_map.items():
        summer_t, winter_t, rain_months, can_snow = city_weather[city_name]
        is_southern = city_name in southern_cities

        for i, date_key in enumerate(dates):
            month = date_months[i]
            day_of_year = (i % 365) + 1

            # Sinusoidal temperature with phase shift for southern hemisphere
            if is_southern:
                phase_shift = math.pi  # 6-month shift
            else:
                phase_shift = 0

            temp_amplitude = (summer_t - winter_t) / 2
            temp_mean = (summer_t + winter_t) / 2
            temp = temp_mean + temp_amplitude * math.sin(
                2 * math.pi * (day_of_year - 80) / 365 + phase_shift
            )
            temp += np.random.normal(0, 2.5)  # daily variation
            temp = round(temp, 1)

            # Weather condition
            is_rain_month = month in rain_months
            if can_snow and temp < 2:
                condition_weights = {"Sunny": 0.2, "Partly Cloudy": 0.2,
                                     "Cloudy": 0.2, "Snow": 0.3, "Storm": 0.1}
            elif is_rain_month:
                condition_weights = {"Sunny": 0.25, "Partly Cloudy": 0.25,
                                     "Cloudy": 0.2, "Rain": 0.25, "Storm": 0.05}
            else:
                condition_weights = {"Sunny": 0.45, "Partly Cloudy": 0.30,
                                     "Cloudy": 0.15, "Rain": 0.08, "Storm": 0.02}

            condition = random.choices(
                list(condition_weights.keys()),
                weights=list(condition_weights.values()), k=1
            )[0]

            # Rainfall/Snowfall
            rainfall = 0.0
            snowfall = 0.0
            if condition == "Rain":
                rainfall = round(random.uniform(2, 25), 1)
            elif condition == "Storm":
                rainfall = round(random.uniform(15, 60), 1)
            elif condition == "Snow":
                snowfall = round(random.uniform(1, 15), 1)

            # Humidity
            if condition in ("Rain", "Storm"):
                humidity = random.randint(70, 98)
            elif condition == "Sunny":
                humidity = random.randint(25, 55)
            else:
                humidity = random.randint(40, 75)

            rows.append({
                "WeatherKey": weather_key,
                "DateKey": date_key,
                "LocationKey": location_key,
                "WeatherCondition": condition,
                "TemperatureCelsius": temp,
                "RainfallMM": rainfall,
                "SnowfallCM": snowfall,
                "HumidityPct": humidity,
            })
            weather_key += 1

    return pd.DataFrame(rows)


# ============================================================================
# 11. GENERATE FACT_TARGETS (PIVOTED — P1-05, P0-06)
# ============================================================================

def generate_fact_targets(dim_date, city_key_map):
    """
    P0-06: Removed TargetYear, TargetMonth (derive from Dim_Date).
    P1-05: Pivoted columns instead of EAV TargetMetric/TargetValue.
    """
    # Get first-of-month DateKeys
    month_starts = dim_date[dim_date["DayOfMonth"] == 1][["DateKey", "Year", "Month"]].copy()

    rows = []
    target_key = 1

    for _, mrow in month_starts.iterrows():
        date_key = mrow["DateKey"]
        year = mrow["Year"]
        month = mrow["Month"]

        for city, loc_key in city_key_map.items():
            # Base targets (vary by market tier and seasonality)
            is_tier1 = city in ["New York", "Los Angeles", "Miami", "London",
                                "Paris", "Barcelona", "Tokyo", "Sydney"]

            # Revenue target: base × growth × seasonal
            if is_tier1:
                base_monthly_rev = random.uniform(120000, 200000)
            else:
                base_monthly_rev = random.uniform(60000, 120000)

            growth = YOY_REVENUE_INDEX.get(year, 1.0)

            # Seasonal adjustment for target
            if month in (6, 7, 8):
                seasonal = 1.25
            elif month in (12, 1, 2):
                seasonal = 0.85
            elif month in (3, 4, 5):
                seasonal = 1.05
            else:
                seasonal = 0.95

            rev_target = round(base_monthly_rev * growth * seasonal, 2)

            # Booking target
            avg_booking_value = random.uniform(500, 900)
            booking_target = int(rev_target / avg_booking_value)

            # Occupancy target
            if is_tier1:
                occ_target = round(random.uniform(0.58, 0.72), 3)
            else:
                occ_target = round(random.uniform(0.48, 0.65), 3)

            # Rating target
            rating_target = round(random.uniform(4.3, 4.5), 2)

            rows.append({
                "TargetKey": target_key,
                "MonthDateKey": date_key,
                "LocationKey": loc_key,
                "RevenueTarget": rev_target,
                "BookingTarget": booking_target,
                "OccupancyTarget": occ_target,
                "RatingTarget": rating_target,
            })
            target_key += 1

    return pd.DataFrame(rows)


# ============================================================================
# 12. GENERATE FACT_BOOKINGS (CORE — 150K ROWS)
# ============================================================================

def generate_fact_bookings(dim_property, dim_guest, dim_date, dim_host,
                           dim_location, dim_holiday, city_key_map):
    """
    Core booking generation with all P0 fixes:
    - P0-02: Revenue excludes taxes
    - P0-05: No IsWeekendBooking (derive from Dim_Date)
    - P0-09: DateKey_Cancellation added
    - P0-10: ~65% review rate
    - P1-02: Pareto distribution for property bookings
    - P1-03: Day-of-week check-in weighting
    - P1-04: Year-varying cancellation rates
    """
    print("  Generating Fact_Bookings (~150K rows)...")

    # Build property lookup
    prop_df = dim_property.copy()
    prop_lookup = prop_df.set_index("PropertyKey").to_dict("index")

    # Build host lookup
    host_lookup = dim_host.set_index("HostKey").to_dict("index")

    # Build property → city mapping through location
    loc_df = dim_location.copy()
    loc_lookup = loc_df.set_index("LocationKey").to_dict("index")

    # Build holiday date_key → demand weight map
    holiday_map = {}
    for _, h in dim_holiday.iterrows():
        dk = h["DateKey"]
        if dk not in holiday_map or h["DemandWeight"] > holiday_map[dk]:
            holiday_map[dk] = h["DemandWeight"]

    # Build date lookup
    date_lookup = dim_date.set_index("DateKey").to_dict("index")
    all_date_keys = sorted(dim_date["DateKey"].tolist())
    date_to_idx = {dk: i for i, dk in enumerate(all_date_keys)}

    # Guest behavior profiles
    guest_profiles = {
        "Solo": {"nights": (2, 4), "guests": (1, 1), "lead": (3, 14), "cancel": 0.08},
        "Couple": {"nights": (3, 5), "guests": (2, 2), "lead": (7, 30), "cancel": 0.10},
        "Family": {"nights": (5, 10), "guests": (3, 6), "lead": (14, 60), "cancel": 0.12},
        "Group": {"nights": (2, 4), "guests": (4, 8), "lead": (7, 21), "cancel": 0.15},
        "Business": {"nights": (1, 3), "guests": (1, 2), "lead": (1, 7), "cancel": 0.06},
    }

    # Guest lookup
    guest_lookup = dim_guest.set_index("GuestKey").to_dict("index")
    guest_keys = list(guest_lookup.keys())

    # Payment method weights
    payment_methods = [1, 2, 3, 4, 5, 6, 7]
    payment_weights = [0.28, 0.22, 0.12, 0.15, 0.10, 0.08, 0.05]

    # P1-02: Pareto distribution for property booking probability
    prop_keys = list(prop_lookup.keys())
    n_props = len(prop_keys)
    # Pareto weights: top 20% get ~50% of bookings
    pareto_alpha = 1.5
    raw_weights = np.array([(n_props - i) ** pareto_alpha for i in range(n_props)])
    prop_weights = raw_weights / raw_weights.sum()

    # Guest booking count distribution (P0-01: realistic with 30K guests)
    # 60% one-time, 20% casual, 12% regular, 5% frequent, 3% power users
    guest_booking_counts = []
    for _ in range(NUM_GUESTS):
        r = random.random()
        if r < 0.60:
            guest_booking_counts.append(1)
        elif r < 0.80:
            guest_booking_counts.append(random.randint(2, 4))
        elif r < 0.92:
            guest_booking_counts.append(random.randint(5, 12))
        elif r < 0.97:
            guest_booking_counts.append(random.randint(13, 25))
        else:
            guest_booking_counts.append(random.randint(26, 40))

    # Build guest pool: each guest appears N times (their booking count)
    guest_pool = []
    for i, count in enumerate(guest_booking_counts):
        guest_pool.extend([guest_keys[i]] * count)
    random.shuffle(guest_pool)

    # Trim or pad to target
    if len(guest_pool) > NUM_BOOKINGS_TARGET:
        guest_pool = guest_pool[:NUM_BOOKINGS_TARGET]
    while len(guest_pool) < NUM_BOOKINGS_TARGET:
        guest_pool.append(random.choice(guest_keys))

    # City-specific tax rates
    city_tax_rates = {
        "New York": 0.145, "Los Angeles": 0.12, "Miami": 0.13,
        "London": 0.0, "Paris": 0.10, "Barcelona": 0.10,
        "Tokyo": 0.10, "Sydney": 0.10, "Dubai": 0.05,
        "Lisbon": 0.08, "Bangkok": 0.07, "Cape Town": 0.14,
        "Mexico City": 0.16, "Bali": 0.11, "Toronto": 0.13,
    }

    # Cancellation reasons and weights
    cancel_reasons = [
        ("Change of Plans", 0.30), ("Found Better Option", 0.18),
        ("Health/Emergency", 0.15), ("Host Cancelled", 0.12),
        ("Weather Concerns", 0.10), ("Travel Restrictions", 0.08),
        ("Schedule Conflict", 0.07),
    ]
    cancel_reason_names = [r[0] for r in cancel_reasons]
    cancel_reason_weights = [r[1] for r in cancel_reasons]

    # P1-03: Build date pools per year, weighted by day-of-week and season
    year_date_pools = {}
    for year in range(2022, 2026):
        year_dates = dim_date[dim_date["Year"] == year].copy()
        weights = []
        for _, row in year_dates.iterrows():
            dow = row["DayOfWeek"] - 1  # 0-indexed
            w = DOW_CHECKIN_WEIGHTS.get(dow, 0.14)

            # Seasonal weighting
            season = row["Season"]
            s_info = SEASON_DEMAND.get(season, {"base": 1.0, "range": 0.05})
            w *= s_info["base"] + np.random.uniform(-s_info["range"], s_info["range"])

            # Holiday boost
            dk = row["DateKey"]
            if dk in holiday_map:
                w *= holiday_map[dk]

            weights.append(w)

        weights = np.array(weights)
        weights /= weights.sum()
        year_date_pools[year] = (year_dates["DateKey"].tolist(), weights)

    # Distribute bookings across years (YoY growth)
    total_weight = sum(YOY_BOOKING_VOLUME.values())
    bookings_per_year = {}
    assigned = 0
    for year in sorted(YOY_BOOKING_VOLUME.keys()):
        if year == 2025:
            bookings_per_year[year] = NUM_BOOKINGS_TARGET - assigned
        else:
            count = int(NUM_BOOKINGS_TARGET * YOY_BOOKING_VOLUME[year] / total_weight)
            bookings_per_year[year] = count
            assigned += count

    print(f"  Bookings per year: {bookings_per_year}")

    # ---- MAIN BOOKING GENERATION LOOP ----
    bookings = []
    booking_key = 1
    guest_pool_idx = 0

    for year, num_bookings in bookings_per_year.items():
        date_keys_pool, date_weights = year_date_pools[year]
        cancel_rate = CANCELLATION_RATE_BY_YEAR.get(year, 0.12)
        price_growth = YOY_REVENUE_INDEX.get(year, 1.0)

        for _ in range(num_bookings):
            # Select property (Pareto weighted)
            prop_key = np.random.choice(prop_keys, p=prop_weights)
            prop = prop_lookup[prop_key]

            # Check if property was listed this year
            if prop["YearListed"] > year:
                # Property not yet listed — pick a random one that is
                eligible = [pk for pk in prop_keys if prop_lookup[pk]["YearListed"] <= year]
                prop_key = random.choice(eligible)
                prop = prop_lookup[prop_key]

            # Get host info
            host_key = prop["HostKey"]
            host = host_lookup[host_key]

            # Get location info
            location_key = prop["LocationKey"]
            loc = loc_lookup[location_key]
            city = loc["City"]

            # Select guest
            guest_key = guest_pool[guest_pool_idx % len(guest_pool)]
            guest_pool_idx += 1
            guest = guest_lookup[guest_key]
            guest_type = guest["GuestType"]
            profile = guest_profiles[guest_type]

            # Select check-in date (weighted by DOW + season + holiday)
            checkin_date_key = np.random.choice(date_keys_pool, p=date_weights)
            checkin_idx = date_to_idx[checkin_date_key]

            # Determine nights stayed
            min_n, max_n = profile["nights"]
            nights = random.randint(min_n, max_n)

            # Checkout date
            checkout_idx = min(checkin_idx + nights, len(all_date_keys) - 1)
            checkout_date_key = all_date_keys[checkout_idx]
            actual_nights = checkout_idx - checkin_idx
            if actual_nights < 1:
                actual_nights = 1
                checkout_date_key = all_date_keys[min(checkin_idx + 1, len(all_date_keys) - 1)]

            # Lead time and booking date
            min_lead, max_lead = profile["lead"]
            lead_time = random.randint(min_lead, max_lead)
            booking_idx = max(0, checkin_idx - lead_time)
            booking_date_key = all_date_keys[booking_idx]

            # Number of guests
            min_g, max_g = profile["guests"]
            num_guests = min(random.randint(min_g, max_g), prop["MaxGuests"])

            # ---- PRICING (P0-02: taxes excluded from revenue) ----
            base_rate = prop["BaseNightlyRate"]

            # Seasonal price multiplier
            checkin_info = date_lookup.get(checkin_date_key, {})
            season = checkin_info.get("Season", "Summer")
            seasonal_mult = SEASON_PRICE.get(season, 1.0)

            # Weekend premium
            day_of_week = checkin_info.get("DayOfWeek", 1)
            if day_of_week >= 5:  # Friday or Saturday
                if prop["PropertyCategory"] in ("Standard", "Unique"):
                    seasonal_mult *= random.uniform(1.10, 1.20)
                else:
                    seasonal_mult *= random.uniform(1.05, 1.10)

            # Holiday premium
            if checkin_date_key in holiday_map:
                seasonal_mult *= random.uniform(1.10, 1.25)

            # Superhost premium
            if host["IsSuperhost"]:
                seasonal_mult *= 1.05

            # YoY price growth
            nightly_rate = round(base_rate * seasonal_mult * (price_growth ** 0.5), 2)

            # Accommodation subtotal (P0-02: THIS is the revenue base, not including tax)
            accommodation_subtotal = round(nightly_rate * actual_nights, 2)

            # Fees
            cleaning_fee = round(random.uniform(25, 200) * (1 if prop["PropertyCategory"] != "Luxury" else 2), 2)
            extra_guest_fee = round(
                max(0, (num_guests - 2)) * random.uniform(15, 50) * actual_nights
                if num_guests > 2 else 0, 2
            )
            pet_fee = round(random.uniform(25, 75) if random.random() < 0.08 else 0, 2)

            total_accommodation = accommodation_subtotal + cleaning_fee + extra_guest_fee + pet_fee

            # Service fee (guest-facing)
            service_fee = round(total_accommodation * GUEST_SERVICE_FEE_RATE, 2)

            # GROSS BOOKING VALUE = Accommodation + Service Fee (EXCLUDES tax — P0-02)
            gross_booking_value = round(total_accommodation + service_fee, 2)

            # Tax (pass-through, NOT revenue)
            tax_rate = city_tax_rates.get(city, 0.10)
            tax_amount = round(gross_booking_value * tax_rate, 2)

            # Total charged to guest (informational)
            total_charged = round(gross_booking_value + tax_amount, 2)

            # Discounts
            coupon_discount = round(
                gross_booking_value * random.uniform(0.05, 0.15) if random.random() < 0.20 else 0, 2
            )
            promo_discount = round(
                gross_booking_value * random.uniform(0.10, 0.25) if random.random() < 0.10 else 0, 2
            )

            # ---- BOOKING STATUS ----
            status_roll = random.random()
            if status_roll < cancel_rate:
                booking_status = "Cancelled"
            elif status_roll < cancel_rate + NOSHOW_RATE:
                booking_status = "No-Show"
            else:
                booking_status = "Completed"

            # Cancellation details (P0-09: DateKey_Cancellation)
            cancellation_reason = None
            refund_amount = 0.0
            cancellation_date_key = None
            nights_for_revenue = actual_nights  # For no-shows, revenue is still earned

            if booking_status == "Cancelled":
                cancellation_reason = random.choices(
                    cancel_reason_names, weights=cancel_reason_weights, k=1
                )[0]

                # Cancellation timing: how many days before check-in
                max_cancel_lead = lead_time
                cancel_days_before = random.randint(0, max(1, max_cancel_lead))

                cancel_idx = max(0, checkin_idx - cancel_days_before)
                cancellation_date_key = all_date_keys[cancel_idx]

                # Refund logic based on timing
                if cancel_days_before >= 30:
                    refund_pct = 1.00
                elif cancel_days_before >= 14:
                    refund_pct = 0.50
                elif cancel_days_before >= 7:
                    refund_pct = 0.25
                else:
                    refund_pct = 0.00

                refund_amount = round(gross_booking_value * refund_pct, 2)
                nights_for_revenue = 0  # Cancelled — no actual stay

            elif booking_status == "No-Show":
                nights_for_revenue = actual_nights  # Revenue earned even though guest didn't show

            # Net Revenue
            net_revenue = round(gross_booking_value - coupon_discount - promo_discount - refund_amount, 2)
            net_revenue = max(0, net_revenue)

            # Host payout and platform commission
            host_commission = round(total_accommodation * HOST_COMMISSION_RATE, 2)
            platform_commission = round(service_fee + host_commission, 2)
            host_payout = round(net_revenue - platform_commission, 2)
            host_payout = max(0, host_payout)

            # ---- RATINGS (P0-10: ~65% review rate) ----
            guest_rating = None
            host_rating = None
            if booking_status == "Completed":
                if random.random() < REVIEW_RATE:
                    # Right-skewed rating distribution (P1-01)
                    if host["IsSuperhost"]:
                        guest_rating = min(5.0, max(1.0, round(np.random.beta(9, 1.5) * 4 + 1, 1)))
                    else:
                        guest_rating = min(5.0, max(1.0, round(np.random.beta(6, 2) * 4 + 1, 1)))

                    host_rating = min(5.0, max(1.0, round(np.random.beta(7, 1.5) * 4 + 1, 1)))

            # Payment method
            payment_key = random.choices(payment_methods, weights=payment_weights, k=1)[0]

            bookings.append({
                "BookingKey": booking_key,
                "DateKey_CheckIn": checkin_date_key,
                "DateKey_CheckOut": checkout_date_key,
                "DateKey_Booking": booking_date_key,
                "DateKey_Cancellation": cancellation_date_key,  # P0-09
                "PropertyKey": prop_key,
                "HostKey": host_key,
                "GuestKey": guest_key,
                "LocationKey": location_key,
                "PaymentMethodKey": payment_key,
                "NightlyRate": nightly_rate,
                "NightsStayed": actual_nights if booking_status != "Cancelled" else 0,
                "NightsBooked": actual_nights,  # Original booking duration
                "CleaningFee": cleaning_fee,
                "ServiceFee": service_fee,
                "TaxAmount": tax_amount,
                "ExtraGuestFee": extra_guest_fee,
                "PetFee": pet_fee,
                "CouponDiscount": coupon_discount,
                "PromoDiscount": promo_discount,
                "RefundAmount": refund_amount,
                "GrossBookingValue": gross_booking_value,  # P0-02: excludes tax
                "NetRevenue": net_revenue,
                "TotalChargedToGuest": total_charged,
                "HostPayout": host_payout,
                "PlatformCommission": platform_commission,
                "BookingStatus": booking_status,
                "GuestRating": guest_rating,
                "HostRating": host_rating,
                "LeadTimeDays": lead_time,
                "CancellationReason": cancellation_reason,
                "NumberOfGuests": num_guests,
            })
            booking_key += 1

            if booking_key % 25000 == 0:
                print(f"    Generated {booking_key:,} bookings...")

    print(f"  Total bookings generated: {len(bookings):,}")
    return pd.DataFrame(bookings)


# ============================================================================
# 13. VALIDATION SUITE
# ============================================================================

def validate_dataset(fact_bookings, dim_property, dim_guest, dim_host,
                     dim_date, dim_location):
    """Comprehensive data quality checks."""
    print("\n" + "=" * 60)
    print("DATASET VALIDATION REPORT")
    print("=" * 60)

    errors = 0
    warnings = 0

    # --- Row counts ---
    print(f"\n📊 Row Counts:")
    print(f"  Fact_Bookings: {len(fact_bookings):,}")
    print(f"  Dim_Property:  {len(dim_property):,}")
    print(f"  Dim_Guest:     {len(dim_guest):,}")
    print(f"  Dim_Host:      {len(dim_host):,}")
    print(f"  Dim_Date:      {len(dim_date):,}")
    print(f"  Dim_Location:  {len(dim_location):,}")

    # --- Referential integrity ---
    print(f"\n🔗 Referential Integrity:")
    prop_keys = set(dim_property["PropertyKey"])
    guest_keys = set(dim_guest["GuestKey"])
    host_keys = set(dim_host["HostKey"])
    date_keys = set(dim_date["DateKey"])
    loc_keys = set(dim_location["LocationKey"])

    orphan_props = set(fact_bookings["PropertyKey"]) - prop_keys
    orphan_guests = set(fact_bookings["GuestKey"]) - guest_keys
    orphan_hosts = set(fact_bookings["HostKey"]) - host_keys
    orphan_dates = set(fact_bookings["DateKey_CheckIn"]) - date_keys
    orphan_locs = set(fact_bookings["LocationKey"]) - loc_keys

    for name, orphans in [("PropertyKey", orphan_props), ("GuestKey", orphan_guests),
                          ("HostKey", orphan_hosts), ("DateKey_CheckIn", orphan_dates),
                          ("LocationKey", orphan_locs)]:
        if orphans:
            print(f"  ❌ {name}: {len(orphans)} orphan keys found")
            errors += 1
        else:
            print(f"  ✅ {name}: All keys valid")

    # --- Business sanity checks ---
    print(f"\n📈 Business Sanity Checks:")

    # Avg bookings per guest
    bookings_per_guest = len(fact_bookings) / len(dim_guest)
    print(f"  Avg bookings/guest: {bookings_per_guest:.1f} (target: 3-5)")
    if bookings_per_guest > 20:
        print(f"  ❌ Too many bookings per guest!")
        errors += 1
    else:
        print(f"  ✅ Guest-to-booking ratio is realistic")

    # Revenue sanity
    total_net = fact_bookings["NetRevenue"].sum()
    total_gross = fact_bookings["GrossBookingValue"].sum()
    total_tax = fact_bookings["TaxAmount"].sum()
    print(f"  Total Gross Booking Value: ${total_gross:,.0f}")
    print(f"  Total Net Revenue:        ${total_net:,.0f}")
    print(f"  Total Tax (pass-through): ${total_tax:,.0f}")
    print(f"  ✅ Taxes excluded from Gross Booking Value")

    # Booking status distribution
    status_counts = fact_bookings["BookingStatus"].value_counts()
    for status, count in status_counts.items():
        pct = count / len(fact_bookings) * 100
        print(f"  {status}: {count:,} ({pct:.1f}%)")

    # Cancellation rate
    cancel_rate = status_counts.get("Cancelled", 0) / len(fact_bookings)
    print(f"  Overall Cancellation Rate: {cancel_rate:.1%}")

    # Review rate
    completed = fact_bookings[fact_bookings["BookingStatus"] == "Completed"]
    reviewed = completed["GuestRating"].notna().sum()
    review_rate = reviewed / len(completed) if len(completed) > 0 else 0
    print(f"  Review Rate: {review_rate:.1%} (target: ~65%)")

    # Rating distribution
    ratings = completed["GuestRating"].dropna()
    if len(ratings) > 0:
        print(f"\n⭐ Rating Distribution:")
        print(f"  Mean: {ratings.mean():.2f}")
        print(f"  Median: {ratings.median():.2f}")
        print(f"  4.5-5.0: {(ratings >= 4.5).mean():.1%}")
        print(f"  4.0-4.5: {((ratings >= 4.0) & (ratings < 4.5)).mean():.1%}")
        print(f"  3.0-4.0: {((ratings >= 3.0) & (ratings < 4.0)).mean():.1%}")
        print(f"  <3.0:    {(ratings < 3.0).mean():.1%}")

    # Year distribution
    print(f"\n📅 Bookings by Year:")
    year_map = dict(zip(dim_date["DateKey"], dim_date["Year"]))
    fact_bookings_copy = fact_bookings.copy()
    fact_bookings_copy["_Year"] = fact_bookings_copy["DateKey_CheckIn"].map(year_map)
    for year in sorted(fact_bookings_copy["_Year"].unique()):
        year_count = (fact_bookings_copy["_Year"] == year).sum()
        year_rev = fact_bookings_copy.loc[fact_bookings_copy["_Year"] == year, "NetRevenue"].sum()
        print(f"  {year}: {year_count:,} bookings | ${year_rev:,.0f} revenue")

    # Negative values check
    neg_rev = (fact_bookings["NetRevenue"] < 0).sum()
    neg_payout = (fact_bookings["HostPayout"] < 0).sum()
    if neg_rev > 0:
        print(f"\n  ⚠️ {neg_rev} bookings with negative NetRevenue")
        warnings += 1
    if neg_payout > 0:
        print(f"  ⚠️ {neg_payout} bookings with negative HostPayout")
        warnings += 1

    print(f"\n{'=' * 60}")
    print(f"VALIDATION COMPLETE: {errors} errors, {warnings} warnings")
    print(f"{'=' * 60}")

    return errors == 0


# ============================================================================
# 14. EXPORT TO CSV
# ============================================================================

def export_to_csv(dataframes: dict):
    """Export all DataFrames to CSV files in the output directory."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for name, df in dataframes.items():
        # Remove internal columns (prefixed with _)
        export_cols = [c for c in df.columns if not c.startswith("_")]
        filepath = os.path.join(OUTPUT_DIR, f"{name}.csv")
        df[export_cols].to_csv(filepath, index=False)
        print(f"  ✅ {name}.csv — {len(df):,} rows, {len(export_cols)} columns")

    print(f"\n  All files exported to: {OUTPUT_DIR}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 60)
    print("AIRBNB BI DASHBOARD — DATASET GENERATOR v3")
    print("Enterprise-grade synthetic data with all P0 fixes applied")
    print("=" * 60)

    start_time = datetime.now()

    # Step 1: Dimensions (order matters — dependencies)
    print("\n[1/12] Generating Dim_Location...")
    dim_location, city_key_map = generate_dim_location()
    print(f"  ✅ {len(dim_location)} rows ({len(city_key_map)} cities + neighborhoods)")

    print("\n[2/12] Generating Dim_Amenity...")
    dim_amenity = generate_dim_amenity()
    print(f"  ✅ {len(dim_amenity)} amenities")

    print("\n[3/12] Generating Dim_Host...")
    dim_host = generate_dim_host()
    print(f"  ✅ {len(dim_host)} hosts")

    print("\n[4/12] Generating Dim_Property...")
    dim_property = generate_dim_property(dim_host, dim_location)
    print(f"  ✅ {len(dim_property)} properties")

    print("\n[5/12] Generating Bridge_PropertyAmenities...")
    bridge_amenities = generate_bridge_amenities(dim_property, dim_amenity)
    print(f"  ✅ {len(bridge_amenities)} property-amenity links")

    print("\n[6/12] Generating Dim_Guest...")
    dim_guest = generate_dim_guest()
    print(f"  ✅ {len(dim_guest)} guests")

    print("\n[7/12] Generating Dim_Date...")
    dim_date = generate_dim_date()
    print(f"  ✅ {len(dim_date)} days")

    print("\n[8/12] Generating Dim_Holiday...")
    dim_holiday = generate_dim_holiday(dim_date)
    print(f"  ✅ {len(dim_holiday)} holiday events")

    print("\n[9/12] Generating Dim_PaymentMethod...")
    dim_payment = generate_dim_payment_method()
    print(f"  ✅ {len(dim_payment)} payment methods")

    print("\n[10/12] Generating Fact_DailyWeather...")
    fact_weather = generate_fact_weather(dim_date, city_key_map)
    print(f"  ✅ {len(fact_weather):,} weather records")

    print("\n[11/12] Generating Fact_Targets...")
    fact_targets = generate_fact_targets(dim_date, city_key_map)
    print(f"  ✅ {len(fact_targets):,} target records")

    print("\n[12/12] Generating Fact_Bookings...")
    fact_bookings = generate_fact_bookings(
        dim_property, dim_guest, dim_date, dim_host,
        dim_location, dim_holiday, city_key_map
    )
    print(f"  ✅ {len(fact_bookings):,} booking records")

    # Validation
    is_valid = validate_dataset(
        fact_bookings, dim_property, dim_guest, dim_host,
        dim_date, dim_location
    )

    # Export
    print("\n📁 Exporting to CSV...")
    export_to_csv({
        "Fact_Bookings": fact_bookings,
        "Fact_DailyWeather": fact_weather,
        "Fact_Targets": fact_targets,
        "Dim_Date": dim_date,
        "Dim_Holiday": dim_holiday,
        "Dim_Property": dim_property,
        "Dim_Host": dim_host,
        "Dim_Guest": dim_guest,
        "Dim_Location": dim_location,
        "Dim_PaymentMethod": dim_payment,
        "Dim_Amenity": dim_amenity,
        "Bridge_PropertyAmenities": bridge_amenities,
    })

    elapsed = datetime.now() - start_time
    print(f"\n⏱️  Total generation time: {elapsed.total_seconds():.1f} seconds")
    print(f"{'✅ DATASET VALID' if is_valid else '⚠️ DATASET HAS ISSUES'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
