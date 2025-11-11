import os
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timezone
from typing import Optional
import requests

from askai import ask_gemini, read_history

OPENWEATHER_API_KEY = "2d14b0359a1dceb6f52ad8c4faa4916e"

app = FastAPI(title="Chat + Weather + DateTime Dashboard (Dark)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", include_in_schema=False)
def root():
    return FileResponse("static/index.html")

class ChatRequest(BaseModel):
    message: str
    include_history: Optional[bool] = True
    model: Optional[str] = None

@app.post("/api/chat")
def api_chat(req: ChatRequest):
    if not req.message or not req.message.strip():
        raise HTTPException(status_code=400, detail="message is required.")
    history = read_history() if req.include_history else []
    try:
        assistant = ask_gemini(req.message, context_history=history)
        return JSONResponse({ "ok": True, "response": assistant })
    except Exception as e:
        return JSONResponse({ "ok": False, "error": str(e) }, status_code=500)

@app.get("/api/datetime")
def get_datetime():
    now = datetime.now(timezone.utc).astimezone()
    return {
        "iso": now.isoformat(),
        "date": now.strftime("%A, %d %B %Y"),
        "time": now.strftime("%I:%M:%S %p"),
        "timestamp": int(now.timestamp())
    }

@app.get("/api/weather")
def get_weather(city: Optional[str] = Query(None), lat: Optional[float] = Query(None), lon: Optional[float] = Query(None)):
    if not OPENWEATHER_API_KEY:
        raise HTTPException(status_code=500, detail="OpenWeather API key not configured (OPENWEATHER_API_KEY).")
    base = "https://api.openweathermap.org/data/2.5/weather"
    params = {"appid": OPENWEATHER_API_KEY, "units": "metric"}
    if city:
        params["q"] = city
    elif lat is not None and lon is not None:
        params["lat"] = lat
        params["lon"] = lon
    else:
        raise HTTPException(status_code=400, detail="Provide `city` or both `lat` and `lon`.")
    resp = requests.get(base, params=params, timeout=10)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    data = resp.json()
    out = {
        "location": f"{data.get('name','')}, {data.get('sys',{{}}).get('country','')}",
        "coords": data.get("coord"),
        "temp": data["main"]["temp"],
        "feels_like": data["main"].get("feels_like"),
        "humidity": data["main"].get("humidity"),
        "pressure": data["main"].get("pressure"),
        "weather": {
            "main": data["weather"][0]["main"],
            "description": data["weather"][0]["description"],
            "icon": data["weather"][0]["icon"],
            "icon_url": f"http://openweathermap.org/img/wn/{data['weather'][0]['icon']}@2x.png"
        },
        "wind": data.get("wind")
    }
    return JSONResponse(content=out)
