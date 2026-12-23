import os, sys
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
try:
    client.interactions.create(model=sys.argv[1], input="Reply with OK")
    print("WORKING")
except Exception as e:
    print("FAILED:", str(e)[:150])
