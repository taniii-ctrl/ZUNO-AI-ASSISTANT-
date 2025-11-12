import requests
def get_weather(city: str, unit:str="metric"):
    
    OPENWEATHER_API_KEY="2d14b0359a1dceb6f52ad8c4faa4916e"
    url=f"https://api.openweathermap.org/data/2.5/weather?q={city}&units={unit}&appid={ OPENWEATHER_API_KEY}"
    r = requests.get(url)
    data = r.json()

    if r.status_code != 200:
        return {"error": data.get("message", "Could not fetch weather.")}

    return {
        "city": data["name"],
        "temperature": data["main"]["temp"],
        "condition": data["weather"][0]["description"],
        "humidity": data["main"]["humidity"],
        "wind_speed": data["wind"]["speed"],
        "unit": unit,
    }
print(get_weather("London"))