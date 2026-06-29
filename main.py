import os
import requests
import json
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import List

# Load environment variables from .env file
load_dotenv()

# Initialize the FastAPI app
app = FastAPI()

# --- Security: CORS Middleware ---
origins = [
    "http://localhost",
    "http://127.0.0.1",
    "http://127.0.0.1:5500", # Common for Live Server
    "null", # Allow file:// origin
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models for Request Bodies ---
class IntentRequest(BaseModel):
    intent: str
    context: str | None = None

class SuggestionRequest(BaseModel):
    transcript: str

class PredictionRequest(BaseModel):
    text: str
    transcript: str | None = None

class DictionaryUpdateRequest(BaseModel):
    phrase: str


# --- Gemini API function using 'requests' ---
def generate_content_with_requests(prompt: str):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not found in .env file.")
        return "Error: Gemini API Key is not configured on the server."

    model_name = "gemini-2.5-flash-preview-05-20"
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    retries = 3
    delay = 2

    for i in range(retries):
        try:
            response = requests.post(api_url, json=payload, timeout=60)
            response.raise_for_status()
            response_json = response.json()
            return response_json['candidates'][0]['content']['parts'][0]['text'].strip()
        except requests.exceptions.HTTPError as err:
            if err.response.status_code == 429:
                print(f"Rate limit hit. Retrying in {delay} seconds...")
                time.sleep(delay)
                delay *= 2
            else:
                print(f"API Request Error: An HTTP error occurred: {err}")
                return f"Sorry, an error occurred with the Gemini API (HTTP {err.response.status_code})."
        except requests.exceptions.RequestException as e:
            print(f"API Request Error: Could not connect. {e}")
            return "Sorry, there was a problem connecting to the AI service."
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            print(f"API Response Error: Failed to parse the AI's response. Response: {response.text}. Error: {e}")
            return "Sorry, the AI returned an unexpected response."
    
    print("API rate limit still exceeded after multiple retries.")
    return "The AI service is currently busy. Please try again in a moment."


# --- NEW: Helper function for Personalization ---
def get_user_style_examples():
    """Reads the user dictionary, gets the top 5 phrases, and formats them for the prompt."""
    try:
        script_dir = os.path.dirname(__file__)
        file_path = os.path.join(script_dir, "user_dictionary.json")
        with open(file_path, 'r') as f:
            dictionary = json.load(f)
        
        if not dictionary:
            return ""

        # Sort the dictionary by count in descending order
        sorted_phrases = sorted(dictionary.items(), key=lambda item: item[1]['count'], reverse=True)
        
        # Get the top 5 phrases
        top_phrases = [item[1]['phrase'] for item in sorted_phrases[:5]]
        
        if not top_phrases:
            return ""

        # Format for the prompt
        examples = "\n".join(f"- \"{phrase}\"" for phrase in top_phras)
        return f"""
        Crucially, you must adapt your suggestions to match the user's personal communication style. Here are some examples of phrases the user frequently says:
        {examples}
        
        Now, generate suggestions that align with this style.
        """
    except (FileNotFoundError, json.JSONDecodeError):
        return "" # Return empty string if the dictionary doesn't exist or is invalid


# --- API Endpoint for Updating the User Dictionary ---
@app.post("/update_dictionary")
async def update_dictionary(request: DictionaryUpdateRequest):
    script_dir = os.path.dirname(__file__)
    file_path = os.path.join(script_dir, "user_dictionary.json")
    try:
        with open(file_path, 'r') as f:
            dictionary = json.load(f)

        phrase_key = request.phrase.strip().lower()

        if phrase_key in dictionary:
            dictionary[phrase_key]['count'] += 1
        else:
            dictionary[phrase_key] = {
                "phrase": request.phrase.strip(),
                "count": 1
            }

        with open(file_path, 'w') as f:
            json.dump(dictionary, f, indent=2)
        
        return {"status": "success", "message": "Dictionary updated."}

    except FileNotFoundError:
        with open(file_path, 'w') as f:
            json.dump({request.phrase.strip().lower(): {"phrase": request.phrase.strip(), "count": 1}}, f, indent=2)
        return {"status": "success", "message": "Dictionary created and updated."}
    except Exception as e:
        print(f"Error updating dictionary: {e}")
        return {"status": "error", "message": str(e)}


# --- API Endpoint for Pre-Programmed Phrases ---
@app.post("/generate_phrase")
async def generate_phrase(request: IntentRequest):
    print(f"Received intent: {request.intent}")
    prompt = f"""
    You are an advanced communication assistant. A user with severe motor challenges
    has indicated a core intent. Your task is to generate one single, natural, complete sentence
    that they might want to say.

    User's Core Intent: "{request.intent}"
    Additional Context: The current time is around {request.context or 'the day'}.

    The sentence should be empathetic and personalized. Do not add quotation marks.
    Example: if the intent is "Drink", a good response is "I could really use some coffee right now."
    """
    generated_phrase = generate_content_with_requests(prompt)
    print(f"Gemini Generated Phrase: {generated_phrase}")
    return {"phrase": generated_phrase}

# --- MODIFIED: API Endpoint for Conversational Suggestions with Personalization ---
@app.post("/generate_suggestion")
async def generate_suggestion(request: SuggestionRequest):
    print(f"Received transcript: {request.transcript}")
    
    user_style_prompt = get_user_style_examples()

    prompt = f"""
    You are an advanced communication assistant for a person with motor challenges.
    You are listening to a conversation. Based on the last thing said, generate four
    distinct, natural, and contextually relevant phrases the person might want to say
    in response. The phrases should be short and conversational.
    {user_style_prompt}
    Here is the last transcribed part of the conversation: "{request.transcript}"

    Return the four phrases as a valid JSON array of strings.
    Example response format: ["That's really interesting.", "Can you tell me more?", "I agree with that.", "I'm not so sure about that."]
    Do not add any other text, introductory phrases, or formatting. Only output the raw JSON array.
    """

    response_text = generate_content_with_requests(prompt)
    print(f"Gemini Raw Response: {response_text}")

    try:
        cleaned_response = response_text.strip().replace("```json", "").replace("```", "").strip()
        suggestions = json.loads(cleaned_response)
        if not isinstance(suggestions, list):
            suggestions = ["I'm not sure how to respond to that."]
    except (json.JSONDecodeError, TypeError):
        print("Error: Failed to decode JSON from Gemini response.")
        suggestions = ["That's interesting.", "I see.", "Could you repeat that?", "I need a moment to think."]

    print(f"Returning suggestions: {suggestions}")
    return {"suggestions": suggestions}

# --- MODIFIED: API Endpoint for Keyboard Predictions with Personalization ---
@app.post("/generate_prediction")
async def generate_prediction(request: PredictionRequest):
    print(f"Received incomplete text: '{request.text}' with transcript context: '{request.transcript}'")

    user_style_prompt = get_user_style_examples()

    prompt = f"""
    You are an advanced communication assistant for an AAC user. A conversation is happening.
    The last transcribed part of the conversation was: "{request.transcript or 'No conversation context yet.'}"

    The user is typing a custom response and has provided a single, core keyword to express their thought or feeling.
    Your task is to generate three distinct, complete, and natural-sounding sentences that the user might want to say, based on their keyword and the conversation context.
    {user_style_prompt}
    User's keyword: "{request.text}"

    Return the three predictions as a valid JSON array of strings.
    Example for keyword "angry" in a political discussion: ["This whole situation makes me angry.", "I'm feeling angry about that comment.", "I'm angry that this is still happening."]
    Example for keyword "fuck": ["I'm so fucked.", "What the fuck is going on?", "Fuck this situation."]
    Only output the raw JSON array.
    """
    response_text = generate_content_with_requests(prompt)
    print(f"Gemini Raw Prediction Response: {response_text}")
    
    try:
        cleaned_response = response_text.strip().replace("```json", "").replace("```", "").strip()
        predictions = json.loads(cleaned_response)
        if not isinstance(predictions, list):
            predictions = []
    except (json.JSONDecodeError, TypeError):
        print("Error: Failed to decode JSON from Gemini prediction response.")
        predictions = []

    print(f"Returning predictions: {predictions}")
    return {"predictions": predictions}


@app.get("/")
def read_root():
    return {"message": "Synapse Backend is running."}