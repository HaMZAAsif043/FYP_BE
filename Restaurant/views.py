import asyncio
import aiohttp
import os
import requests
from .helpers import format_hotel_data
from dotenv import load_dotenv
load_dotenv()

BASE_URL = 'https://test.api.amadeus.com' 
BASE_URL1 = "https://test.api.amadeus.com/v2"


async def hotel_data(city_code,checkInDate, checkOutDate, adults, access_token,star,all_hotels):
    
    if star:
        url = f"{BASE_URL}/v1/reference-data/locations/hotels/by-city?cityCode={city_code}&ratings={star}&hotelSource=ALL"
    else:
        url = f"{BASE_URL}/v1/reference-data/locations/hotels/by-city?cityCode={city_code}&hotelSource=ALL"

       
    async with aiohttp.ClientSession() as session:
        if not access_token:
            return
        headers = {'Authorization': f'Bearer {access_token}'}
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                hotel_data = await response.json()
               
            else:
                return f"Error fetching hotel data: {response.status}"
        if not hotel_data:
            return
        hotel_ids = [hotel['hotelId'] for hotel in hotel_data['data']]
        hotel_ids = hotel_ids[:20] if len(hotel_ids) > 20 else hotel_ids
        
        base_url = f"{BASE_URL}/v3/shopping/hotel-offers"
        # base_url = "https://api.amadeus.com/v3/shopping/hotel-offers"
        from datetime import datetime
        checkInDate = datetime.strptime(checkInDate, "%Y-%m-%d").strftime("%Y-%m-%d")
        checkOutDate = datetime.strptime(checkOutDate, "%Y-%m-%d").strftime("%Y-%m-%d")
        adults = int(adults)

        payload = {
            # "hotelIds": ",".join(hotel_ids),
            "hotelIds": "MCLONGHM",
            "bestRateOnly":"true" if all_hotels else "false",
            "checkInDate" : f"{checkInDate}",
            "checkOutDate" : f"{checkOutDate}",
            "adults": str(adults),
            "currency" : "USD"
            }

        async with session.get(base_url, headers=headers,params = payload) as response:
            
            if response.status == 200:
                hotel_offers_data = await response.json()
            else:
                return (f"Error fetching hotel offers: {response.status}")
        if hotel_offers_data and isinstance(hotel_offers_data, dict):

            extracted_data = format_hotel_data(hotel_offers_data,city_code,checkOutDate)
            
            return {'details':extracted_data}
        else:
            return {"Result":"Not Found"}


async def fetch_all_city_data(city_codes, check_in_date, check_out_date, adults,access_token,star = None,all_hotels = 'true'):
    
    tasks = [
        hotel_data(city_code, check_in_date, check_out_date, adults,access_token,star,all_hotels)
        for city_code in city_codes
    ]
    return await asyncio.gather(*tasks)  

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



async def fetchHotels(**data):
        print("restaurant running")
        print(data)
        try:
            iataCodes = data.get('iataCodes') or data.get('arrivals',["LHR", "LGW", "STN", "LTN"])
            startDate = data.get('startDate')
            endDate = data.get('endDate')
            adults = data.get('adults')
            
            token = get_access_token()
            # if not token:
            #         return ({"error": "Access token retrieval failed"})
            # if not all([iataCodes, startDate, endDate, adults, token]):
            #     return ({'error': 'Missing required fields'})

            # loop = asyncio.new_event_loop()
            # asyncio.set_event_loop(loop)
            # hotels = loop.run_until_complete(fetch_all_city_data(iataCodes, startDate, endDate, adults, token))
            # loop.close()
            import asyncio

            if not token:
                return {"success": False, "message": "Unable to retrieve access token."}

            async def run_search():
                return await fetch_all_city_data(iataCodes, startDate, endDate, adults, token)

            try:
                # Always create a new event loop and run it
                # loop = asyncio.new_event_loop()
                # asyncio.set_event_loop(loop)
                # hotels = loop.run_until_complete(run_search())
                return await run_search()
            except Exception as e:
                return {"success": False, "message": f"hotels search failed: {str(e)}"}

            return ({'hotels': hotels})

        except Exception as e:
            return ({'error': str(e)})

