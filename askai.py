"""askai

Lightweight wrapper around the Google Generative AI client that provides
a simple `ask_gemini(prompt: str) -> str` function for chat interactions.

Behavior:
- API key is read from GOOGLE_API_KEY (currently hardcoded but should be moved to env var).
- Uses the stable GenerativeModel API with generate_content().
- Chat history is persisted in chat_history.json.
- Retries with exponential backoff on transient errors.
"""

import os
import json
import threading
import time
from typing import List, Dict, Any, Optional

import google.generativeai as genai

CHAT_HISTORY_FILE = "chat_history.json"
LOCK = threading.Lock()

GOOGLE_API_KEY = "AIzaSyB7XHMSLiLtLlM5-i-a8p8q0qdaDQvp2ow"
_model: Optional[Any] = None
_configured = False

from weather_tool import get_weather
weather_tool={"function_declarations": [
        {
            "name": "get_weather",
            "description": "Get current weather information for a city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"},
                    "unit": {
                        "type": "string",
                        "enum": ["metric", "imperial"],
                        "description": "Temperature unit (metric for Celsius, imperial for Fahrenheit)"
                    },
                },
                "required": ["city"],
            },
        }
    ]}
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)
    _model = genai.GenerativeModel(model_name="gemini-2.5-flash",tools=[weather_tool],)
    _configured = True


def read_history() -> List[Dict[str, Any]]:
    """Load chat history from file."""
    if not os.path.exists(CHAT_HISTORY_FILE):
        return []
    try:
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            j = json.load(f)
            return j.get("messages", [])
    except Exception:
        return []


def append_history(role: str, text: str) -> None:
    """Append a message to the chat history file."""
    with LOCK:
        messages = read_history()
        messages.append({"role": role, "text": text})
        with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump({"messages": messages}, f, ensure_ascii=False, indent=2)


def ask_gemini(user_message: str, context_history: List[Dict[str, str]] = None, retries: int = 3, backoff: float = 2.0) -> str:
    """
    Send a message to the Gemini API and return the response.
    Supports tool calling for weather information.
    
    Args:
        user_message: The user's input text.
        context_history: Optional list of prior messages (dicts with 'role' and 'text' keys).
                         If None, history is loaded from chat_history.json.
        retries: Number of retry attempts on failure.
        backoff: Initial backoff time in seconds (multiplied by 1.5 per retry).
    
    Returns:
        The assistant's response text.
    
    Raises:
        RuntimeError: If the Gemini API is not configured or all retries fail.
    """
    if not _configured or _model is None:
        raise RuntimeError(
            "Generative AI API key not configured. Set GOOGLE_API_KEY environment variable."
        )
    
    history = context_history if context_history is not None else read_history()
    
    # Build a conversation history string for context.
    conversation = []
    for msg in history:
        role = msg.get("role", "user")
        text = msg.get("text", "")
        conversation.append(f"{role}: {text}")
    
    # Add the current user message.
    conversation.append(f"user: {user_message}")
    prompt = "\n".join(conversation)
    
    last_exc: Optional[Exception] = None
    current_backoff = backoff
    
    for attempt in range(1, retries + 1):
        try:
            response = _model.generate_content(prompt)
            
            # Handle tool calls in a loop
            while response.candidates and response.candidates[0].content.parts:
                part = response.candidates[0].content.parts[0]
                
                # Check if this is a tool use part
                if hasattr(part, 'function_call') and part.function_call:
                    tool_name = part.function_call.name
                    tool_args = part.function_call.args
                    
                    # Execute the weather tool
                    if tool_name == "get_weather":
                        tool_result = get_weather(
                            city=tool_args.get("city"),
                            unit=tool_args.get("unit", "metric")
                        )
                        
                        # Build messages list for next request
                        messages = []
                        
                        # Add user message
                        messages.append(genai.protos.Content(
                            role="user",
                            parts=[genai.protos.Part(text=user_message)]
                        ))
                        
                        # Add assistant response with function call
                        messages.append(response.candidates[0].content)
                        
                        # Add function response
                        messages.append(genai.protos.Content(
                            role="user",
                            parts=[genai.protos.Part(
                                function_response=genai.protos.FunctionResponse(
                                    name="get_weather",
                                    response=tool_result
                                )
                            )]
                        ))
                        
                        # Continue the conversation
                        response = _model.generate_content(messages)
                    else:
                        # Unknown tool, break
                        break
                else:
                    # Not a function call, exit the loop
                    break
            
            # Extract text from final response
            text = getattr(response, "text", None)
            if text is None:
                text = getattr(response, "content", None)
            if text is None:
                text = str(response)
            
            text = str(text).strip()
            
            # Persist to history.
            append_history("user", user_message)
            append_history("assistant", text)
            
            return text
        except Exception as e:
            last_exc = e
            if attempt < retries:
                time.sleep(current_backoff)
                current_backoff *= 1.5
    
    # All retries exhausted.
    append_history("user", user_message)
    err_msg = f"[Error contacting Gemini after {retries} retries]: {last_exc}"
    append_history("assistant", err_msg)
    raise last_exc
