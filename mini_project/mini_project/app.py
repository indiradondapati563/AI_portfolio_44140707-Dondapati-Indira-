
import streamlit as st
import pandas as pd
import json
import os

from pathlib import Path
from groq import Groq


# --------------------------------------------------
# 1. PAGE SETTINGS
# --------------------------------------------------

st.set_page_config(
    page_title="Real Estate Listing Assistant",
    page_icon="🏠",
    layout="wide"
)

st.title("🏠 Real Estate Listing Assistant")
st.write("Find, compare and get AI-powered property recommendations.")


# --------------------------------------------------
# 2. REQUIRED DATASET COLUMNS
# --------------------------------------------------

REQUIRED_COLUMNS = [
    "listing_id",
    "locality",
    "bhk",
    "area_sqft",
    "price_lakhs",
    "furnishing",
    "amenities"
]


# --------------------------------------------------
# 3. GROQ API KEY
# --------------------------------------------------

def get_api_key():

    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        if key:
            return key
    except Exception:
        pass

    return os.getenv("GROQ_API_KEY", "")


# --------------------------------------------------
# 4. LOAD DATASET
# --------------------------------------------------

st.header("📂 Upload Property Dataset")

default_file = Path("data/dataset.json")

use_default = False

if default_file.exists():
    use_default = st.checkbox(
        "Load default dataset from data/dataset.json",
        value=True
    )

uploaded_file = st.file_uploader(
    "Upload your property CSV or JSON file",
    type=["csv", "json"]
)

df = None

try:

    if uploaded_file is not None:

        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file)

        else:
            data = json.load(uploaded_file)

            if isinstance(data, dict):
                data = data.get("properties", data.get("data", data))

            df = pd.DataFrame(data)

    elif use_default:

        if default_file.exists():
            with open(default_file, "r", encoding="utf-8") as file:
                data = json.load(file)

            if isinstance(data, dict):
                data = data.get("properties", data.get("data", data))

            df = pd.DataFrame(data)

except Exception as e:
    st.error(f"Unable to load dataset: {e}")


if df is None:

    st.info(
        "Upload your property CSV/JSON file or select the default dataset."
    )

    st.stop()


# --------------------------------------------------
# 5. DATA VALIDATION
# --------------------------------------------------

missing_columns = [
    column for column in REQUIRED_COLUMNS
    if column not in df.columns
]

if missing_columns:

    st.error(
        "Your dataset is missing these columns: "
        + ", ".join(missing_columns)
    )

    st.stop()


if df.empty:
    st.error("The uploaded dataset is empty.")
    st.stop()


# Prepare numeric columns

df["price_lakhs"] = pd.to_numeric(
    df["price_lakhs"], errors="coerce"
)

df["area_sqft"] = pd.to_numeric(
    df["area_sqft"], errors="coerce"
)

df["bhk"] = pd.to_numeric(
    df["bhk"], errors="coerce"
)

df = df.dropna(
    subset=["listing_id", "locality", "price_lakhs"]
).copy()

df["listing_id"] = df["listing_id"].astype(str)

df["price_per_sqft"] = (
    df["price_lakhs"] * 100000 / df["area_sqft"]
)

st.success("Property dataset loaded and validated successfully!")

st.subheader("🏘️ Property Listings")
st.dataframe(df, use_container_width=True)


# --------------------------------------------------
# 6. DATASET OVERVIEW
# --------------------------------------------------

st.header("📊 Dataset Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Properties", len(df))

with col2:
    st.metric("Total Localities", df["locality"].nunique())

with col3:
    st.metric(
        "Average BHK",
        round(df["bhk"].mean(), 1)
        if df["bhk"].notna().any() else "N/A"
    )


# --------------------------------------------------
# 7. MISSING VALUES
# --------------------------------------------------

st.subheader("🔍 Missing Values")
st.dataframe(
    df.isnull().sum().rename("Missing Values").to_frame()
)


# --------------------------------------------------
# 8. PROPERTY SEARCH
# --------------------------------------------------

