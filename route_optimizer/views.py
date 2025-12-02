import math
import requests
import logging
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import pandas as pd
from pathlib import Path

# Set up logging
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def load_fuel_prices():
    """Load fuel prices from CSV file."""
    logger.info("=" * 60)
    logger.info("STEP 1: Loading fuel prices from CSV")
    logger.info("=" * 60)
    
    csv_path = Path(__file__).parent / 'data' / 'fuel-prices-for-be-assessment.csv'
    logger.info(f"CSV path: {csv_path}")
    
    if not csv_path.exists():
        logger.error(f"CSV file not found at {csv_path}")
        raise FileNotFoundError(f"Fuel prices file not found at {csv_path}")
    
    logger.info("Reading CSV file...")
    # Read CSV with proper handling of quoted fields
    df = pd.read_csv(csv_path, quotechar='"', skipinitialspace=True)
    logger.info(f"CSV loaded: {len(df)} rows, columns: {list(df.columns)}")
    
    # Check if CSV has the new format (with Address, City, State, Retail Price)
    if 'Retail Price' in df.columns and 'Address' in df.columns:
        logger.info("Detected new CSV format (with Address, City, State, Retail Price)")
        # New format: check if coordinates already exist, if not, use preprocessing script
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            logger.error("CSV missing latitude/longitude columns")
            raise ValueError(
                "CSV needs to be preprocessed. Run: python preprocess_fuel_data.py\n"
                "This will add latitude/longitude coordinates to the CSV file."
            )
        # Rename Retail Price to price if needed
        if 'price' not in df.columns:
            df['price'] = df['Retail Price']
            logger.info("Renamed 'Retail Price' to 'price'")
        # Create address field if needed
        if 'address' not in df.columns:
            df['address'] = df['Address'].astype(str) + ', ' + df['City'].astype(str) + ', ' + df['State'].astype(str)
            logger.info("Created 'address' field from Address, City, State")
        if 'name' not in df.columns:
            df['name'] = df.get('Truckstop Name', 'Unknown')
            logger.info("Created 'name' field from Truckstop Name")
        
    elif 'latitude' in df.columns and 'longitude' in df.columns and 'price' in df.columns:
        logger.info("Detected old CSV format (with latitude, longitude, price)")
        # Old format: already has coordinates
        pass
    else:
        logger.error(f"Unknown CSV format. Columns found: {list(df.columns)}")
        raise ValueError(
            "CSV must have either (Address, City, State, Retail Price) with coordinates, "
            "or (latitude, longitude, price) columns"
        )
    
    # Ensure required columns exist
    required_columns = ['latitude', 'longitude', 'price']
    for col in required_columns:
        if col not in df.columns:
            logger.error(f"Missing required column: {col}")
            raise ValueError(f"Required column '{col}' not found after processing")
    
    # Remove rows without coordinates
    initial_count = len(df)
    df = df.dropna(subset=['latitude', 'longitude'])
    removed_count = initial_count - len(df)
    if removed_count > 0:
        logger.warning(f"Removed {removed_count} rows without coordinates")
    
    logger.info(f"Final fuel stations loaded: {len(df)} stations")
    logger.info(f"Price range: ${df['price'].min():.2f} - ${df['price'].max():.2f} per gallon")
    logger.info("=" * 60)
    
    return df


