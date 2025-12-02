# Fuel Cost Optimization Algorithm Explanation

## Overview
The algorithm uses a **greedy approach** to find cost-effective fuel stops along a route. It prioritizes the cheapest fuel stations within the vehicle's range as it travels.

## Algorithm Strategy

### Core Principle: **Greedy Price-Based Selection**
At each fuel stop decision point, the algorithm:
1. Finds all reachable fuel stations within the current fuel range
2. Selects the **cheapest** station among candidates
3. Fills the tank to full capacity at that station
4. Continues to the next segment

### Why This Approach?
- **Simple and Fast**: Greedy algorithms are computationally efficient
- **Practical**: In real-world scenarios, choosing the cheapest available option at each stop is often near-optimal
- **Handles Constraints**: Works well with the 500-mile range constraint

## Detailed Algorithm Steps

### Step 1: Route Analysis
```
1. Calculate total route distance
2. Break route into segments
3. Calculate cumulative distances along the route
```

### Step 2: Short Route Handling (< 500 miles)
```
If route_distance ≤ 500 miles:
    - Find cheapest fuel station at destination
    - Calculate total fuel needed for entire trip
    - Return single fuel stop
```

### Step 3: Long Route Handling (> 500 miles)
```
Initialize:
    - Start with full tank (500 miles range)
    - Current position = start location
    - Remaining distance = total route distance

While remaining_distance > 0:
    1. Calculate search radius (80% of current fuel range)
    2. Find all fuel stations within search radius
    3. Filter stations that are:
       - Ahead on the route (at least 10 miles forward)
       - Within reachable distance
    4. Sort candidates by:
       - PRIMARY: Price per gallon (cheapest first)
       - SECONDARY: Distance from current position
    5. Select the cheapest station
    6. Calculate fuel needed to fill tank
    7. Update position and fuel level
    8. Continue to next segment
```

## Cost Calculation

### Fuel Needed Formula
```
remaining_fuel_miles = current_fuel_miles - distance_to_station
fuel_needed = (max_range_miles - remaining_fuel_miles) / mpg
cost = fuel_needed × price_per_gallon
```

### Example Calculation
```
Vehicle specs:
  - MPG: 10 miles/gallon
  - Max range: 500 miles (50 gallons capacity)
  
At a fuel stop:
  - Current fuel: 200 miles remaining (20 gallons)
  - Distance to station: 150 miles
  - Remaining after travel: 200 - 150 = 50 miles (5 gallons)
  - Fuel needed to fill: (500 - 50) / 10 = 45 gallons
  - Station price: $3.50/gallon
  - Cost: 45 × $3.50 = $157.50
```

## Optimization Features

### 1. **Price-First Sorting**
```python
candidate_stations.sort(key=lambda x: (
    x['station']['price'],  # Cheapest first
    x['distance_from_current']  # Then closest
))
```
- Prioritizes cost savings over convenience
- Among stations with same price, chooses closest

### 2. **Search Radius Optimization**
- Searches within **80% of current fuel range**
- Prevents running out of fuel
- Example: With 500 miles range, searches within 400 miles

### 3. **Route-Aware Filtering**
- Only considers stations **ahead** on the route
- Ensures forward progress
- Uses route distance, not straight-line distance

### 4. **Minimum Advance Requirement**
- Requires stations to be at least **10 miles ahead**
- Prevents getting stuck at same location
- Ensures meaningful progress
