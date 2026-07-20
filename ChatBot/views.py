import uuid
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import os
from dotenv import load_dotenv
import json
import asyncio
import sys
from Auth.models import AuthToken
from .models import Chat, Message

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from mcp_travelmate.agents.orchestrator import TravelMateOrchestrator

load_dotenv()
API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API = os.getenv('GROQ_API')

orchestrator = TravelMateOrchestrator()


def no_function(**kwargs):
    msg = kwargs.get("message", kwargs.get("answer", "I'm an assistant, how can I help you?"))
    return msg


async def get_chatbot_response(user_input, session):
    if not user_input:
        return {"error": "No user input provided"}

    chat_history = session.get("chat_history", [])
    system_prompt = {
        "role": "system",
        "content": orchestrator.get_system_prompt()
    }
    if not chat_history or chat_history[0].get("role") != "system":
        chat_history.insert(0, system_prompt)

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
        raw = data["choices"][0]["message"]["content"]
        parsed = json.loads(raw)

        results = []
        for action in parsed:
            tool_name = action.get("tool", [None])[0]
            input_data = action.get("input", {})

            if not tool_name:
                continue

            if tool_name == "no_function":
                msg = input_data.get("message", input_data.get("answer", "Hello! I am TravelMate AI, your travel assistant. I can help you search flights, hotels, check weather, find locations, and convert currency."))
                return {"data": {"bot_reply": [{"no_function": msg}]}}

            result = await orchestrator.execute(tool_name, input_data)
            results.append({tool_name: result})

        session["chat_history"] = chat_history
        return results

    except json.JSONDecodeError:
        return {"data": {"bot_reply": [{"no_function": "I couldn't process that request. Please try again."}]}}
    except Exception as e:
        return {"data": {"bot_reply": [{"no_function": f"Sorry, an error occurred: {str(e)}"}]}}


def _resolve_user(request):
    auth = request.headers.get('Authorization', '')
    token_str = auth.replace('Bearer ', '') if auth.startswith('Bearer ') else ''
    if not token_str:
        return None
    try:
        tk = AuthToken.objects.select_related('user').get(token=token_str)
        return tk.user
    except AuthToken.DoesNotExist:
        return None


@csrf_exempt
@require_http_methods(["GET"])
def chat_history(request):
    user = _resolve_user(request)
    if not user:
        return JsonResponse({'error': 'unauthorized'}, status=401)

    limit = int(request.GET.get('limit', 20))
    starting_after = request.GET.get('starting_after')
    ending_before = request.GET.get('ending_before')

    qs = Chat.objects.filter(user=user)
    if starting_after:
        qs = qs.filter(created_at__gt=starting_after)
    if ending_before:
        qs = qs.filter(created_at__lt=ending_before)

    chats = list(qs.order_by('-created_at')[:limit].values('id', 'title', 'created_at', 'visibility'))
    return JsonResponse(chats, safe=False)


@csrf_exempt
@require_http_methods(["POST"])
def chat_create(request):
    user = _resolve_user(request)
    if not user:
        return JsonResponse({'error': 'unauthorized'}, status=401)

    data = json.loads(request.body)
    chat_id = data.get('id', str(uuid.uuid4()))
    title = data.get('title', 'New Chat')
    visibility = data.get('visibility', 'private')

    chat = Chat.objects.create(id=chat_id, user=user, title=title, visibility=visibility)
    return JsonResponse({'id': str(chat.id), 'title': chat.title, 'created_at': chat.created_at.isoformat()})


@csrf_exempt
@require_http_methods(["GET", "DELETE"])
def chat_detail(request, chat_id):
    user = _resolve_user(request)
    if not user:
        return JsonResponse({'error': 'unauthorized'}, status=401)

    try:
        chat = Chat.objects.get(id=chat_id, user=user)
    except Chat.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)

    if request.method == 'DELETE':
        chat.delete()
        return JsonResponse({'deleted': True})

    messages = list(chat.messages.all().values('id', 'role', 'content', 'created_at'))
    return JsonResponse({
        'id': str(chat.id),
        'title': chat.title,
        'created_at': chat.created_at.isoformat(),
        'visibility': chat.visibility,
        'messages': messages,
    })
