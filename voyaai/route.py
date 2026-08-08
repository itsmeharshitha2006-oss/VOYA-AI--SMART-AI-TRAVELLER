import requests
import math

USER_AGENT = "VoyaAITravelPlanner/1.0"

def geocode_location(location_name):
    """
    Geocodes a location name to get latitude and longitude.
    Returns:
        (float, float): (latitude, longitude) or (None, None) if not found
    """
    if not location_name or not location_name.strip():
        return None, None
        
    url = f"https://nominatim.openstreetmap.org/search?q={requests.utils.quote(location_name)}&format=json&limit=1"
    headers = {"User-Agent": USER_AGENT}
    
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data:
                lat = float(data[0]["lat"])
                lon = float(data[0]["lon"])
                return lat, lon
    except Exception as e:
        print(f"Geocoding failed for {location_name}: {e}")
        
    return None, None

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculates the Great Circle distance in kilometers between two points."""
    R = 6371.0  # Earth's radius in km
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2.0)**2 + \
        math.cos(phi1) * math.cos(phi2) * \
        math.sin(delta_lambda / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    
    return R * c

def fetch_route_details(start_name, dest_name):
    """
    Calculates distance, duration, recommends transport mode, and returns route summary.
    Returns:
        dict: routing information
    """
    start_lat, start_lon = geocode_location(start_name)
    dest_lat, dest_lon = geocode_location(dest_name)
    
    # Defaults in case geocoding completely fails
    if start_lat is None or dest_lat is None:
        # Provide sensible fallback values based on name string matches or dummy values
        return get_fallback_route_details(start_name, dest_name, 500)
        
    # Calculate Haversine (straight-line) distance
    h_dist = haversine_distance(start_lat, start_lon, dest_lat, dest_lon)
    
    # Try querying OSRM for driving route
    osrm_url = f"http://router.project-osrm.org/route/v1/driving/{start_lon},{start_lat};{dest_lon},{dest_lat}?overview=false"
    
    distance_km = None
    duration_hours = None
    route_source = "Haversine Fallback"
    
    # Only try OSRM if distance is reasonably small (within landmass driving limits, e.g., < 4000 km)
    if h_dist < 4000:
        try:
            response = requests.get(osrm_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if "routes" in data and len(data["routes"]) > 0:
                    route = data["routes"][0]
                    distance_km = route.get("distance", 0.0) / 1000.0
                    duration_hours = route.get("duration", 0.0) / 3600.0
                    route_source = "OSRM Driving Route"
        except Exception as e:
            print(f"OSRM routing failed: {e}")
            
    # Fallback to estimation based on Haversine distance
    if distance_km is None or duration_hours is None:
        # Driving route is generally ~20-30% longer than straight-line distance
        distance_km = h_dist * 1.25
        
    # Recommend Mode of Transport and compute appropriate travel time
    if distance_km < 300:
        # Short distance: Car/Bus/Train
        mode = "Car"
        if duration_hours is None:
            duration_hours = distance_km / 75.0  # Assumes 75 km/h driving average
        summary_details = f"A short road trip by {mode} is recommended. You'll drive along regional highways."
    elif distance_km >= 300 and distance_km < 1000:
        # Medium distance: Train/Bus
        mode = "Train"
        if duration_hours is None:
            duration_hours = distance_km / 110.0  # Assumes 110 km/h train average
        summary_details = f"A comfortable {mode} ride is recommended to enjoy scenic views without driving fatigue."
    else:
        # Long distance: Flight
        mode = "Flight"
        # Flights take flight time + 2.5 hours airport time
        duration_hours = (distance_km / 800.0) + 2.5
        summary_details = f"Due to the long distance, a commercial {mode} is the most efficient and fastest choice."
        
    # Format outputs
    distance_km = round(distance_km, 1)
    duration_hours = round(duration_hours, 1)
    
    route_summary = f"The trip from {start_name} to {dest_name} covers a travel distance of approx {distance_km} km. " \
                    f"The recommended travel method is by {mode}, which is estimated to take {duration_hours} hours. {summary_details}"
                    
    return {
        "start_coords": (start_lat, start_lon),
        "dest_coords": (dest_lat, dest_lon),
        "distance_km": distance_km,
        "duration_hours": duration_hours,
        "transport_mode": mode,
        "route_summary": route_summary,
        "route_source": route_source
    }

def get_fallback_route_details(start_name, dest_name, default_dist=450.0):
    """Generates fallback route values if geocoding fails."""
    distance_km = default_dist
    if "london" in start_name.lower() or "paris" in dest_name.lower():
        distance_km = 340.0
    elif "new york" in start_name.lower() or "boston" in dest_name.lower():
        distance_km = 305.0
        
    if distance_km < 300:
        mode = "Car"
        duration = round(distance_km / 80.0, 1)
    elif distance_km < 1000:
        mode = "Train"
        duration = round(distance_km / 120.0, 1)
    else:
        mode = "Flight"
        duration = round((distance_km / 800.0) + 2.5, 1)
        
    route_summary = f"Estimating trip from {start_name} to {dest_name}. Travel distance is approximately {distance_km} km. " \
                    f"Recommended travel method is by {mode}, estimated to take {duration} hours (calculated via fallback estimation)."
                    
    return {
        "start_coords": (0.0, 0.0),
        "dest_coords": (0.0, 0.0),
        "distance_km": distance_km,
        "duration_hours": duration,
        "transport_mode": mode,
        "route_summary": route_summary,
        "route_source": "Default Heuristic"
    }

def get_extended_route_details(start_loc, dest_loc, distance_km, duration_hours, transport_mode, days):
    """Calculates additional route details for distance breakdown, travel cost, and local attraction distance."""
    # Travel cost estimation in INR (fuel or transport ticket cost)
    if transport_mode == "Car":
        # fuel price in India ~₹102/L, average mileage ~12km/L
        cost_est = (distance_km / 12.0) * 102.0
        fastest_route = f"Via National Highway highway corridor route connecting {start_loc} to {dest_loc}"
    elif transport_mode == "Bus":
        cost_est = distance_km * 2.0  # ₹2 per km
        fastest_route = f"Interstate express bus highway routes from {start_loc} to {dest_loc}"
    elif transport_mode == "Train":
        cost_est = distance_km * 2.5  # ₹2.5 per km for Express AC class
        fastest_route = f"Superfast express railway corridor connecting {start_loc} and {dest_loc}"
    else: # Flight
        cost_est = 5000.0 + (distance_km * 5.0)  # base ticket + mileage fare in INR
        fastest_route = f"Direct or connection commercial air route corridor from {start_loc} to {dest_loc}"
        
    cost_est = round(cost_est, 2)
    
    # Representative distance between local attractions in the destination city
    attraction_distances = [
        {"from": "City Center Hotel", "to": "Popular Tourist Attraction A", "distance_km": 5.4},
        {"from": "Popular Tourist Attraction A", "to": "Historical Museum B", "distance_km": 3.2},
        {"from": "Historical Museum B", "to": "Panoramic Viewpoint C", "distance_km": 8.7},
        {"from": "Panoramic Viewpoint C", "to": "Local Crafts Shopping Bazaar", "distance_km": 4.1},
        {"from": "Local Crafts Shopping Bazaar", "to": "Famous Heritage Restaurant D", "distance_km": 2.5}
    ]
    
    # Average sightseeing distance per day inside the city (~24 km)
    daily_local_dist = 23.9
    total_local_dist = daily_local_dist * days
    
    # Total travel distance for the complete trip (round trip transit + total local travel)
    total_trip_dist = (2 * distance_km) + total_local_dist
    
    return {
        "travel_cost_inr": cost_est,
        "fastest_route": fastest_route,
        "attraction_distances": attraction_distances,
        "daily_local_distance_km": daily_local_dist,
        "total_local_distance_km": round(total_local_dist, 1),
        "total_trip_distance_km": round(total_trip_dist, 1)
    }
