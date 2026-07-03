# Airbnb Executive BI Dashboard — Data Dictionary

## Star Schema Overview

| # | Table | Type | Rows | Grain | Purpose |
|---|---|---|---|---|---|
| 1 | **Fact_Bookings** | Transaction Fact | 150,000 | One row per booking | Core transactional data |
| 2 | **Fact_DailyWeather** | Periodic Snapshot | 21,915 | One row per city per day | Weather conditions |
| 3 | **Fact_Targets** | Periodic Snapshot | 720 | One row per city per month | Business targets |
| 4 | **Dim_Date** | Dimension | 1,461 | One row per calendar day | Calendar (2022-2025) |
| 5 | **Dim_Holiday** | Dimension | 56 | One row per holiday event | Holiday demand weights |
| 6 | **Dim_Property** | Dimension | 500 | One row per listing | Property attributes |
| 7 | **Dim_Host** | Dimension | 200 | One row per host | Host profiles |
| 8 | **Dim_Guest** | Dimension | 30,000 | One row per guest | Guest profiles |
| 9 | **Dim_Location** | Dimension | 75 | One row per city/neighborhood | Geography |
| 10 | **Dim_PaymentMethod** | Dimension | 7 | One row per payment type | Payment categories |
| 11 | **Dim_Amenity** | Dimension | 29 | One row per amenity | Amenity reference |
| 12 | **Bridge_PropertyAmenities** | Bridge | 4,963 | One row per property-amenity | M:M relationship |

---

## Fact_Bookings

**Grain**: One row = one booking transaction.

| Column | Data Type | Nullable | FK → | Description | Business Rule |
|---|---|---|---|---|---|
| BookingKey | INT | No | PK | Unique booking identifier | Sequential |
| DateKey_CheckIn | INT | No | Dim_Date | Check-in date | Active date relationship |
| DateKey_CheckOut | INT | No | Dim_Date | Check-out date | Inactive relationship |
| DateKey_Booking | INT | No | Dim_Date | Date booking was made | Inactive relationship |
| DateKey_Cancellation | INT | Yes | Dim_Date | Date of cancellation | NULL if not cancelled; inactive relationship |
| PropertyKey | INT | No | Dim_Property | Property booked | |
| HostKey | INT | No | Dim_Host | Host of the property | |
| GuestKey | INT | No | Dim_Guest | Guest who booked | |
| LocationKey | INT | No | Dim_Location | Property neighborhood | |
| PaymentMethodKey | INT | No | Dim_PaymentMethod | Payment method used | |
| NightlyRate | DECIMAL | No | — | Rate per night charged | BaseRate × seasonal × growth multipliers |
| NightsStayed | INT | No | — | Actual nights stayed | 0 for cancelled bookings |
| NightsBooked | INT | No | — | Original booking duration | Always ≥ 1 |
| CleaningFee | DECIMAL | No | — | One-time cleaning charge | $25–$400 based on category |
| ServiceFee | DECIMAL | No | — | Guest-facing platform fee | ~14% of accommodation subtotal |
| TaxAmount | DECIMAL | No | — | Occupancy/tourism taxes | Pass-through; NOT revenue |
| ExtraGuestFee | DECIMAL | No | — | Fee for guests beyond base | $0 if ≤ 2 guests |
| PetFee | DECIMAL | No | — | One-time pet charge | $0 or $25–$75 (~8% of bookings) |
| CouponDiscount | DECIMAL | No | — | Coupon discount applied | $0 or 5–15% (~20% of bookings) |
| PromoDiscount | DECIMAL | No | — | Promotional discount | $0 or 10–25% (~10% of bookings) |
| RefundAmount | DECIMAL | No | — | Refund for cancellation | Based on cancellation timing |
| GrossBookingValue | DECIMAL | No | — | Revenue before discounts/refunds | Accommodation + ServiceFee (EXCLUDES tax) |
| NetRevenue | DECIMAL | No | — | Final revenue | GrossBookingValue − Discounts − Refunds |
| TotalChargedToGuest | DECIMAL | No | — | What the guest paid | GrossBookingValue + TaxAmount |
| HostPayout | DECIMAL | No | — | Host's share | NetRevenue − PlatformCommission |
| PlatformCommission | DECIMAL | No | — | Airbnb's cut | ServiceFee + HostCommission |
| BookingStatus | TEXT | No | — | Booking outcome | Completed (86%) / Cancelled (12%) / No-Show (2%) |
| GuestRating | DECIMAL | Yes | — | Guest's rating 1.0–5.0 | NULL if cancelled, no-show, or no review (~35%) |
| HostRating | DECIMAL | Yes | — | Host's rating of guest | NULL if cancelled, no-show, or no review |
| LeadTimeDays | INT | No | — | Days from booking to check-in | Varies by guest type (1–60) |
| CancellationReason | TEXT | Yes | — | Reason if cancelled | NULL if completed/no-show |
| NumberOfGuests | INT | No | — | Guests in the booking | 1–16 based on property capacity |

