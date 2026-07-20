import json
from channels.generic.websocket import AsyncWebsocketConsumer
from .views import get_chatbot_response
from Auth.models import AuthToken
import asyncio
from urllib.parse import parse_qs

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        query = parse_qs(self.scope.get('query_string', b'').decode())
        token = query.get('token', [None])[0]
        if token:
            try:
                tk = await AuthToken.objects.select_related('user').aget(token=token)
                self.user_email = tk.user.email
                print(f"Authorized WebSocket: {tk.user.email}")
            except AuthToken.DoesNotExist:
                self.user_email = 'guest'
                print("WebSocket: invalid token, using guest")
        else:
            self.user_email = 'guest'
            print("WebSocket: no token, using guest")
        self.chat_histories = {'chat_history': []}
        await self.accept()
        self.ping_task = asyncio.create_task(self.send_periodic_pings())
        print(f"WebSocket connected (user: {self.user_email}).")

    async def disconnect(self, close_code):
        if self.ping_task:
            self.ping_task.cancel()
        print(f"WebSocket disconnected: {close_code}")

    async def receive(self, text_data):
        try:
            self.chat_histories['chat_history'].append({"role": "user", "content": text_data})
            response_data = await get_chatbot_response(text_data, self.chat_histories)
            self.chat_histories['chat_history'].append({"role": "assistant", "content": response_data})
            await self.send(text_data=json.dumps(response_data))
        except Exception as e:
            error_message = f"Error processing message: {str(e)}"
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
            print(f"Ping failed: {e}")
