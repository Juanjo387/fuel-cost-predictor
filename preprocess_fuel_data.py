#!/usr/bin/env python3
"""
Preprocess fuel prices CSV to add latitude/longitude coordinates.

WHY THIS SCRIPT IS NEEDED:
The client's CSV file (fuel-prices-for-be-assessment.csv) contains:
- Address, City, State, Retail Price
- BUT NO latitude/longitude coordinates

The route optimization algorithm REQUIRES coordinates to:
1. Calculate distances between stations and route points
2. Find stations along the route
3. Determine optimal fuel stop locations

This script geocodes addresses to add the missing coordinates.

USAGE:
    python preprocess_fuel_data.py

NOTE: This takes 1-2 hours for 8,000+ addresses due to API rate limits (1 req/sec).
The script will update the CSV file in-place with coordinates.
"""
import pandas as pd
import requests
import time
from pathlib import Path

def geocode_address(address, city, state):
    """Geocode an address using Nominatim (free OpenStreetMap service)."""
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': f"{address}, {city}, {state}, USA",
            'format': 'json',
            'limit': 1
        }
        headers = {
            'User-Agent': 'FuelPriceOptimizer/1.0'  # Required by Nominatim
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data and len(data) > 0:
            return float(data[0]['lat']), float(data[0]['lon'])
        return None, None
    except Exception as e:
        print(f"Error geocoding {address}, {city}, {state}: {e}")
        return None, None

def preprocess_csv(csv_file):
    """
    Add latitude/longitude coordinates to the fuel prices CSV file.
    Updates the file in-place.
    """
    print("=" * 70)
    print("FUEL PRICES CSV PREPROCESSOR")
    print("=" * 70)
    print(f"Reading {csv_file}...")
    
    df = pd.read_csv(csv_file, quotechar='"', skipinitialspace=True)
    print(f"Loaded {len(df)} rows")
    print(f"Columns: {list(df.columns)}")
    
    # Check if coordinates already exist
    if 'latitude' in df.columns and 'longitude' in df.columns:
        existing_coords = df[['latitude', 'longitude']].notna().all(axis=1).sum()
        if existing_coords == len(df):
            print(f"\n✓ File already has coordinates for all {len(df)} rows!")
            print("No preprocessing needed.")
            return
        else:
            print(f"\n⚠ File has coordinates for {existing_coords}/{len(df)} rows")
            print("Will geocode missing addresses...")
    
    # Get unique addresses to geocode (avoid duplicate geocoding)
    unique_addresses = df[['Address', 'City', 'State']].drop_duplicates()
    print(f"\nFound {len(unique_addresses)} unique addresses to geocode")
    
    # Check which ones already have coordinates
    if 'latitude' in df.columns and 'longitude' in df.columns:
        # Create a map of existing coordinates
        existing_map = {}
        for idx, row in df.iterrows():
            if pd.notna(row.get('latitude')) and pd.notna(row.get('longitude')):
                key = (str(row['Address']), str(row['City']), str(row['State']))
                existing_map[key] = (row['latitude'], row['longitude'])
        
        print(f"Found {len(existing_map)} addresses with existing coordinates")
    else:
        existing_map = {}
        df['latitude'] = None
        df['longitude'] = None
    
    # Ensure required fields exist before geocoding
    if 'price' not in df.columns:
        df['price'] = df['Retail Price']
    
    if 'address' not in df.columns:
        df['address'] = df['Address'].astype(str) + ', ' + df['City'].astype(str) + ', ' + df['State'].astype(str)
    
    if 'name' not in df.columns:
        df['name'] = df.get('Truckstop Name', 'Unknown')
    
    # Geocode addresses
    geocode_map = existing_map.copy()
    total = len(unique_addresses)
    new_geocodes = 0
    addresses_processed = 0
    
    print("\nStarting geocoding (this will take a while due to rate limits)...")
    print("Progress updates and saves every 10 addresses\n")
    
    for idx, (_, row) in enumerate(unique_addresses.iterrows(), 1):
        address = str(row['Address'])
        city = str(row['City'])
        state = str(row['State'])
        key = (address, city, state)
        
        # Skip if already geocoded
        if key in geocode_map:
            continue
        
        # Geocode the address
        lat, lon = geocode_address(address, city, state)
        if lat and lon:
            geocode_map[key] = (lat, lon)
            new_geocodes += 1
        
        addresses_processed += 1
        
        # Update dataframe with new coordinates and save every 10 addresses
        if addresses_processed % 10 == 0 or idx == total:
            # Add coordinates to dataframe
            def get_coords(row):
                key = (str(row['Address']), str(row['City']), str(row['State']))
                return geocode_map.get(key, (None, None))
            
            coords = df.apply(get_coords, axis=1)
            df['latitude'] = [c[0] for c in coords]
            df['longitude'] = [c[1] for c in coords]
            
            # Save progress to file
            df.to_csv(csv_file, index=False)
            
            # Count progress
            df_with_coords = df.dropna(subset=['latitude', 'longitude'])
            progress_pct = (idx * 100) // total if total > 0 else 0
            
            print(f"Progress: {idx}/{total} ({progress_pct}%) - "
                  f"Geocoded {new_geocodes} new addresses - "
                  f"Saved {len(df_with_coords)} rows with coordinates ✓")
        
        # Be respectful to free API (1 request per second)
        time.sleep(1)
    
    print(f"\n✓ Successfully geocoded {new_geocodes} new addresses")
    print(f"✓ Total addresses with coordinates: {len(geocode_map)}")
    
    # Final update to ensure all coordinates are in dataframe
    def get_coords(row):
        key = (str(row['Address']), str(row['City']), str(row['State']))
        return geocode_map.get(key, (None, None))
    
    coords = df.apply(get_coords, axis=1)
    df['latitude'] = [c[0] for c in coords]
    df['longitude'] = [c[1] for c in coords]
    
    # Count rows with coordinates
    df_with_coords = df.dropna(subset=['latitude', 'longitude'])
    rows_without_coords = len(df) - len(df_with_coords)
    
    print(f"\nFinal dataset:")
    print(f"  - Rows with coordinates: {len(df_with_coords)}")
    if rows_without_coords > 0:
        print(f"  - Rows without coordinates (will be excluded): {rows_without_coords}")
    
    # Final save
    df.to_csv(csv_file, index=False)
    print(f"\n✓ Final file saved: {csv_file}")
    print("=" * 70)
    print("Done! The CSV file now has coordinates and is ready to use.")
    print("=" * 70)

if __name__ == '__main__':
    # File is now in route_optimizer/data/ folder
    csv_file = Path(__file__).parent / 'route_optimizer' / 'data' / 'fuel-prices-for-be-assessment.csv'
    
    if not csv_file.exists():
        print(f"❌ Error: Input file not found: {csv_file}")
        print(f"\nExpected location: {csv_file.absolute()}")
        exit(1)
    
    print(f"\nProcessing: {csv_file.absolute()}\n")
    preprocess_csv(csv_file)

