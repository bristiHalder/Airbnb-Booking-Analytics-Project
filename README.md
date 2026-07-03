# Airbnb Booking Analytics Project

> **An end-to-end data analytics project analyzing 150,000+ booking transactions across 15 global markets. Designed to demonstrate core data analysis skills including dimensional data modeling, SQL querying, KPI framework design, and executive reporting.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-003B57?style=for-the-badge&logo=postgresql&logoColor=white)
![Data Modeling](https://img.shields.io/badge/Data%20Modeling-00A4EF?style=for-the-badge)

---

## 1. Project Overview

This project is a comprehensive data analytics solution designed to evaluate booking performance from 2022 to 2025. I built this project to analyze Airbnb booking data and generate business insights through data modeling, analytical queries, KPI design, and executive dashboards.

The final outcome is a fully functional analytical model built on 150,000 booking transactions, complemented by a series of executive dashboards that monitor revenue, occupancy, market trends, and guest behavior across 15 global cities.

---

## 2. Business Scenario

This project simulates an analytics solution for a global short-term rental platform similar to Airbnb. To maintain profitability, optimize operations, and ensure sustainable growth, the business needs clear visibility into market trends, seasonal demand fluctuations, and listing performance.

This project simulates an internal analytics system that helps business stakeholders track revenue generation, understand why bookings are canceled, identify the most popular property types, and compare performance across different regions. By transforming raw booking data into structured insights, this solution supports data-driven strategic decision-making.

---

## 3. Project Objectives

* **Analyze booking performance** and occupancy rates across different property categories
* **Monitor revenue trends** and evaluate year-over-year financial performance
* **Compare market performance** across 15 global cities to identify high-growth regions
* **Evaluate guest behavior**, including booking lead times, travel segments, and cancellation reasons
* **Track operational KPIs** to support business decision-making and strategy

---

## 4. Tech Stack

* **Python** (Synthetic Data Generation & Processing)
* **Pandas & NumPy** (Data Manipulation & Cleaning)
* **SQL** (Analytical Queries & Metric Aggregation)
* **Dimensional Data Modeling** (Star Schema Design)
* **Business Intelligence** (Dashboard Design & Presentation)
* **Git** (Version Control)

---

## 5. Project Workflow

The project follows a typical analytics workflow:

1. **Generate and prepare** synthetic booking data.
2. **Model the data** using a dimensional star schema.
3. **Perform analytical queries** to calculate business KPIs.
4. **Build executive dashboards** for performance monitoring.
5. **Derive business insights** to support decision-making.

---

## 6. Dataset Overview

I utilized a Python script to generate a realistic, synthetically structured dataset containing booking transactions from January 2022 to December 2025. 

| Metric | Detail |
|---|---|
| **Total Records** | 150,000 Booking Transactions |
| **Time Period** | 4 Years (Jan 2022 – Dec 2025) |
| **Number of Tables** | 12 (3 Fact Tables, 9 Dimension/Bridge Tables) |
| **Key Entities** | Guests, Hosts, Properties, Locations, Bookings |
| **Geographic Scope**| 15 Cities across 6 Global Regions |

---

## 7. Data Model

To efficiently query and analyze the data, I structured it using a **Kimball Star Schema**.

```text
                    ┌──────────────┐
                    │  Dim_Date    │
                    └──────┬───────┘
                           │
    ┌──────────┐    ┌──────┴───────┐    ┌──────────────┐
    │Dim_Guest │────│Fact_Bookings │────│ Dim_Property │
    └──────────┘    └──────┬───────┘    └──────────────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
    ┌─────────┴──┐  ┌──────┴──────┐  ┌──┴────────────┐
    │  Dim_Host  │  │Dim_Location │  │Dim_PaymentMeth│
    └────────────┘  └─────────────┘  └───────────────┘
```

This dimensional model organizes the business process into facts (measurable events like booking transactions) and dimensions (descriptive context like dates, guests, and properties). This structure is highly optimized for analytical querying, allowing for fast aggregations, intuitive data exploration, and simple table joins when calculating complex KPIs.

---

## 8. Dashboard Preview

The dashboards are built on top of the analytical data model and are intended to support business users through KPI monitoring, trend analysis, and market-level insights.

### Executive Overview
Provides a high-level summary of total revenue, booking volumes, ADR (Average Daily Rate), and year-over-year growth, alongside regional performance highlights.
![Executive Overview](screenshots/executive-overview.png)

### Property Analytics
Analyzes listing performance by comparing occupancy rates, revenue generation, booking volumes, and guest ratings across different property categories.
![Property Analytics](screenshots/property-analytics.png)

### Revenue Analytics
Breaks down revenue composition, tracking gross booking value, platform discounts, refund rates, payment methods, and seasonal financial trends.
![Revenue Analytics](screenshots/revenue-analytics.png)

### Guest Analytics
Segments guest demographics and tracks booking behaviors, cancellation reasons, rating distributions, and travel segments (e.g., Business vs. Leisure).
![Guest Analytics](screenshots/guest-analytics.png)

### Location Analytics
Benchmarks market performance across 15 cities, comparing regional booking demand, average nightly rates, and overall revenue contribution.
![Location Analytics](screenshots/location-analytics.png)

---

## 9. Key Business KPIs

The project tracks several core business metrics essential for analyzing hospitality platform performance:

* **Net Revenue:** Total earnings after subtracting platform discounts and guest refunds.
* **Gross Booking Value (GBV):** The total monetary value of all bookings processed.
* **Average Daily Rate (ADR):** The average revenue earned per occupied room-night.
* **Occupancy Rate:** The percentage of available nights that were successfully booked.
* **Booking Completion Rate:** The percentage of bookings that were completed without cancellation.
* **Cancellation Rate:** The percentage of bookings canceled prior to the check-in date.
* **Guest Satisfaction:** Average rating (out of 5.0) provided by guests post-stay.

---

## 10. Business Questions Answered

The analytical queries and dashboards were designed to answer specific business questions, including:

* Which global cities and regions generate the highest net revenue?
* What are the most profitable property categories (e.g., Luxury vs. Standard)?
* How do seasonal trends impact occupancy and booking volumes?
* What are the primary reasons guests cancel their bookings, and how does lead time affect cancellations?
* How does the Average Daily Rate (ADR) compare across different geographic markets?
* Which guest segments contribute the most to the overall revenue?

---

## 11. Repository Structure

```text
Airbnb-Analytics-Project/
├── dataset/                          # Generated analytical data model files
│   ├── Fact_Bookings.csv             # 150K booking transactions
│   ├── Dim_Property.csv              # Property listing attributes
│   ├── Dim_Location.csv              # Market geography details
│   └── ...                           # (9 other fact/dim tables)
├── analytics/                        # SQL queries for KPIs and business insights
│   ├── revenue_analysis.sql          # Revenue trends and financial metrics
│   ├── occupancy_analysis.sql        # Utilization and day-of-week patterns
│   ├── guest_analysis.sql            # Guest segmentation and behavior
│   └── market_analysis.sql           # Regional benchmarking and city metrics
├── screenshots/                      # Dashboard preview images
│   ├── executive-overview.png
│   ├── property-analytics.png
│   ├── revenue-analytics.png
│   ├── guest-analytics.png
│   └── location-analytics.png
├── generate_airbnb_dataset.py        # Python script for synthetic data generation
├── DATA_DICTIONARY.md                # Schema and column documentation
└── README.md                         # Main project documentation
```

---

## 12. Future Improvements

* Build interactive filtering for deeper drill-downs across multiple dimensions
* Automate the data extraction and transformation pipeline
* Migrate the dataset to a cloud data warehouse (e.g., Snowflake or Google BigQuery)
* Add real-time reporting capabilities for dynamic KPI monitoring