st.header("🔎 Search Properties")

search_locality = st.text_input(
    "Enter a locality name"
)

if search_locality:

    search_results = df[
        df["locality"].astype(str).str.contains(
            search_locality,
            case=False,
            na=False
        )
    ]

    st.write("Search Results:")
    st.dataframe(search_results, use_container_width=True)

    st.write("Properties Found:", len(search_results))


# --------------------------------------------------
# 9. PROPERTY FILTERS
# --------------------------------------------------

st.header("🏡 Filter Properties")

localities = sorted(
    df["locality"].dropna().astype(str).unique().tolist()
)

furnishing_options = sorted(
    df["furnishing"].dropna().astype(str).unique().tolist()
)

bhk_options = sorted(
    df["bhk"].dropna().unique().tolist()
)

col1, col2 = st.columns(2)

with col1:

    selected_locality = st.selectbox(
        "Choose Locality",
        ["All"] + localities
    )

    selected_bhk = st.selectbox(
        "Choose BHK",
        ["All"] + bhk_options
    )

with col2:

    selected_furnishing = st.selectbox(
        "Choose Furnishing",
        ["All"] + furnishing_options
    )

    max_price = st.slider(
        "Maximum Price (Lakhs)",
        min_value=0.0,
        max_value=float(df["price_lakhs"].max()),
        value=float(df["price_lakhs"].max())
    )


def filter_properties(
    data,
    locality="All",
    bhk="All",
    furnishing="All",
    budget=None,
    min_area=0
):

    result = data.copy()

    if locality != "All":
        result = result[
            result["locality"].astype(str) == str(locality)
        ]

    if bhk != "All":
        result = result[result["bhk"] == float(bhk)]

    if furnishing != "All":
        result = result[
            result["furnishing"].astype(str) == str(furnishing)
        ]

    if budget is not None:
        result = result[result["price_lakhs"] <= float(budget)]

    result = result[
        result["area_sqft"].fillna(0) >= float(min_area)
    ]

    return result


filtered_properties = filter_properties(
    df,
    selected_locality,
    selected_bhk,
    selected_furnishing,
    max_price
)

st.subheader("Filtered Properties")

st.dataframe(
    filtered_properties,
    use_container_width=True
)

st.write("Properties Found:", len(filtered_properties))


# --------------------------------------------------
# 10. DOWNLOAD PROPERTY REPORT
# --------------------------------------------------

st.header("📥 Download Property Report")

csv_data = filtered_properties.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Filtered Properties",
    data=csv_data,
    file_name="filtered_properties.csv",
    mime="text/csv"
)


# --------------------------------------------------
# 11. PRICE ANALYSIS
# --------------------------------------------------

st.header("💰 Property Price Analysis")

col1, col2 = st.columns(2)

with col1:

    st.metric(
        "Average Property Price",
        f"₹ {df['price_lakhs'].mean():.2f} Lakhs"
    )

with col2:

    average_sqft = df["price_per_sqft"].mean()

    st.metric(
        "Average Price per Sq Ft",
        f"₹ {average_sqft:,.2f}"
        if pd.notna(average_sqft) else "N/A"
    )


# --------------------------------------------------
# 12. DATA VISUALIZATION
# --------------------------------------------------

st.header("📈 Property Data Visualization")

st.subheader("Average Property Price by Locality")

locality_prices = (
    df.groupby("locality")["price_lakhs"].mean()
)

st.bar_chart(locality_prices)

st.subheader("Property Price Distribution")

st.line_chart(df["price_lakhs"].dropna())


# --------------------------------------------------
# 13. PROPERTY COMPARISON
# --------------------------------------------------

st.header("⚖️ Compare Properties")

property_ids = df["listing_id"].tolist()

