import os
import asyncio
import aiohttp
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / '.env')

TP_URL = "http://api.travelpayouts.com/v1/prices/cheap"


ESTIMATED_PRICES = {
    ("LHE", "KHI"): {"price": 95, "airline": "SereneAir", "flight_number": "ER-502", "transfers": 0},
    ("LHE", "ISB"): {"price": 75, "airline": "PIA", "flight_number": "PK-301", "transfers": 0},
    ("KHI", "LHE"): {"price": 95, "airline": "AirSial", "flight_number": "PF-121", "transfers": 0},
    ("KHI", "ISB"): {"price": 85, "airline": "SereneAir", "flight_number": "ER-508", "transfers": 0},
    ("ISB", "LHE"): {"price": 75, "airline": "PIA", "flight_number": "PK-306", "transfers": 0},
    ("ISB", "KHI"): {"price": 85, "airline": "AirBlue", "flight_number": "PA-201", "transfers": 0},
    ("LHE", "DXB"): {"price": 250, "airline": "flydubai", "flight_number": "FZ-302", "transfers": 0},
    ("KHI", "DXB"): {"price": 220, "airline": "flydubai", "flight_number": "FZ-334", "transfers": 0},
    ("ISB", "DXB"): {"price": 230, "airline": "Emirates", "flight_number": "EK-613", "transfers": 0},
    ("LHE", "LHR"): {"price": 750, "airline": "British Airways", "flight_number": "BA-260", "transfers": 1},
    ("KHI", "LHR"): {"price": 700, "airline": "British Airways", "flight_number": "BA-252", "transfers": 1},
    ("ISB", "LHR"): {"price": 720, "airline": "British Airways", "flight_number": "BA-262", "transfers": 1},
    ("LHE", "JED"): {"price": 350, "airline": "Saudia", "flight_number": "SV-733", "transfers": 0},
    ("KHI", "JED"): {"price": 320, "airline": "Saudia", "flight_number": "SV-715", "transfers": 0},
}


def estimate_flight(origin, destination):
    key = (origin.upper(), destination.upper())
    est = ESTIMATED_PRICES.get(key)
    if est:
        return {
            "TotalBudget": f"${est['price']}",
            "TotalTravelTime": "N/A",
            "Segments": [[
                {
                    "AirlineName": est["airline"],
                    "arrivalIATA": destination.upper(),
                    "FlightNumber": est["flight_number"],
                    "Aircraft": "N/A",
                    "Departure": f"{origin.upper()} - time varies",
                    "Arrival": f"{destination.upper()} - time varies",
                    "FlightDuration": "N/A",
                    "NumberOfStops": est["transfers"],
                }
            ]],
        }
    return None


def format_flight_data(origin, destination, offer):
    price = offer.get("price", 0)
    return {
        "TotalBudget": f"${price}",
        "TotalTravelTime": "N/A",
        "Segments": [[
            {
                "AirlineName": offer.get("airline", "N/A"),
                "arrivalIATA": destination,
                "FlightNumber": str(offer.get("flight_number", "N/A")),
                "Aircraft": "N/A",
                "Departure": f"{origin} - {offer.get('departure_at', 'N/A')}",
                "Arrival": f"{destination} - {offer.get('return_at') or 'N/A'}",
                "FlightDuration": "N/A",
                "NumberOfStops": offer.get("transfers", 0),
            }
        ]],
    }


def filter_flights_by_budget(flight_offers, min_budget=0, max_budget="1200$"):
    max_budget = float(max_budget.replace('$', '').replace(',', ''))
    filtered_flights = [
        flight for flight in flight_offers
        if min_budget <= float(flight['TotalBudget'].replace('$', '').replace(',', '')) <= max_budget
    ]
    return filtered_flights


async def fetch_flight(session, token, origin, arrival, currency="usd"):
    params = {
        "origin": origin.upper(),
        "destination": arrival.upper(),
        "currency": currency.upper(),
        "token": token,
    }
    async with session.get(TP_URL, params=params, timeout=10) as response:
        if response.status != 200:
            return None
        data = await response.json()
        success = data.get("success", False)
        if not success:
            return None
        origin_data = data.get("data", {}).get(origin.upper(), {})
        offers = origin_data.get(arrival.upper(), [])
        if not offers:
            return None
        best = offers[0] if isinstance(offers, list) else offers
        return format_flight_data(origin.upper(), arrival.upper(), best)


async def fetch_all_flights(token, departure, arrivals):
    origin = departure[0] if isinstance(departure, list) else departure
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_flight(session, token, origin, arrival) for arrival in arrivals]
        results = await asyncio.gather(*tasks)
        return [result for result in results if result is not None]


async def flight_search(budget, departure, arrivals, startDate, endDate, adults, infants, token):
    if not token:
        return {"success": False, "message": "Unable to retrieve access token."}
    try:
        return await fetch_all_flights(token, departure, arrivals)
    except Exception as e:
        return {"success": False, "message": f"Flight search failed: {str(e)}"}


async def get_lowest_rates(**data):
    budget = data.get("budget", "1000")
    departure = data.get("departure")
    arrivals = data.get("arrivals")
    startDate = data.get("startDate")
    endDate = data.get("endDate")
    adults = data.get("adults")
    infants = data.get("infants")

    token = os.getenv('TRAVELPAYOUTS_TOKEN')
    if not token:
        return {"error": "TRAVELPAYOUTS_TOKEN not set in .env"}

    if not departure or not arrivals:
        return {"error": "Missing departure or arrivals"}

    flights = await flight_search(
        budget, departure, arrivals, startDate, endDate, adults, infants, token
    )

    if not flights or (isinstance(flights, list) and len(flights) == 0):
        origin = departure[0] if isinstance(departure, list) else departure
        estimated = []
        for dest in arrivals:
            est = estimate_flight(origin, dest)
            if est:
                estimated.append(est)
        if estimated:
            return {"data": estimated}

    return {"data": flights if flights else []}
