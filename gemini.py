import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Initialize Gemini
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def generate_flood_analysis(
    risk_score,
    risk_level,
    rainfall,
    flood_index,
    elevation,
    river_distance,
    historical_events
):
    prompt = f"""
    You are a flood risk analysis assistant for FloodPredict AI.

    Analyze the following flood risk assessment data:

    Risk Score: {risk_score}/100
    Risk Level: {risk_level}

    Environmental Factors:
    - Rainfall: {rainfall} mm
    - Flood Hazard Index: {flood_index}
    - Elevation: {elevation} meters
    - Distance to nearest river: {river_distance} meters
    - Historical flood events: {historical_events}

    Instructions:
    1. Explain the overall flood risk based on the provided data.
    2. Identify the factors contributing most to the risk.
    3. Provide practical recommendations to reduce flood impact.
    4. Provide early warning advice if the risk is HIGH or VERY HIGH.
    5. Do not calculate, modify, or invent the risk score.
    6. Do not invent missing environmental data.
    7. Keep the explanation clear and concise.

    Respond in English.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return response.text

    except Exception as e:
        return f"Unable to generate AI analysis: {str(e)}"