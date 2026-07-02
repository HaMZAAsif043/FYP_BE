from django.http import JsonResponse
import aiohttp
import asyncio
import os
import requests
import pandas as pd
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import json
from dotenv import load_dotenv
load_dotenv()

Dictionary_for_flight_data = {}
# BASE_URL = "https://api.amadeus.com/v1"
# BASE_URL1 = "https://api.amadeus.com/v2"
BASE_URL = 'https://test.api.amadeus.com' 
BASE_URL1 = "https://test.api.amadeus.com/v2"



def get_access_token():
    try:

        client_id = os.getenv('AMADEUS_CLIENT_ID')
        client_secret = os.getenv('AMADEUS_CLIENT_SECRET')
        # token_url = f"{BASE_URL}/security/oauth2/token"
        token_url = f"{BASE_URL}/v1/security/oauth2/token" 

        response = requests.post(
            token_url,
            data={
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret
            }
        )
        if response.status_code == 200:
            token = response.json().get('access_token')
            return token
        else:
            return None
    except Exception as e:
        return None

def get_airport_name(iata_code):
    file_path = os.path.join(settings.BASE_DIR, 'airports.csv')
    airport_df = pd.read_csv(file_path, encoding='Windows-1252')
    airport_row = airport_df[airport_df['IATA CODE'] == iata_code]

    if not airport_row.empty:
        return airport_row['Airport Name'].values[0]
    else:
        return "Unknown Airport"

def format_flight_data(flight_offer):
    formatted_segments = []
    for i in range(len(flight_offer['itineraries'])):
        itinerary = flight_offer.get('itineraries')[i]
        list_for_flight = []
        for segment in itinerary['segments']: 
            airline_code = segment['carrierCode']
            airline_name = airline_code
            departure = segment['departure']
            arrival = segment['arrival']
            list_for_flight.append({
                "AirlineName": airline_name,
                "arrivalIATA":arrival['iataCode'],
                "FlightNumber": segment['number'],
                "Aircraft": segment['aircraft']['code'],
                "Departure": f"{get_airport_name(departure['iataCode'])} - {departure['at']}",
                "Arrival": f"{get_airport_name(arrival['iataCode'])} - {arrival['at']}",
                "FlightDuration": segment['duration'].replace('PT', '').lower(),
                "NumberOfStops": segment['numberOfStops'],
            })
        formatted_segments.append(list_for_flight)
    budget = f"${flight_offer['price']['total']}"
    total_travel_time = flight_offer['itineraries'][0]['duration'].replace('PT', '').lower()
    return {
        "TotalBudget": budget,
        "TotalTravelTime": total_travel_time,
        "Segments": formatted_segments
    }


def filter_flights_by_budget(flight_offers, min_budget=0, max_budget="1200$"):
    max_budget = float(max_budget.replace('$', '').replace(',', ''))
    filtered_flights = [
        flight for flight in flight_offers
        if min_budget <= float(flight['TotalBudget'].replace('$', '').replace(',', '')) <= max_budget
    ]
    return filtered_flights

import asyncio  

async def fetch_flight(session, token, departure, arrival, departure_date, adults, infants, endDate):
    url = f"{BASE_URL1}/shopping/flight-offers"
    headers = {"Authorization": f"Bearer {token}"}
    if not infants:
        infants = "0"

    params = {
        "originLocationCode": departure[0] if isinstance(departure, list) else departure,
        "destinationLocationCode": arrival,
        "departureDate": departure_date,
        "returnDate": endDate,
        "adults": adults,
        "infants": infants,
        "currencyCode": "USD",
    }

    async with session.get(url, headers=headers, params=params) as response:
        if response.status == 200:
            data = await response.json()
            flight_offers = data.get("data", [])
            if flight_offers:
                Dictionary_for_flight_data[arrival] = flight_offers
                return format_flight_data(flight_offers[0])
            return None
        else:
            return {"error": f"Failed to fetch flights for {arrival}, status: {response.status}"}



async def fetch_all_flights(token, departure, arrivals, departure_date, adults,infants,endDate):
    async with aiohttp.ClientSession() as session:
        
        tasks = [fetch_flight(session, token, departure, arrival, departure_date, adults,infants,endDate) for arrival in arrivals]
        results = await asyncio.gather(*tasks)
        return [result for result in results if result is not None] 

# def flight_search(budget, departure, arrivals, startDate, endDate, adults,infants, token):
#     if not token:
#         return ({"success": False, "message": "Unable to retrieve access token."})
#     try:
#         loop = asyncio.get_running_loop()
#     except RuntimeError:
#         loop = asyncio.new_event_loop()
#         asyncio.set_event_loop(loop)
#     try:
#         flights = loop.run_until_complete(fetch_all_flights(token, departure, arrivals, startDate, adults,infants,endDate))
#         # filtered_flights = filter_flights_by_budget(flights, 0, budget)
#         return flights
#     except Exception as e:
#         return {"success": False, "message": f"Flight search failed: {str(e)}"}
import asyncio

async def flight_search(budget, departure, arrivals, startDate, endDate, adults, infants, token):
    if not token:
        return {"success": False, "message": "Unable to retrieve access token."}

    # async def run_search():
    try:
        return await fetch_all_flights(
            token, departure, arrivals, startDate, adults, infants, endDate
        )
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
    

    token = get_access_token()
    if not token:
        return {"error": "Access token retrieval failed"}
    

    flights = await flight_search(
        budget, departure, arrivals, startDate, endDate, adults, infants, token
    )

    return {"data": flights}


import sys, os, django

# go 2 directories up to reach "Main/Backend"
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Backend.settings")
django.setup()
# x = get_lowest_rates(**data)
# print(x)