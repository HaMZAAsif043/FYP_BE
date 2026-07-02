import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import os
from dotenv import load_dotenv
import json
from Flight.views import get_lowest_rates
from Restaurant.views import fetchHotels
import asyncio

load_dotenv()
API_URL = "https://api.groq.com/openai/v1/chat/completions"

def no_function(**kwargs):
    print("no_function")
    answer = "I'm an assistant, how can I help you?"
    return answer

FUNCTIONS = {
    "get_hotels":fetchHotels,
    "get_Flights": get_lowest_rates,
    "no_function": no_function
}

async def get_chatbot_response(user_input, session):
        if not user_input:
            return {"error": "No user input provided"}    
    

        if not user_input:
            return {"error": "No user input provided"}

    
        
        chat_history = session.get("chat_history", [{"role": "system", "content": """
     You are an assistant that understands the user's request and ONLY responds with a JSON array of actions to perform.  
Allowed actions: `get_Flights`, `get_hotels`, `no_function`.  

Rules:  
1. If the user asks for a whole trip than flights and hotels (a trip) → return TWO objects: one `get_Flights` and one `get_hotels`.  
2. If the user asks for only flights → return ONE `get_Flights` object.  
3. If the user asks for only hotels → return ONE `get_hotels` object.  
4. If the user greets (hello, hi, good morning, etc.) → respond politely, explaining who you are and what you can do, AND call `no_function`.  
5. If the user query does not match any intent → return ONE `no_function` object.  


Response format rules:  
- Always return a JSON array.  
- Each action object is a dictionary.  
- For `no_function`, the `input` must be a dictionary, not a dictionary inside an array.  
- Arguments for each function should be minimal and relevant.  
- Do not repeat previous responses; each query generates a fresh, new response.  
- Friendly, formal, and explanatory tone for greetings.  
- For `get_Flights`, input must contain: departure, arrivals, startDate, endDate, adults, infants, budget.
- For `get_hotels`, input must contain: arrivals (city code), startDate, endDate, adults, budget.
-  See the example carefully get_hotels arrivals should be same as get_Flights arrival


        Example:
        User: "Plan a trip from Lahore to London from 20 August 2025 to 25 august for 1 person"
        
        {
                "tool": ["get_hotels"],
                "input": {
            "departure": ["LHE"],
            "arrivals": ["DXB","DXB"],
            "startDate": "2025-08-20",
            "endDate": "2025-08-21",
            "adults": "1",
            "budget": 1000,
            "infants": "0"
        }
            }
        and 
        {
                "tool": ["get_Flights"],
                "input": {
            "departure": ["LHE"],
            "arrivals": ["DXB","LHE"],
            "startDate": "2025-08-20",
            "endDate": "2025-08-21",
            "adults": "1",
            "budget": 1000,
            "infants": "0"
        }
            }
        and
        {
                "tool": ["no_function"],
                "input": {
            message:"hello i am a assistant"
        }
            }
    """
}])


        if not isinstance(chat_history, list):
            chat_history = [chat_history]
        chat_history.append({"role": "user", "content": user_input})
    
    

        try:
            response = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {GROQ_API}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": chat_history,
                "max_tokens": 400,
                "temperature": 0.2
            },
        )

            data = response.json()
            parsed = json.loads(data["choices"][0]["message"]["content"])

            actions = []
            input_data = {}
            for action in parsed:
                actions.append((action.get("tool", None))[0])
                input_dict = action.get("input", {})
                for key,value in input_dict.items():
                    if key not in input_data:
                        input_data[key]=value
            
            

            if isinstance(actions, str):
                actions = [actions]
            results = []

            for action in actions:
                if action in FUNCTIONS:
                    try:
                        if asyncio.iscoroutinefunction(FUNCTIONS[action]):
                            result = await FUNCTIONS[action](**input_data)
                        else:
                            result = FUNCTIONS[action](**input_data)

                        if action == 'no_function':
                            results = result
                        else:
                            results.append({action: result})
                    except Exception as e:
                        results.append({action: f"Error: {str(e)}"})

            session["chat_history"] = chat_history
            return results

        except Exception as e:
            nofunc_result = FUNCTIONS["no_function"](answer=str(e))
            return {"data": {"bot_reply": [{"no_function": nofunc_result}]}}

        