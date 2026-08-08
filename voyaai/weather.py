import requests
import datetime

# Mapping of Open-Meteo weather codes to human-readable text and emojis
WEATHER_CODE_MAP = {
    0: ("Clear Sky", "☀️"),
    1: ("Mainly Clear", "🌤️"),
    2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Foggy", "🌫️"),
    48: ("Depositing Rime Fog", "🌫️"),
    51: ("Light Drizzle", "🌧️"),
    53: ("Moderate Drizzle", "🌧️"),
    55: ("Dense Drizzle", "🌧️"),
    56: ("Light Freezing Drizzle", "❄️"),
    57: ("Dense Freezing Drizzle", "❄️"),
    61: ("Slight Rain", "🌧️"),
    63: ("Moderate Rain", "🌧️"),
    65: ("Heavy Rain", "🌧️"),
    66: ("Light Freezing Rain", "❄️"),
    67: ("Heavy Freezing Rain", "❄️"),
    71: ("Slight Snowfall", "🌨️"),
    73: ("Moderate Snowfall", "🌨️"),
    75: ("Heavy Snowfall", "🌨️"),
    77: ("Snow Grains", "🌨️"),
    80: ("Slight Rain Showers", "🌦️"),
    81: ("Moderate Rain Showers", "🌦️"),
    82: ("Violent Rain Showers", "🌦️"),
    85: ("Slight Snow Showers", "🌨️"),
    86: ("Heavy Snow Showers", "🌨️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm with Light Hail", "⛈️"),
    99: ("Thunderstorm with Heavy Hail", "⛈️")
}

def get_weather_desc(code):
    """Returns a tuple of (description, emoji) for an Open-Meteo weather code."""
    return WEATHER_CODE_MAP.get(code, ("Unknown", "🌡️"))

def get_clothing_recommendation(temp, condition):
    """Generates clothing recommendation based on temperature and weather conditions."""
    cond = condition.lower()
    rec = []
    
    # Temperature guidelines
    if temp < 12:
        rec.append("Wear heavy winter clothing (woolens, warm jacket, thermals, gloves).")
    elif temp < 20:
        rec.append("Wear comfortable layers (light jacket, sweater, or fleece).")
    elif temp < 28:
        rec.append("Wear standard light cottons, t-shirts, trousers, or jeans.")
    else:
        rec.append("Wear lightweight, highly breathable cotton summer garments.")
        
    # Condition-specific additions
    if any(x in cond for x in ["rain", "drizzle", "shower", "thunderstorm"]):
        rec.append("Carry an umbrella or waterproof raincoat and wear water-resistant shoes.")
    elif "snow" in cond:
        rec.append("Equip insulated winter boots, a beanie, and heavy gloves.")
    elif any(x in cond for x in ["sunny", "clear"]):
        rec.append("Carry sunglasses, a wide-brimmed sun hat, and apply sunscreen.")
        
    return " ".join(rec)

def get_best_season_recommendation(lat, lon):
    """Provides geographic best season recommendations based on coordinates."""
    if lat is None or lon is None or (lat == 0.0 and lon == 0.0):
        return "Winter & Dry Season (October - March) for pleasant sightseeing"
        
    abs_lat = abs(lat)
    
    if abs_lat < 23.5:
        # Tropical Zone
        return "Winter (November to February) to enjoy dry, cool, and pleasant weather"
    elif lat > 0:
        # Northern Hemisphere Temperate/Cold
        if lat > 45:
            return "Summer (June to August) for warm temperatures and long daylight hours"
        else:
            return "Spring (March to May) and Autumn (September to November) for scenic transitions"
    else:
        # Southern Hemisphere Temperate/Cold
        if lat < -45:
            return "Summer (December to February) for comfortable conditions"
        else:
            return "Spring (September to November) and Autumn (March to May) for ideal climate"

def format_time_str(time_str):
    """Formats an ISO time string like '2026-08-07T05:46' into '05:46 AM'."""
    if not time_str:
        return "N/A"
    try:
        parts = time_str.split("T")
        if len(parts) == 2:
            t = datetime.datetime.strptime(parts[1], "%H:%M")
            return t.strftime("%I:%M %p")
    except Exception as e:
        print(f"Error parsing time {time_str}: {e}")
    return time_str

