# Fuel Data File Setup

## File Status

### Current Files:
1. **`fuel-prices-for-be-assessment.csv`** (Client's file)
   - Location: Project root
   - Size: 564KB
   - Rows: 8,153 fuel stations
   - Format: Has Address, City, State, Retail Price
   - Missing: Latitude/Longitude coordinates

2. **`route_optimizer/data/fuel_prices.csv`** (Sample file I created)
   - Location: `route_optimizer/data/`
   - Size: 359 bytes
   - Rows: 5 sample stations
   - Format: Has latitude, longitude, price
   - Purpose: Quick testing only

## Which File to Use?

**You should use the CLIENT'S file** (`fuel-prices-for-be-assessment.csv`) because:
- ✅ It has 8,153 real fuel stations (vs 5 samples)
- ✅ It's the actual data provided by the client
- ✅ Much better coverage for route optimization

## Problem: Missing Coordinates

The client's file doesn't have latitude/longitude, which are required for the algorithm.

## Solution Options:

### Option 1: Preprocess the Client's File (Recommended)
Run the preprocessing script to add coordinates:

```bash
python preprocess_fuel_data.py
```

This will:
- Read `fuel-prices-for-be-assessment.csv`
- Geocode addresses to get coordinates
- Save processed file to `route_optimizer/data/fuel_prices.csv`

**Note:** This takes 1-2 hours because it geocodes 8,000+ addresses (1 request/second limit on free geocoding API).

### Option 2: Use Sample File for Testing
For quick testing/demo, you can use the sample file:
- Already has coordinates
- Works immediately
- Only 5 stations (limited coverage)

### Option 3: Use Pre-processed Version
If you have a pre-processed version with coordinates, place it at:
- `route_optimizer/data/fuel_prices.csv`

## Current Code Behavior

The code now:
1. **First tries** to use `fuel-prices-for-be-assessment.csv` (client's file)
2. **Falls back** to `route_optimizer/data/fuel_prices.csv` if client's file not found
3. **Checks for coordinates** - if missing, shows error with instructions

## For Your Demo/Submission

**Recommendation:**
- For the Loom video: Use the sample file (works immediately, 5 stations)
- For final submission: Include the client's file and mention that preprocessing is needed for full dataset

Or if you have time:
- Preprocess the client's file overnight
- Use the full dataset for the demo

## Quick Test

To test with sample data (5 stations):
```bash
# Sample file already exists at route_optimizer/data/fuel_prices.csv
# Just make sure fuel-prices-for-be-assessment.csv is NOT in project root
# Or the code will try to use it (and fail without coordinates)
```

To use client's file:
```bash
# Ensure fuel-prices-for-be-assessment.csv is in project root
# Run preprocessing (takes time)
python preprocess_fuel_data.py
```

