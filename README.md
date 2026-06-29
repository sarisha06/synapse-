# Synapse: Converse at the Speed of Thought 

Synapse is an advanced Augmentative and Alternative Communication (AAC) web application designed to empower individuals with severe motor challenges. By combining eye-tracking technology (WebGazer.js) with Google's Gemini AI, Synapse allows users to generate contextual, personalized speech and communicate seamlessly using only their eye movements.

## Key Features

* **Gaze-Controlled Interface:** 100% hands-free navigation. Users look at on-screen elements to select intents, phrases, or type custom messages.
* **Context-Aware AI Suggestions:** Listens to ambient conversation using the Web Speech API and leverages the **Gemini 2.5 Flash** model to suggest natural, relevant responses in real-time.
* **Quadrant Gaze Keyboard:** A custom-built, gaze-optimized keyboard allowing users to type custom thoughts efficiently by looking at letter groups (quadrants) and then specific letters.
* **AI Word Prediction:** As the user types, Gemini predicts the rest of the thought based on the current conversational context, drastically reducing the time it takes to communicate.
* **Personalized User Dictionary:** The backend learns from the phrases the user selects most frequently, storing them in a local dictionary and prompting the AI to match the user's unique tone and vocabulary over time.
* **Text-to-Speech (TTS):** Instantly vocalizes selected phrases or custom typed text using native browser speech synthesis.

## Architecture & Tech Stack

**Frontend:**
* **HTML5 & CSS3:** Structured for high contrast and readability.
* **Tailwind CSS:** For responsive, clean, and modern UI styling.
* **WebGazer.js:** Client-side machine learning for real-time eye tracking and gaze prediction.
* **Web Speech API:** Utilizes `SpeechRecognition` for listening to conversation partners and `SpeechSynthesis` for speaking.

**Backend:**
* **Python & FastAPI:** High-performance API routing and asynchronous request handling.
* **Google Gemini API:** Powers the core intelligence (phrase generation, contextual suggestions, and predictive text).
* **Local JSON Storage:** Maintains the `user_dictionary.json` for lightweight, localized personalization.

## Project Structure

```text
Synapse/
├── frontend/
│   ├── index.html       # Main UI (Intents, Gaze tracking, Routing)
│   ├── talk.html        # Conversational mode (Mic listening, AI suggestions)
│   └── custom.html      # Quadrant keyboard and predictive typing
├── backend/
│   ├── main.py          # FastAPI application
│   ├── .env             # Environment variables (API Keys)
│   ├── requirements.txt # Python dependencies
│   └── user_dictionary.json # Auto-generated user learning data
└── README.md

```
## Installation & Setup

### Prerequisites
* Python 3.8+
* A Google Gemini API Key
* A modern web browser (Chrome or Edge recommended for Web Speech API compatibility)
* A webcam for gaze tracking

### 1. Backend Setup
Navigate to the backend directory and install the required Python packages:

`pip install fastapi uvicorn requests python-dotenv pydantic`

Create a `.env` file in the same directory as `main.py` and add your Gemini API Key:

`GEMINI_API_KEY=your_gemini_api_key_here`

Start the FastAPI server:

`uvicorn main:app --reload --port 8000`

*The backend will run on `http://127.0.0.1:8000`.*

### 2. Frontend Setup
Because WebGazer and the Web Speech API require secure contexts (or localhost) and camera/microphone permissions, you must serve the HTML files using a local web server.

If you are using VS Code, you can use the **Live Server** extension:
1. Open the frontend folder in VS Code.
2. Right-click `index.html` and select **"Open with Live Server"**.
3. *Note: Ensure your Live Server is running on `127.0.0.1` or `localhost` to match the CORS policy defined in the backend.*

---

## Usage Guide

* **Calibration:** When you first load the application, allow camera permissions. Look at your cursor and click around the edges and center of the screen to train the WebGazer model. A red dot will appear showing your predicted gaze location.
* **Main Dashboard:** Look at a pre-programmed intent (e.g., "I feel...", "Personal Care") to drill down into specific phrases. Hover over a button with your eyes until it turns blue, then press the `SPACEBAR` (or use a connected switch device) to select.
* **Talk Mode:** Select the "Talk" intent. The app will begin transcribing what people around you are saying. It will query the backend and display 4 contextually appropriate AI-generated responses.
* **Custom Typing:** If the AI suggestions don't capture your thought, select "Custom Input". Use the quadrant keyboard to spell words. The system will predict your sentence in the top bar based on your keystrokes and the current conversation.

---

## Privacy & Data

* **Local Dictionary:** User preferences and frequently spoken phrases are stored entirely locally in `user_dictionary.json`.
* **API Usage:** Transcripts and typed queries are sent securely to the Google Gemini API purely for generating responses.

---

## Future Scope

* Implementation of Dwell-time selection (removing the need for a spacebar/switch).
* Integration with smart home devices (IoT) for environmental control via gaze.
* Expanded multi-language support.