**Revenue Formula**:
```
AccommodationSubtotal = (NightlyRate × NightsBooked) + CleaningFee + ExtraGuestFee + PetFee
ServiceFee = AccommodationSubtotal × 0.14
GrossBookingValue = AccommodationSubtotal + ServiceFee  ← EXCLUDES tax
TaxAmount = GrossBookingValue × CityTaxRate  ← Pass-through, not revenue
NetRevenue = GrossBookingValue − CouponDiscount − PromoDiscount − RefundAmount
```

---

## Fact_DailyWeather

**Grain**: One row per city per calendar day.

| Column | Data Type | Nullable | FK → | Description |
|---|---|---|---|---|
| WeatherKey | INT | No | PK | Surrogate key |
| DateKey | INT | No | Dim_Date | Calendar date |
| LocationKey | INT | No | Dim_Location | City (city-level row where Neighborhood = 'All') |
| WeatherCondition | TEXT | No | — | Sunny / Partly Cloudy / Cloudy / Rain / Snow / Storm |
| TemperatureCelsius | DECIMAL | No | — | Daily average temperature |
| RainfallMM | DECIMAL | No | — | Daily rainfall (0 if none) |
| SnowfallCM | DECIMAL | No | — | Daily snowfall (0 if none) |
| HumidityPct | INT | No | — | Relative humidity % |

---

## Fact_Targets

**Grain**: One row per city per month (pivoted — one column per metric).

| Column | Data Type | Nullable | FK → | Description |
|---|---|---|---|---|
| TargetKey | INT | No | PK | Surrogate key |
| MonthDateKey | INT | No | Dim_Date | 1st of month → Dim_Date |
| LocationKey | INT | No | Dim_Location | City (city-level row) |
| RevenueTarget | DECIMAL | No | — | Monthly revenue target ($) |
| BookingTarget | INT | No | — | Monthly booking count target |
| OccupancyTarget | DECIMAL | No | — | Monthly occupancy rate target (0–1) |
| RatingTarget | DECIMAL | No | — | Monthly average rating target |

---

## Dim_Date

**Grain**: One row per calendar day (Jan 1, 2022 – Dec 31, 2025).

| Column | Data Type | Sort By | Description |
|---|---|---|---|
| DateKey | INT | — | YYYYMMDD integer (PK) |
| Date | DATE | — | Actual date value |
| Year | INT | — | Calendar year |
| Quarter | INT | — | 1–4 |
| QuarterLabel | TEXT | Quarter | "Q1 2022" format |
| Month | INT | — | 1–12 |
| MonthName | TEXT | MonthSort | Full month name |
| MonthShort | TEXT | MonthSort | 3-letter abbreviation |
| MonthSort | INT | — | Sort key for month columns |
| Week | INT | — | ISO week number |
| DayOfMonth | INT | — | 1–31 |
| DayOfWeek | INT | — | 1=Mon, 7=Sun |
| DayName | TEXT | DaySort | Full day name |
| DaySort | INT | — | Sort key for day columns |
| IsWeekend | BOOL | — | TRUE for Sat/Sun |
| IsBusinessDay | BOOL | — | Mon–Fri AND not a holiday |
| Season | TEXT | SeasonSort | Northern hemisphere convention |
| SeasonSort | INT | — | 1=Winter, 2=Spring, 3=Summer, 4=Fall |
| FiscalYear | INT | — | Same as calendar year (Jan=Q1) |
| FiscalQuarter | INT | — | Same as calendar quarter |
| YearMonth | TEXT | — | "2024-06" format (sort-friendly) |

