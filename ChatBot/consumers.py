import json
from channels.generic.websocket import AsyncWebsocketConsumer
from .views import get_chatbot_response
import asyncio  

class ChatConsumer(AsyncWebsocketConsumer):
    chat_histories = {'data': []}

    async def connect(self):
        await self.accept()
        self.ping_task = asyncio.create_task(self.send_periodic_pings())
        print("WebSocket connected.")

    async def disconnect(self, close_code):
        if self.ping_task:
            self.ping_task.cancel()
        print(f"WebSocket disconnected: {close_code}")

    async def receive(self, text_data):
        try:

            self.chat_histories['data'].append({"role": "user", "content": text_data})

            # response_data = await asyncio.to_thread(get_chatbot_response, text_data, self.chat_histories)
            response_data = await get_chatbot_response(text_data, self.chat_histories)
            # import pdb;pdb.set_trace()

            self.chat_histories['data'].append({"role": "assistant", "content": response_data})

            await self.send(text_data=json.dumps(response_data))

        except Exception as e:
            error_message = f"❌ Error processing message: {str(e)}"
            print(error_message)
            await self.send(text_data=json.dumps({"error": error_message}))

    async def send_periodic_pings(self):
        try:
            while True:
                await asyncio.sleep(10)
                await self.send(text_data=json.dumps({"type": "ping"}))
        except asyncio.CancelledError:
            print("Ping task canceled gracefully.")
        except Exception as e:
            print(f"❌ Ping failed: {e}")