if len(property_ids) >= 2:

    col1, col2 = st.columns(2)

    with col1:
        property1 = st.selectbox(
            "Select First Property",
            property_ids,
            key="compare_property1"
        )

    with col2:
        property2 = st.selectbox(
            "Select Second Property",
            property_ids,
            index=1,
            key="compare_property2"
        )

    if property1 != property2:

        first = df[df["listing_id"] == property1].iloc[0]
        second = df[df["listing_id"] == property2].iloc[0]

        comparison = pd.DataFrame({
            "Feature": [
                "Locality",
                "BHK",
                "Area (Sq Ft)",
                "Price (Lakhs)",
                "Furnishing",
                "Amenities"
            ],
            "Property 1": [
                first["locality"],
                first["bhk"],
                first["area_sqft"],
                first["price_lakhs"],
                first["furnishing"],
                first["amenities"]
            ],
            "Property 2": [
                second["locality"],
                second["bhk"],
                second["area_sqft"],
                second["price_lakhs"],
                second["furnishing"],
                second["amenities"]
            ]
        })

        st.dataframe(comparison, use_container_width=True)

    else:
        st.warning("Please choose two different properties.")

else:
    st.warning("At least two properties are required for comparison.")


# --------------------------------------------------
# 14. EMI CALCULATOR
# --------------------------------------------------

st.header("🧮 Home Loan EMI Calculator")

loan_col1, loan_col2, loan_col3 = st.columns(3)

with loan_col1:
    loan_amount = st.number_input(
        "Loan Amount (Lakhs)",
        min_value=0.0,
        value=50.0
    )

with loan_col2:
    annual_interest = st.number_input(
        "Annual Interest Rate (%)",
        min_value=0.0,
        value=8.5
    )

with loan_col3:
    years = st.number_input(
        "Loan Period (Years)",
        min_value=1,
        max_value=40,
        value=20
    )

monthly_rate = annual_interest / 12 / 100
months = int(years * 12)

if monthly_rate > 0:

    emi = (
        loan_amount * 100000 * monthly_rate
        * (1 + monthly_rate) ** months
        / ((1 + monthly_rate) ** months - 1)
    )

else:
    emi = loan_amount * 100000 / months

st.metric(
    "Monthly EMI",
    f"₹ {emi:,.2f}"
)


# --------------------------------------------------
# 15. PROPERTY LOCATION MAP
# --------------------------------------------------

st.header("🗺️ Property Location Map")

if "latitude" in df.columns and "longitude" in df.columns:

    map_data = df[["latitude", "longitude"]].copy()

    map_data["latitude"] = pd.to_numeric(
        map_data["latitude"], errors="coerce"
    )

    map_data["longitude"] = pd.to_numeric(
        map_data["longitude"], errors="coerce"
    )

    map_data = map_data.dropna()

    if not map_data.empty:
        st.map(map_data)
    else:
        st.warning("No valid latitude and longitude values found.")

else:

    st.info(
        "Your dataset does not contain latitude and longitude columns. "
        "Add these columns to show property locations on the map."
    )


# --------------------------------------------------
# 16. AI PROPERTY RECOMMENDATIONS
# --------------------------------------------------

st.header("⭐ AI Property Recommendations")

st.write(
    "Describe the property you want. AI will understand your request "
    "and search the dataset."
)

user_request = st.text_area(
    "Describe your property requirements",
    placeholder=(
        "Example: I need a 2 BHK furnished house in Chennai "
        "under 100 lakhs with parking."
    )
)

if st.button("🤖 Understand My Request"):

    api_key = get_api_key()

    if not api_key:
        st.error(
            "Groq API key not found. Check .streamlit/secrets.toml."
        )

    elif not user_request.strip():
        st.warning("Please enter your property requirements.")

    else:

        try:

            client = Groq(api_key=api_key)

            extraction_prompt = f"""
You are a real estate assistant.

Extract the user's property requirements.

Return ONLY a valid JSON object with these keys:

{{
    "locality": "locality name or All",
    "bhk": "number or All",
    "max_price_lakhs": 100,
    "min_area_sqft": 0,
    "furnishing": "furnishing type or All",
    "amenities_required": []
}}

Use null for unknown numeric values.
Use an empty list if no amenities are requested.

User request:
{user_request}
"""

            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {
                        "role": "system",
                        "content": "Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": extraction_prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0
            )

            extracted = json.loads(
                response.choices[0].message.content
            )

            st.session_state["ai_preferences"] = extracted

            st.success("AI successfully understood your request!")

        except Exception as e:
            st.error(f"AI request failed: {e}")