> **Note**: Season follows Northern Hemisphere convention. For Southern Hemisphere cities (Sydney, Cape Town, Bali), use the `Local Season` DAX measure.

---

## Dim_Property

| Column | Data Type | Description |
|---|---|---|
| PropertyKey | INT | PK |
| PropertyName | TEXT | Display name |
| PropertyType | TEXT | 18 types (Studio, Apartment, Villa, Castle, etc.) |
| PropertyCategory | TEXT | Standard / Unique / Premium / Luxury |
| RoomType | TEXT | Entire Home / Private Room / Shared Room / Hotel Room |
| MaxGuests | INT | Maximum guest capacity |
| Bedrooms | INT | Number of bedrooms |
| Bathrooms | INT | Number of bathrooms |
| BaseNightlyRate | DECIMAL | Base rate before seasonal adjustments |
| PriceCategory | TEXT | Budget / Mid-Range / Upscale / Luxury |
| YearListed | INT | Year the listing was created (2018–2024) |
| CurrentPropertyRating | DECIMAL | Rating as of Dec 2025 (snapshot — see note) |
| TotalReviewsAsOf | INT | Review count as of Dec 2025 (snapshot) |
| DaysAvailablePerYear | INT | Days the property is available annually |
| HostKey | INT | FK → Dim_Host (reference only — DO NOT create active relationship) |
| LocationKey | INT | FK → Dim_Location (reference only) |

> **Snapshot Note**: `CurrentPropertyRating` and `TotalReviewsAsOf` are end-of-period snapshots. In production, these would use SCD Type 2 to track changes over time.

---

## Dim_Host

| Column | Data Type | Description |
|---|---|---|
| HostKey | INT | PK |
| HostName | TEXT | Display name |
| JoinDate | DATE | Date host joined the platform |
| IsSuperhost | BOOL | Superhost status (~25% of hosts) |
| TotalListings | INT | Number of properties managed |
| ResponseRate | DECIMAL | Inquiry response rate (0–1) |
| AcceptanceRate | DECIMAL | Booking request acceptance rate (0–1) |
| AvgResponseTimeHrs | DECIMAL | Average response time in hours |
| HostCancellationRate | DECIMAL | Host-initiated cancellation rate |
| AvgReviewResponseDays | DECIMAL | Average days to respond to reviews |
| VerificationStatus | TEXT | Verified / Pending / Not Verified |

> **Dynamic Attributes**: `YearsAsHost` and `HostTier` are NOT stored — calculate in DAX using `JoinDate` vs selected year.

---

## Dim_Guest

| Column | Data Type | Description |
|---|---|---|
| GuestKey | INT | PK |
| GuestName | TEXT | Display name |
| GuestType | TEXT | Solo / Couple / Family / Group / Business |
| TravelSegment | TEXT | Explorer / Frequent / Business / Family / Luxury / Weekend Traveler |
| Country | TEXT | Guest's home country |
| AgeGroup | TEXT | 18-24, 25-34, 35-44, 45-54, 55+ |
| FirstBookingDate | DATE | Date of first booking on platform |

> **No Stored Aggregates**: `TotalBookings`, `LifetimeSpend`, and `MembershipTier` are NOT stored — calculate dynamically in DAX to ensure correctness across time filters.

---

## Dim_Location

| Column | Data Type | Description |
|---|---|---|
| LocationKey | INT | PK |
| City | TEXT | City name (15 cities) |
| Country | TEXT | Country name |
| CountryCode | TEXT | ISO country code |
| Region | TEXT | North America / Europe / Asia Pacific / Middle East / Africa / Latin America |
| Neighborhood | TEXT | Neighborhood name OR 'All' for city-level rows |
| Latitude | DECIMAL | Geographic latitude |
| Longitude | DECIMAL | Geographic longitude |
| MarketTier | TEXT | Tier 1 / Tier 2 |
| CityPopulationTier | INT | 1 or 2 |
| Hemisphere | TEXT | N (Northern) / S (Southern) |

> **Dual Grain**: Rows with `Neighborhood = 'All'` are city-level aggregates used by Fact_DailyWeather and Fact_Targets. Rows with specific neighborhoods are used by Fact_Bookings.
