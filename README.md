# AI Chat Dashboard (Dark Professional)
This project is a single-page FastAPI app with:
- AI chat (Google Generative AI / Gemini via `google-generativeai`)
- Manual-city Weather lookup (OpenWeatherMap)
- Live Date & Time (from server)
- Dark professional UI frontend (single page)

## Setup
1. create virtual environment: python -m venv venv

2. Install requirements:
   ```
   pip install -r requirements.txt
   ```

3. Run:
   ```
   uvicorn main:app --reload
   ```

4. Open http://127.0.0.1:8000/

## Notes
- This project does not include your API keys.
- `chat_history.json` stores a simple message array used as context for Gemini calls.
- Adjust the Gemini `DEFAULT_MODEL` in askai.py if needed.