def fetch_weather(lat, lon):
    """
    Fetches current weather and 5-day forecast for the given latitude and longitude.
    Returns:
        dict: Weather data including current conditions, detailed parameters, and daily forecast list
    """
    if lat is None or lon is None or (lat == 0.0 and lon == 0.0):
        return get_mock_weather("Unknown Destination")

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,visibility",
        "daily": "temperature_2m_max,temperature_2m_min,weathercode,precipitation_probability_max,sunrise,sunset",
        "timezone": "auto",
        "forecast_days": 7
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        if response.status_code == 200:
            data = response.json()
            curr = data.get("current", {}) or {}
            daily = data.get("daily", {}) or {}

            # Map current weather
            curr_code = curr.get("weather_code", 0)
            curr_desc, curr_emoji = get_weather_desc(curr_code)
            curr_temp = curr.get("temperature_2m", 20.0)

            precip_probs = daily.get("precipitation_probability_max", []) or []
            curr_rain_prob = precip_probs[0] if precip_probs else 10

            current_weather = {
                "temp": curr_temp,
                "condition": curr_desc,
                "emoji": curr_emoji,
                "feels_like": curr.get("apparent_temperature", curr_temp),
                "humidity": curr.get("relative_humidity_2m", 65),
                "wind_speed": curr.get("wind_speed_10m", 10.0),
                "visibility": round(curr.get("visibility", 10000.0) / 1000.0, 1),
                "sunrise": format_time_str((daily.get("sunrise") or [""])[0]),
                "sunset": format_time_str((daily.get("sunset") or [""])[0]),
                "rain_probability": curr_rain_prob,
                "clothing_recommendation": get_clothing_recommendation(curr_temp, curr_desc)
            }

            forecast = []
            dates = daily.get("time", []) or []
            max_temps = daily.get("temperature_2m_max", []) or []
            min_temps = daily.get("temperature_2m_min", []) or []
            codes = daily.get("weathercode", []) or []
            precip_daily = daily.get("precipitation_probability_max", []) or []

            for i in range(min(5, len(dates))):
                desc, emoji = get_weather_desc(codes[i] if i < len(codes) else 0)
                date_str = dates[i]
                try:
                    dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                    formatted_date = dt.strftime("%a, %b %d")
                except Exception:
                    formatted_date = date_str

                forecast.append({
                    "date": formatted_date,
                    "max_temp": max_temps[i] if i < len(max_temps) else 20.0,
                    "min_temp": min_temps[i] if i < len(min_temps) else 15.0,
                    "condition": desc,
                    "emoji": emoji,
                    "rain_probability": precip_daily[i] if i < len(precip_daily) else 0
                })

            if not forecast:
                return get_mock_weather(f"Lat: {lat}, Lon: {lon}")

            return {
                "current": current_weather,
                "forecast": forecast,
                "best_season": get_best_season_recommendation(lat, lon),
                "clothing_recommendation": get_clothing_recommendation(curr_temp, curr_desc),
                "is_mock": False
            }
        else:
            return get_mock_weather(f"Lat: {lat}, Lon: {lon}")
    except Exception as e:
        print(f"Weather fetch failed: {e}")
        return get_mock_weather(f"Lat: {lat}, Lon: {lon}")

def get_mock_weather(location_name):
    """Generates realistic mock weather data as a fallback."""
    today = datetime.date.today()
    current_weather = {
        "temp": 24.5,
        "condition": "Partly Cloudy",
        "emoji": "⛅",
        "feels_like": 26.2,
        "humidity": 62,
        "wind_speed": 12.4,
        "visibility": 10.0,
        "sunrise": "06:15 AM",
        "sunset": "06:45 PM",
        "rain_probability": 15,
        "clothing_recommendation": "Comfortable light layers, t-shirt, and sneakers. Carry sunglasses."
    }
    
    forecast = []
    conditions = [("Sunny", "☀️"), ("Partly Cloudy", "⛅"), ("Light Rain", "🌧️"), ("Clear Sky", "☀️"), ("Mostly Cloudy", "☁️")]
    
    for i in range(5):
        day = today + datetime.timedelta(days=i)
        desc, emoji = conditions[i % len(conditions)]
        forecast.append({
            "date": day.strftime("%a, %b %d"),
            "max_temp": round(26.0 - (i * 0.5) + (i % 2), 1),
            "min_temp": round(16.0 - (i * 0.3), 1),
            "condition": desc,
            "emoji": emoji,
            "rain_probability": 45 if "Rain" in desc else 5
        })
        
    return {
        "current": current_weather,
        "forecast": forecast,
        "best_season": "Winter & Dry Season (November - March) for pleasant exploration",
        "clothing_recommendation": "Comfortable light layers, t-shirt, and sneakers. Carry sunglasses.",
        "is_mock": True
    }