# --------------------------------------------------
# 17. EDITABLE AI PREFERENCES
# --------------------------------------------------

if "ai_preferences" in st.session_state:

    preferences = st.session_state["ai_preferences"]

    st.subheader("✏️ Edit Your AI Preferences")

    ai_locality = preferences.get("locality") or "All"

    if ai_locality not in localities:
        ai_locality = "All"

    locality_index = (
        localities.index(ai_locality) + 1
        if ai_locality in localities else 0
    )

    ai_locality = st.selectbox(
        "AI Preferred Locality",
        ["All"] + localities,
        index=locality_index,
        key="ai_locality"
    )

    bhk_value = preferences.get("bhk")

    if bhk_value is None:
        ai_bhk = "All"
    else:
        try:
            ai_bhk = float(bhk_value)
        except (ValueError, TypeError):
            ai_bhk = "All"

    if ai_bhk not in bhk_options:
        ai_bhk = "All"

    bhk_index = (
        bhk_options.index(ai_bhk) + 1
        if ai_bhk in bhk_options else 0
    )

    ai_bhk = st.selectbox(
        "AI Preferred BHK",
        ["All"] + bhk_options,
        index=bhk_index,
        key="ai_bhk"
    )

    ai_furnishing = preferences.get("furnishing") or "All"

    if ai_furnishing not in furnishing_options:
        ai_furnishing = "All"

    furnishing_index = (
        furnishing_options.index(ai_furnishing) + 1
        if ai_furnishing in furnishing_options else 0
    )

    ai_furnishing = st.selectbox(
        "AI Preferred Furnishing",
        ["All"] + furnishing_options,
        index=furnishing_index,
        key="ai_furnishing"
    )

    ai_budget = preferences.get("max_price_lakhs")

    if ai_budget is None:
        ai_budget = float(df["price_lakhs"].max())

    try:
        ai_budget = float(ai_budget)
    except (ValueError, TypeError):
        ai_budget = float(df["price_lakhs"].max())

    ai_budget = max(
        0.0,
        min(ai_budget, float(df["price_lakhs"].max()))
    )

    ai_budget = st.number_input(
        "AI Maximum Budget (Lakhs)",
        min_value=0.0,
        max_value=float(df["price_lakhs"].max()),
        value=ai_budget,
        key="ai_budget"
    )

    ai_min_area = preferences.get("min_area_sqft")

    if ai_min_area is None:
        ai_min_area = 0

    try:
        ai_min_area = float(ai_min_area)
    except (ValueError, TypeError):
        ai_min_area = 0

    ai_min_area = max(
        0.0,
        min(ai_min_area, float(df["area_sqft"].max()))
    )

    ai_min_area = st.number_input(
        "Minimum Area (Sq Ft)",
        min_value=0.0,
        max_value=float(df["area_sqft"].max()),
        value=ai_min_area,
        key="ai_min_area"
    )

    if st.button("🔍 Find Matching Properties"):

        # Pandas filtering happens BEFORE the AI recommendation call.

        ai_filtered = filter_properties(
            df,
            ai_locality,
            ai_bhk,
            ai_furnishing,
            ai_budget,
            ai_min_area
        )

        amenities_required = preferences.get(
            "amenities_required", []
        )

        if isinstance(amenities_required, list):

            for amenity in amenities_required:

                ai_filtered = ai_filtered[
                    ai_filtered["amenities"].astype(str).str.contains(
                        str(amenity),
                        case=False,
                        na=False
                    )
                ]

        st.write("Matching Properties:", len(ai_filtered))

        st.dataframe(
            ai_filtered,
            use_container_width=True
        )

        if ai_filtered.empty:

            st.warning(
                "No properties match these requirements. "
                "Try changing your preferences."
            )

        else:

            api_key = get_api_key()

            if not api_key:

                st.warning(
                    "Groq API key is missing. "
                    "The matching properties are shown above, "
                    "but AI explanations are unavailable."
                )

            else:

                try:

                    client = Groq(api_key=api_key)

                    # Send ONLY filtered properties to AI.

                    safe_columns = [
                        "listing_id",
                        "locality",
                        "bhk",
                        "area_sqft",
                        "price_lakhs",
                        "furnishing",
                        "amenities"
                    ]

                    property_data = ai_filtered[
                        safe_columns
                    ].head(50).to_dict(orient="records")

                    recommendation_prompt = f"""
You are a real estate recommendation assistant.

Recommend up to 5 suitable properties from the supplied data.

Return ONLY valid JSON in this format:

{{
    "recommendations": [
        {{
            "listing_id": "exact listing ID",
            "reason": "short explanation"
        }}
    ]
}}

Rules:
1. Only use listing IDs present in the supplied data.
2. Never invent a property or listing ID.
3. Recommend the most suitable properties.
4. If no suitable property exists, return an empty list.

Filtered properties:
{json.dumps(property_data, default=str)}

User requirements:
{json.dumps(preferences, default=str)}
"""

                    response = client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=[
                            {
                                "role": "system",
                                "content": "Return only valid JSON."
                            },
                            {
                                "role": "user",
                                "content": recommendation_prompt
                            }
                        ],
                        response_format={"type": "json_object"},
                        temperature=0
                    )

                    result = json.loads(
                        response.choices[0].message.content
                    )

                    recommendations = result.get(
                        "recommendations", []
                    )

                    # Python verifies every returned ID.

                    valid_ids = set(
                        ai_filtered["listing_id"].astype(str)
                    )

                    verified = []

                    for item in recommendations:

                        listing_id = str(
                            item.get("listing_id", "")
                        )

                        if listing_id in valid_ids:

                            verified.append({
                                "listing_id": listing_id,
                                "reason": str(
                                    item.get("reason", "")
                                )
                            })

                    if verified:

                        verified_df = pd.DataFrame(verified)

                        final_results = ai_filtered.merge(
                            verified_df,
                            on="listing_id",
                            how="inner"
                        )

                        st.subheader("🏆 Verified AI Recommendations")

                        for _, property_row in final_results.iterrows():

                            with st.container(border=True):

                                st.write(
                                    f"### 🏠 Listing: "
                                    f"{property_row['listing_id']}"
                                )

                                st.write(
                                    "Locality:",
                                    property_row["locality"]
                                )

                                st.write(
                                    "BHK:",
                                    property_row["bhk"]
                                )

                                st.write(
                                    "Area:",
                                    property_row["area_sqft"],
                                    "Sq Ft"
                                )

                                st.write(
                                    "Price:",
                                    property_row["price_lakhs"],
                                    "Lakhs"
                                )

                                st.write(
                                    "AI Reason:",
                                    property_row["reason"]
                                )

                        st.success(
                            "All displayed AI recommendations "
                            "passed the listing ID verification."
                        )

                    else:

                        st.warning(
                            "AI did not return any valid property IDs."
                        )

                except Exception as e:

                    st.error(
                        f"Unable to generate AI recommendations: {e}"
                    )


# --------------------------------------------------
# 18. RESPONSIBLE AI NOTE
# --------------------------------------------------

st.divider()

st.subheader("🛡️ Responsible AI")

st.write(
    "AI recommendations are generated only from properties "
    "that match the selected dataset filters. Listing IDs are "
    "checked in Python before recommendations are displayed. "
    "Property details and prices should be independently verified "
    "before making a purchase decision."
)

st.caption(
    "Real Estate Listing Assistant | Streamlit + Pandas + Groq AI"
)
