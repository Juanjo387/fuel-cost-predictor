# Fuel Price Route Optimizer API

A Django REST API that optimizes fuel stops along a route based on fuel prices, vehicle specifications, and route distance.

## Features

- **Route Planning**: Calculates optimal route between two locations in the USA
- **Fuel Optimization**: Finds cost-effective fuel stops along the route
- **Multiple Stops**: Handles routes longer than vehicle range (500 miles max range)
- **Cost Calculation**: Returns total fuel cost based on 10 MPG efficiency
- **Fast Response**: Optimized to minimize external API calls (1-2 calls max)

## Requirements

- Python 3.8+
- Django 5.0.1
- Django REST Framework 3.14.0
- OpenRouteService API key (free tier available)

## Setup

1. **Clone the repository and navigate to the project directory**

2. **Create a virtual environment** (recommended):
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**:
   - Create a `.env` file in the project root
   - Get a free API key from [OpenRouteService](https://openrouteservice.org/dev/#/signup)
   - Add your API key to `.env`:
   ```
   OPENROUTESERVICE_API_KEY=your_api_key_here
   SECRET_KEY=your-secret-key-here
   ```
   
   **Note**: The API will work without an API key, but will use a simplified straight-line distance calculation instead of actual road routing. For accurate routing, an API key is recommended.

5. **Run migrations** (if needed):
```bash
python manage.py migrate
```

6. **Start the development server**:
```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000/api/`

## API Usage

### Endpoint: `POST /api/optimize-route/`

**Request Body**:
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

**Response**:
```json
{
  "route": {
    "coordinates": [[lon1, lat1], [lon2, lat2], ...],
    "total_distance_miles": 2789.45,
    "total_distance_meters": 4488234.12
  },
  "fuel_stops": [
    {
      "location": {
        "latitude": 39.9526,
        "longitude": -75.1652,
        "address": "321 Market St Philadelphia PA"
      },
      "distance_from_start": 95.5,
      "fuel_price_per_gallon": 3.38,
      "gallons_needed": 40.5,
      "cost": 136.89
    }
  ],
  "total_fuel_cost": 941.23,
  "total_gallons": 278.95,
  "vehicle_specs": {
    "mpg": 10,
    "max_range_miles": 500
  }
}
```

## Vehicle Specifications

- **MPG**: 10 miles per gallon
- **Max Range**: 500 miles per full tank

## Fuel Prices Data

Fuel prices are stored in `route_optimizer/data/fuel_prices.csv`. The file contains:
- Station name
- Address
- Latitude/Longitude coordinates
- Price per gallon

You can update this file with your own fuel price data.

## Testing

You can test the API using:

1. **Postman**: Import the request and test the endpoint
2. **curl**:
```bash
curl -X POST http://localhost:8000/api/optimize-route/ \
  -H "Content-Type: application/json" \
  -d '{
    "start_location": {"latitude": 40.7128, "longitude": -74.0060},
    "end_location": {"latitude": 34.0522, "longitude": -118.2437}
  }'
```

## Project Structure

```
fuel-price/
├── fuel_price_api/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── route_optimizer/         # Main app
│   ├── data/
│   │   └── fuel_prices.csv  # Fuel price data
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL routing
│   └── models.py
├── manage.py
├── requirements.txt
└── README.md
```

## Notes

- The API uses OpenRouteService for routing (free tier available)
- If no API key is provided, the API will use a simple straight-line distance calculation
- Fuel optimization algorithm finds the cheapest fuel stations within range along the route
- Multiple fuel stops are calculated automatically for routes longer than 500 miles
