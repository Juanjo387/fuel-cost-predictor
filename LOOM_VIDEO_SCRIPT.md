# Loom Video Script - Fuel Price Route Optimizer API Demo

**Duration: ~5 minutes**

---

## [0:00-0:30] Introduction

"Hi! I'm demonstrating my Fuel Price Route Optimizer API built with Django. This API helps find the most cost-effective fuel stops along a route in the USA, considering vehicle range and fuel prices.

Let me show you how it works."

---

## [0:30-2:00] Postman API Demonstration

### Setup Postman Request
"First, let me open Postman. I'll create a POST request to the optimize-route endpoint."

**Action: Open Postman, show request setup**

"The endpoint is: `http://localhost:8000/api/optimize-route/`"

**Action: Set method to POST, show URL**

### Request Body
"Now I'll add the request body with start and end locations. I'm using New York to Los Angeles as an example."

**Action: Show JSON body**
```json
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
```

### Send Request
"Let me send this request..."

**Action: Click Send, wait for response**

### Response Explanation
"Great! Here's the response. It includes:

1. **Route coordinates** - The full route path for mapping
2. **Total distance** - About 2,789 miles
3. **Fuel stops** - Optimal stations along the route with:
   - Location coordinates
   - Distance from start
   - Fuel price per gallon
   - Gallons needed
   - Cost at each stop
4. **Total fuel cost** - The complete trip cost
5. **Vehicle specs** - 10 MPG, 500-mile range"

**Action: Highlight key fields in response**

---

## [2:00-3:30] Code Overview

### Project Structure
"Let me show you the code structure. This is a Django REST API project."

**Action: Show project files in IDE**

"The main components are:
- **route_optimizer app** - Contains the core logic
- **fuel_prices.csv** - Database of fuel stations with prices
- **views.py** - The main API endpoint and optimization algorithm"

### Key Code: API Endpoint
"Here's the main API endpoint in views.py. It accepts start and end locations, validates them, loads fuel prices, gets the route, and finds optimal fuel stops."

**Action: Show optimize_route function (lines 483-624)**

### Key Code: Optimization Algorithm
"The heart of the solution is the `find_fuel_stops` function starting at line 176. It uses a greedy algorithm that:

1. Starts with a full tank
2. At each decision point, finds all reachable fuel stations
3. Selects the cheapest station within range
4. Fills the tank and continues"

**Action: Show find_fuel_stops function (lines 176-400)**

### Algorithm Details
"The algorithm prioritizes:
- **Price first** - Always chooses cheapest fuel
- **Route-aware** - Only considers stations ahead on the route
- **Range-aware** - Respects the 500-mile vehicle range
- **Efficient** - Uses optimizations like distance pre-filtering"

**Action: Show sorting logic (lines 327-331)**

---

## [3:30-4:30] Technical Highlights

### Performance Optimizations
"I've implemented several optimizations:

1. **Single API call** - Only one call to OpenRouteService for routing
2. **Route sampling** - For long routes, samples points to speed up calculations
3. **Distance pre-filtering** - Quickly eliminates stations that are too far
4. **Search window limiting** - Only checks stations ahead on the route"

### Data Handling
"The fuel prices are stored in a CSV file with over 8,000 stations across the USA. The algorithm loads this once and processes it in memory for fast lookups."

**Action: Briefly show CSV structure**

### Error Handling
"The API includes comprehensive error handling and logging. You can see detailed logs in the terminal showing each step of the optimization process."

---

## [4:30-5:00] Conclusion

### Summary
"In summary, this API:
- ✅ Takes start and end locations in the USA
- ✅ Returns route coordinates for mapping
- ✅ Finds optimal, cost-effective fuel stops
- ✅ Handles routes longer than 500 miles with multiple stops
- ✅ Calculates total fuel cost based on 10 MPG
- ✅ Returns results quickly with minimal external API calls

The algorithm uses a greedy, price-first approach that provides excellent practical results while maintaining fast performance."

### Closing
"Thank you for watching! The code is ready for review. You can test it with any start and end locations within the USA."

---

## Tips for Recording

1. **Have Postman ready** - Pre-configure the request before recording
2. **Test the request** - Make sure it works before recording
3. **Show terminal logs** - If possible, show the detailed logging in action
4. **Keep code visible** - Use split screen or switch between Postman and code
5. **Speak clearly** - The script is ~5 minutes, but adjust pace as needed
6. **Highlight important parts** - Use cursor or annotations to point out key code sections

## Quick Checklist

- [ ] Postman request configured
- [ ] Server running (show in terminal)
- [ ] Code files open in IDE
- [ ] Test request works before recording
- [ ] Terminal logs visible (optional but helpful)

---

## Alternative Shorter Version (if running long)

If you're running over 5 minutes, you can shorten:

- **Skip detailed code walkthrough** - Just mention "greedy price-first algorithm"
- **Focus on API demo** - Spend more time showing the request/response
- **Quick code overview** - Just show the main function, not details

