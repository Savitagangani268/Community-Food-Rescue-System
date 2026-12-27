import math

def calculate_distance_km(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees) using Haversine formula.
    """
    if None in (lat1, lon1, lat2, lon2):
        return None
        
    try:
        lat1, lon1, lat2, lon2 = float(lat1), float(lon1), float(lat2), float(lon2)
    except (ValueError, TypeError):
        return None

    # Earth radius in kilometers
    R = 6371.0

    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(d_lat / 2.0) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(d_lon / 2.0) ** 2)
         
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    distance = R * c
    return round(distance, 2)

def normalize_city_match(city1, city2):
    """
    Simple fallback heuristic when GPS coordinates are unavailable.
    Returns 1.0 if cities match, 0.5 if not specified, 0.2 if different.
    """
    if not city1 or not city2:
        return 0.5
    return 1.0 if city1.strip().lower() == city2.strip().lower() else 0.2
