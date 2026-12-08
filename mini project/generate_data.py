
import pandas as pd
import random
import os

random.seed(42)

localities = [
    "Chennai", "Tambaram", "Velachery", "Adyar",
    "Porur", "OMR", "Sholinganallur", "Medavakkam",
    "Anna Nagar", "Chromepet"
]

furnishing_options = ["Unfurnished", "Semi", "Full"]

amenities_list = [
    "Lift;Parking",
    "Gym;Swimming Pool",
    "Security;Power Backup",
    "Lift;Security;Parking",
    "Garden;Children Play Area",
    "Gym;Parking;Power Backup",
    "Swimming Pool;Security",
    "Parking;Garden"
]

properties = []

for i in range(1, 81):
    properties.append({
        "listing_id": f"P{i:03d}",
        "locality": random.choice(localities),
        "bhk": random.choice([1, 2, 3, 4]),
        "area_sqft": random.randint(500, 2500),
        "price_lakhs": random.randint(25, 200),
        "furnishing": random.choice(furnishing_options),
        "amenities": random.choice(amenities_list)
    })

df = pd.DataFrame(properties)

os.makedirs("data", exist_ok=True)
df.to_csv("data/property_listings.csv", index=False)

print("80 property records created successfully!")