def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points using Haversine formula (in miles)."""
    R = 3959  # Earth radius in miles
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def get_route_from_api(start_lat, start_lon, end_lat, end_lon):
    """Get route from OpenRouteService API."""
    logger.info("=" * 60)
    logger.info("STEP 2: Getting route from routing API")
    logger.info("=" * 60)
    logger.info(f"Start location: ({start_lat}, {start_lon})")
    logger.info(f"End location: ({end_lat}, {end_lon})")
    
    api_key = settings.OPENROUTESERVICE_API_KEY
    
    if not api_key:
        logger.warning("No OpenRouteService API key found - using straight-line distance fallback")
        # Fallback: return a simple straight-line route (for testing without API key)
        distance_miles = calculate_distance(start_lat, start_lon, end_lat, end_lon)
        logger.info(f"Straight-line distance: {distance_miles:.2f} miles")
        return {
            'geometry': {
                'coordinates': [[start_lon, start_lat], [end_lon, end_lat]],
                'type': 'LineString'
            },
            'properties': {
                'summary': {
                    'distance': distance_miles * 1609.34,  # meters
                    'duration': 0
                }
            }
        }
    
    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {
        'Accept': 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
        'Authorization': api_key
    }
    params = {
        'start': f"{start_lon},{start_lat}",
        'end': f"{end_lon},{end_lat}"
    }
    
    logger.info(f"Calling OpenRouteService API: {url}")
    logger.info(f"Parameters: start={params['start']}, end={params['end']}")
    
    try:
        logger.info("Sending request to routing API...")
        response = requests.get(url, headers=headers, params=params, timeout=30)
        logger.info(f"API response status: {response.status_code}")
        
        response.raise_for_status()
        data = response.json()
        
        if 'features' in data and len(data['features']) > 0:
            route = data['features'][0]
            distance_meters = route['properties']['summary']['distance']
            distance_miles = distance_meters / 1609.34
            num_coordinates = len(route['geometry']['coordinates'])
            logger.info(f"Route found: {distance_miles:.2f} miles ({distance_meters:.0f} meters)")
            logger.info(f"Route has {num_coordinates} coordinate points")
            logger.info("=" * 60)
            return route
        else:
            logger.error("No route found in API response")
            raise ValueError("No route found in API response")
    except requests.exceptions.Timeout:
        logger.error("Routing API request timed out after 30 seconds")
        raise Exception("Routing API request timed out. Please try again or check your internet connection.")
    except requests.exceptions.RequestException as e:
        logger.error(f"Error calling routing API: {str(e)}")
        raise Exception(f"Error calling routing API: {str(e)}")


def find_fuel_stops(route_coordinates, fuel_df, max_range_miles, mpg):
    """
    Find optimal fuel stops along the route.
    Strategy: Find cheapest fuel stations within range as we travel.
    """
    logger.info("=" * 60)
    logger.info("STEP 3: Finding optimal fuel stops")
    logger.info("=" * 60)
    logger.info(f"Route has {len(route_coordinates)} coordinate points")
    logger.info(f"Vehicle specs: {mpg} MPG, {max_range_miles} miles max range")
    logger.info(f"Available fuel stations: {len(fuel_df)}")
    
    fuel_stops = []
    current_fuel_miles = max_range_miles  # Start with full tank
    total_distance = 0
    
    # Calculate cumulative distances along route
    logger.info("Calculating route segment distances...")
    route_segments = []
    cumulative_distances = [0]
    
    for i in range(len(route_coordinates) - 1):
        lon1, lat1 = route_coordinates[i]
        lon2, lat2 = route_coordinates[i + 1]
        segment_dist = calculate_distance(lat1, lon1, lat2, lon2)
        route_segments.append({
            'start': (lat1, lon1),
            'end': (lat2, lon2),
            'distance': segment_dist
        })
        cumulative_distances.append(cumulative_distances[-1] + segment_dist)
        if (i + 1) % 100 == 0:
            logger.info(f"  Processed {i + 1}/{len(route_coordinates) - 1} route segments...")
    
    total_route_distance = cumulative_distances[-1]
    logger.info(f"Total route distance: {total_route_distance:.2f} miles")
    
    # If route is shorter than max range, we might not need any stops
    if total_route_distance <= max_range_miles:
        logger.info(f"Route ({total_route_distance:.2f} miles) is shorter than max range ({max_range_miles} miles)")
        logger.info("Finding cheapest fuel at destination...")
        # Still find the cheapest fuel at destination for refueling
        end_lat, end_lon = route_coordinates[-1][1], route_coordinates[-1][0]
        nearest_station = find_nearest_fuel_station(end_lat, end_lon, fuel_df)
        if nearest_station:
            fuel_needed = total_route_distance / mpg
            cost = fuel_needed * nearest_station['price']
            logger.info(f"Found station: {nearest_station.get('name', 'Unknown')} at ${nearest_station['price']:.2f}/gal")
            logger.info(f"Fuel needed: {fuel_needed:.2f} gallons, Cost: ${cost:.2f}")
            fuel_stops.append({
                'location': {
                    'latitude': nearest_station['latitude'],
                    'longitude': nearest_station['longitude'],
                    'address': nearest_station.get('address', 'Unknown')
                },
                'distance_from_start': total_route_distance,
                'fuel_price_per_gallon': nearest_station['price'],
                'gallons_needed': fuel_needed,
                'cost': cost
            })
        else:
            logger.warning("No fuel station found near destination")
        logger.info("=" * 60)
        return fuel_stops, total_route_distance
    
    # For longer routes, find optimal stops
    logger.info(f"Route requires multiple fuel stops (>{max_range_miles} miles)")
    current_position_index = 0
    current_position = route_coordinates[0]
    remaining_distance = total_route_distance
    stop_number = 1
    max_stops = 50  # Prevent infinite loops
    last_position_index = -1  # Track to detect if we're stuck
    
    while remaining_distance > 0 and stop_number <= max_stops:
        logger.info(f"\n--- Finding fuel stop #{stop_number} ---")
        logger.info(f"Current position index: {current_position_index}/{len(route_coordinates) - 1}")
        logger.info(f"Remaining distance: {remaining_distance:.2f} miles")
        logger.info(f"Current fuel: {current_fuel_miles:.2f} miles remaining")
        
        # Calculate how far we can travel with current fuel
        search_radius = min(current_fuel_miles, max_range_miles * 0.8)  # Search within 80% of range
        logger.info(f"Search radius: {search_radius:.2f} miles")
        
        # Find all fuel stations within search radius
        current_lat, current_lon = current_position[1], current_position[0]
        logger.info(f"Searching for stations near ({current_lat}, {current_lon})...")
        candidate_stations = []
        stations_checked = 0
        
        # Optimize: Only check stations that are reasonably close (within 2x search radius for initial filter)
        # This avoids expensive route calculations for stations that are clearly too far
        expanded_search_radius = search_radius * 2
        
        for idx, row in fuel_df.iterrows():
            stations_checked += 1
            station_lat = row['latitude']
            station_lon = row['longitude']
            distance = calculate_distance(current_lat, current_lon, station_lat, station_lon)
            
            # Quick filter: only process stations within expanded radius
            if distance <= expanded_search_radius:
                # Check if station is ahead on the route (optimize by starting search from current position)
                station_position_on_route = find_closest_point_on_route(
                    station_lat, station_lon, route_coordinates, cumulative_distances, start_index=current_position_index
                )
                
                route_distance_along = station_position_on_route['distance_along_route']
                current_distance_along = cumulative_distances[current_position_index]
                
                # Ensure station is significantly ahead (at least 10 miles) to avoid getting stuck
                if route_distance_along > current_distance_along + 10:
                    candidate_stations.append({
                        'station': row.to_dict(),
                        'distance_from_current': distance,
                        'distance_along_route': route_distance_along,
                        'position_index': station_position_on_route['index']
                    })
        
        logger.info(f"Checked {stations_checked} stations, found {len(candidate_stations)} candidates within range")
        
        if not candidate_stations:
            logger.warning("No stations found in search radius, expanding search...")
            # No stations found, try to find nearest station ahead
            best_station = None
            min_distance = float('inf')
            
            for idx, row in fuel_df.iterrows():
                station_lat = row['latitude']
                station_lon = row['longitude']
                station_pos = find_closest_point_on_route(
                    station_lat, station_lon, route_coordinates, cumulative_distances, start_index=current_position_index
                )
                
                if station_pos['distance_along_route'] > cumulative_distances[current_position_index]:
                    distance = station_pos['distance_along_route'] - cumulative_distances[current_position_index]
                    if distance < min_distance:
                        min_distance = distance
                        best_station = {
                            'station': row.to_dict(),
                            'distance_along_route': station_pos['distance_along_route'],
                            'position_index': station_pos['index']
                        }
            
            if best_station and min_distance <= max_range_miles * 1.2:  # Allow some buffer
                logger.info(f"Found nearest station ahead: {min_distance:.2f} miles away")
                candidate_stations = [best_station]
            else:
                logger.error(f"No reachable station found. Nearest was {min_distance:.2f} miles away")
        
        if candidate_stations:
            # Sort by price (cheapest first) and distance
            candidate_stations.sort(key=lambda x: (
                x['station']['price'],
                x['distance_from_current'] if 'distance_from_current' in x else float('inf')
            ))
            
            best_station = candidate_stations[0]
            station_data = best_station['station']
            distance_to_station = best_station['distance_along_route'] - cumulative_distances[current_position_index]
            
            logger.info(f"Selected station: {station_data.get('name', 'Unknown')}")
            logger.info(f"  Price: ${station_data['price']:.2f}/gallon")
            logger.info(f"  Distance from current position: {distance_to_station:.2f} miles")
            logger.info(f"  Distance from start: {best_station['distance_along_route']:.2f} miles")
            
            # Calculate fuel needed: fill tank to full capacity
            # After traveling distance_to_station, remaining fuel = current_fuel_miles - distance_to_station
            # To fill to max_range_miles, we need: (max_range_miles - remaining_fuel) / mpg
            remaining_fuel_miles = current_fuel_miles - distance_to_station
            fuel_needed = max(0, (max_range_miles - remaining_fuel_miles) / mpg)
            cost = fuel_needed * station_data['price']
            
            logger.info(f"  Fuel needed: {fuel_needed:.2f} gallons")
            logger.info(f"  Cost: ${cost:.2f}")
            
            fuel_stops.append({
                'location': {
                    'latitude': station_data['latitude'],
                    'longitude': station_data['longitude'],
                    'address': station_data.get('address', station_data.get('name', 'Unknown'))
                },
                'distance_from_start': best_station['distance_along_route'],
                'fuel_price_per_gallon': station_data['price'],
                'gallons_needed': fuel_needed,
                'cost': cost
            })
            
            # Update position and fuel - ensure we advance
            new_position_index = best_station['position_index']
            new_distance_along = best_station['distance_along_route']
            
            # Safety check: ensure we're actually advancing
            if new_position_index <= current_position_index and new_distance_along <= cumulative_distances[current_position_index] + 5:
                logger.error(f"Algorithm stuck! Position not advancing. Current: {current_position_index}, New: {new_position_index}")
                logger.error(f"Breaking to prevent infinite loop.")
                break
            
            # Ensure we advance at least to the next significant point
            # Find the next route point that's at least 50 miles ahead
            min_advance_miles = 50
            target_distance = cumulative_distances[current_position_index] + min_advance_miles
            
            # Find the route index that corresponds to at least target_distance
            for i in range(current_position_index, len(cumulative_distances)):
                if cumulative_distances[i] >= target_distance:
                    new_position_index = max(new_position_index, i)
                    break
            
            current_position_index = new_position_index
            current_position = route_coordinates[min(current_position_index, len(route_coordinates) - 1)]
            current_fuel_miles = max_range_miles
            remaining_distance = total_route_distance - new_distance_along
            
            logger.info(f"Advanced to position index {current_position_index}, remaining distance: {remaining_distance:.2f} miles")
            
            # Check if we're stuck (same position twice)
            if current_position_index == last_position_index:
                logger.error("Detected stuck position - breaking loop")
                break
            last_position_index = current_position_index
            
            stop_number += 1
        else:
            # Can't find a station, break to avoid infinite loop
            logger.error("Cannot find any reachable fuel station. Stopping search.")
            break
    
    if stop_number > max_stops:
        logger.warning(f"Reached maximum stops limit ({max_stops}). Stopping.")
    
    logger.info(f"\nTotal fuel stops found: {len(fuel_stops)}")
    logger.info("=" * 60)
    return fuel_stops, total_route_distance


def find_closest_point_on_route(lat, lon, route_coordinates, cumulative_distances, start_index=0):
    """Find the closest point on the route to a given coordinate."""
    min_distance = float('inf')
    closest_index = start_index
    closest_distance_along_route = cumulative_distances[start_index] if start_index < len(cumulative_distances) else 0
    
    # Optimize: Only check route segments near the current position (within 200 miles ahead)
    # Sample every 10th point for very long routes to speed up
    step = max(1, len(route_coordinates) // 1000)  # Sample for routes with >1000 points
    end_index = min(len(route_coordinates) - 1, start_index + 500)  # Only look 500 points ahead
    
    for i in range(start_index, end_index, step):
        if i + 1 >= len(route_coordinates):
            break
        route_lon1, route_lat1 = route_coordinates[i]
        route_lon2, route_lat2 = route_coordinates[i + 1]
        
        # Calculate distance from point to line segment
        dist = point_to_line_distance(lat, lon, route_lat1, route_lon1, route_lat2, route_lon2)
        
        if dist < min_distance:
            min_distance = dist
            closest_index = i
            # Approximate distance along route
            closest_distance_along_route = cumulative_distances[i] + (dist / 2)
    
    return {
        'index': closest_index,
        'distance': min_distance,
        'distance_along_route': closest_distance_along_route
    }


def point_to_line_distance(px, py, x1, y1, x2, y2):
    """Calculate distance from a point to a line segment."""
    # Vector from line start to end
    dx = x2 - x1
    dy = y2 - y1
    
    if dx == 0 and dy == 0:
        # Line segment is a point
        return calculate_distance(px, py, x1, y1)
    
    # Vector from line start to point
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    
    # Closest point on line segment
    closest_x = x1 + t * dx
    closest_y = y1 + t * dy
    
    return calculate_distance(px, py, closest_x, closest_y)


def find_nearest_fuel_station(lat, lon, fuel_df, max_distance=50):
    """Find the nearest fuel station to a given location."""
    nearest = None
    min_distance = float('inf')
    
    for idx, row in fuel_df.iterrows():
        station_lat = row['latitude']
        station_lon = row['longitude']
        distance = calculate_distance(lat, lon, station_lat, station_lon)
        
        if distance < min_distance and distance <= max_distance:
            min_distance = distance
            nearest = row.to_dict()
            nearest['distance'] = distance
    
    return nearest


@api_view(['POST'])
def optimize_route(request):
    """
    API endpoint to optimize fuel stops along a route.
    
    Expected input:
    {
        "start_location": {
            "latitude": 40.7128,
            "longitude": -74.0060
        },
        "end_location": {
            "latitude": 34.0522,
            "longitude": -118.2437
        }
    }
    """
    logger.info("\n" + "=" * 60)
    logger.info("API REQUEST RECEIVED: /api/optimize-route/")
    logger.info("=" * 60)
    
    try:
        logger.info("Parsing request data...")
        start_location = request.data.get('start_location')
        end_location = request.data.get('end_location')
        
        if not start_location or not end_location:
            logger.error("Missing required fields: start_location or end_location")
            return Response(
                {'error': 'start_location and end_location are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        start_lat = float(start_location.get('latitude'))
        start_lon = float(start_location.get('longitude'))
        end_lat = float(end_location.get('latitude'))
        end_lon = float(end_location.get('longitude'))
        
        logger.info(f"Start: ({start_lat}, {start_lon})")
        logger.info(f"End: ({end_lat}, {end_lon})")
        
        # Validate coordinates are within USA bounds (roughly)
        if not (24.0 <= start_lat <= 50.0 and -125.0 <= start_lon <= -66.0):
            logger.error(f"Invalid start location coordinates: ({start_lat}, {start_lon})")
            return Response(
                {'error': 'Start location must be within USA'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not (24.0 <= end_lat <= 50.0 and -125.0 <= end_lon <= -66.0):
            logger.error(f"Invalid end location coordinates: ({end_lat}, {end_lon})")
            return Response(
                {'error': 'End location must be within USA'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Load fuel prices
        fuel_df = load_fuel_prices()
        
        # Get route from API (single call)
        route_data = get_route_from_api(start_lat, start_lon, end_lat, end_lon)
        
        # Extract route coordinates
        route_coordinates = route_data['geometry']['coordinates']
        route_distance_meters = route_data['properties']['summary']['distance']
        route_distance_miles = route_distance_meters / 1609.34
        
        logger.info(f"Route extracted: {len(route_coordinates)} points, {route_distance_miles:.2f} miles")
        
        # Find optimal fuel stops
        max_range = settings.VEHICLE_MAX_RANGE
        mpg = settings.VEHICLE_MPG
        
        fuel_stops, total_distance = find_fuel_stops(
            route_coordinates, fuel_df, max_range, mpg
        )
        
        # Calculate total fuel cost
        logger.info("=" * 60)
        logger.info("STEP 4: Calculating total costs")
        logger.info("=" * 60)
        
        total_cost = sum(stop['cost'] for stop in fuel_stops)
        total_gallons = sum(stop['gallons_needed'] for stop in fuel_stops)
        
        # If no stops needed (short route), calculate cost for the trip
        if not fuel_stops and total_distance > 0:
            logger.info("No fuel stops needed, calculating cost for entire trip...")
            # Find cheapest fuel at destination
            end_lat, end_lon = route_coordinates[-1][1], route_coordinates[-1][0]
            nearest_station = find_nearest_fuel_station(end_lat, end_lon, fuel_df)
            if nearest_station:
                fuel_needed = total_distance / mpg
                total_cost = fuel_needed * nearest_station['price']
                total_gallons = fuel_needed
                logger.info(f"Trip fuel cost: ${total_cost:.2f} ({fuel_needed:.2f} gallons @ ${nearest_station['price']:.2f}/gal)")
        
        logger.info(f"Total fuel stops: {len(fuel_stops)}")
        logger.info(f"Total fuel cost: ${total_cost:.2f}")
        logger.info(f"Total gallons: {total_gallons:.2f}")
        
        response_data = {
            'route': {
                'coordinates': route_coordinates,
                'total_distance_miles': round(total_distance, 2),
                'total_distance_meters': round(total_distance * 1609.34, 2)
            },
            'fuel_stops': fuel_stops,
            'total_fuel_cost': round(total_cost, 2),
            'total_gallons': round(total_gallons, 2),
            'vehicle_specs': {
                'mpg': mpg,
                'max_range_miles': max_range
            }
        }
        
        logger.info("=" * 60)
        logger.info("API REQUEST COMPLETED SUCCESSFULLY")
        logger.info("=" * 60 + "\n")
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except FileNotFoundError as e:
        logger.error(f"File not found error: {str(e)}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except ValueError as e:
        logger.error(f"Value error: {str(e)}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

