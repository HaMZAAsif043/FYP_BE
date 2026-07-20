from typing import Any, Dict, List
from .weather_agent import WeatherAgent
from .location_agent import LocationAgent
from .currency_agent import CurrencyAgent
from .flight_agent import FlightAgent
from .hotel_agent import HotelAgent


class TravelMateOrchestrator:
    def __init__(self):
        self.agents = {
            "get_weather": WeatherAgent(),
            "get_locations": LocationAgent(),
            "get_currency": CurrencyAgent(),
            "get_Flights": FlightAgent(),
            "get_hotels": HotelAgent(),
        }

    def get_agent_names(self) -> List[str]:
        return list(self.agents.keys())

    def get_system_prompt(self) -> str:
        return """You are a travel assistant that understands user requests and responds with a JSON array of actions.
Allowed actions: {actions}.

Rules:
1. For a full trip (flights + hotels) → return TWO objects: one get_Flights and one get_hotels
2. For only flights → return ONE get_Flights object
3. For only hotels → return ONE get_hotels object
4. For weather → return ONE get_weather object with input: {{"city": "CityName"}}
5. For locations/attractions → return ONE get_locations object with input: {{"query": "search term"}}
6. For currency conversion → return ONE get_currency object with input: {{"amount": 100, "from_currency": "USD", "to_currency": "PKR"}}
7. For greetings → explain who you are and what you can do, call no_function
8. For anything else → return ONE no_function object

Response format: Always return a JSON array.
Each action: {{"tool": ["action_name"], "input": {{...}}}}

Examples:
Flights: [{{"tool": ["get_Flights"], "input": {{"departure": ["LHE"], "arrivals": ["DXB"], "startDate": "2025-08-20", "endDate": "2025-08-21", "adults": "1", "budget": 1000, "infants": "0"}}}}]
Weather: [{{"tool": ["get_weather"], "input": {{"city": "Lahore"}}}}]
Currency: [{{"tool": ["get_currency"], "input": {{"amount": 100, "from_currency": "USD", "to_currency": "PKR"}}}}]
Locations: [{{"tool": ["get_locations"], "input": {{"query": "top attractions in Paris"}}}}]
Greeting: [{{"tool": ["no_function"], "input": {{"message": "Hello! I am TravelMate AI, your travel assistant. I can help you search flights, hotels, check weather, find locations, and convert currency."}}}}]
"""

    async def execute(self, action: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        agent = self.agents.get(action)
        if not agent:
            return {"error": f"Unknown action: {action}"}
        return await agent.process(**input_data)
