import requests
import pandas as pd
import time

# =====================================
# GOOGLE API KEY
# =====================================

API_KEY = "8bddc6ac3fmsh0826e78b22485a6p188f8fjsne41d92c17e43"

# =====================================
# USER INPUT
# =====================================

location = input("Enter location: ")

# =====================================
# GET LATITUDE & LONGITUDE
# =====================================

geo_url = "https://maps.googleapis.com/maps/api/geocode/json"

geo_params = {
    "address": location,
    "key": API_KEY
}

geo_response = requests.get(geo_url, params=geo_params)

geo_data = geo_response.json()

print("Geocode Response:", geo_data)

# =====================================
# CHECK LOCATION FOUND
# =====================================

if not geo_data["results"]:
    print("Location not found!")
    exit()

lat = geo_data["results"][0]["geometry"]["location"]["lat"]
lng = geo_data["results"][0]["geometry"]["location"]["lng"]

print("Latitude:", lat)
print("Longitude:", lng)

# =====================================
# SEARCH RESTAURANTS
# =====================================

places_url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"

places_params = {
    "location": f"{lat},{lng}",
    "radius": 5000,
    "type": "restaurant",
    "key": API_KEY
}

places_response = requests.get(places_url, params=places_params)

places_data = places_response.json()

print("Places Response:", places_data)

restaurants = []

# =====================================
# LOOP THROUGH RESTAURANTS
# =====================================

for place in places_data.get("results", []):

    name = place.get("name", "N/A")

    rating = place.get("rating", "N/A")

    address = place.get("vicinity", "N/A")

    place_id = place.get("place_id")

    # =====================================
    # GET PHONE NUMBER USING DETAILS API
    # =====================================

    details_url = "https://maps.googleapis.com/maps/api/place/details/json"

    details_params = {
        "place_id": place_id,
        "fields": "formatted_phone_number",
        "key": API_KEY
    }

    details_response = requests.get(details_url, params=details_params)

    details_data = details_response.json()

    phone = details_data.get("result", {}).get(
        "formatted_phone_number",
        "N/A"
    )

    restaurants.append({
        "Restaurant Name": name,
        "Phone Number": phone,
        "Google Rating": rating,
        "Address": address
    })

# =====================================
# CREATE DATAFRAME
# =====================================

df = pd.DataFrame(restaurants)

# =====================================
# SAVE EXCEL
# =====================================

filename = f"restaurants_{int(time.time())}.xlsx"

df.to_excel(filename, index=False)

print(f"\nExcel file '{filename}' created successfully!")