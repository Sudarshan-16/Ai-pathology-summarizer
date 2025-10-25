import os
import google.generativeai as genai
from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
from dotenv import load_dotenv
import json
import fitz  # PyMuPDF
import docx
from pymongo import MongoClient, errors
from datetime import datetime
from bson import json_util, ObjectId
from google.generativeai.types import HarmCategory, HarmBlockThreshold  # <-- IMPORT NEW TOOLS

# Load environment variables
load_dotenv()

# --- Gemini API Setup ---
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Gemini API key not found. Please set GEMINI_API_KEY.")
genai.configure(api_key=api_key)

# --- MongoDB Setup ---
MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("MONGO_URI not found. Please set it in your .env file.")

try:
    client = MongoClient(MONGO_URI)
    client.admin.command('ping')
    print("Pinged your deployment. You successfully connected to MongoDB!")
except errors.ConnectionFailure as e:
    print(f"Could not connect to MongoDB: {e}")
except Exception as e:
    print(f"An error occurred during MongoDB setup: {e}")

db = client.pathology_summarizer
reports_collection = db.reports

# --- Flask App Setup ---
app = Flask(__name__)
CORS(app)

# --- Reusable Helper Function ---

def get_gemini_model(is_json=True):
    """Returns a configured Gemini model instance."""
    generation_config = {
        "temperature": 0.7,
        "top_p": 1,
        "top_k": 1,
        "max_output_tokens": 8192,  # Increased token limit
    }
    if is_json:
        generation_config["response_mime_type"] = "application/json"
    
    # --- FIX: ADD SAFETY SETTINGS ---
    # This relaxes the content filters, which is often needed for medical text.
    safety_settings = {
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }
    
    return genai.GenerativeModel(
        model_name="gemini-2.5-pro",
        generation_config=generation_config,
        safety_settings=safety_settings  # <-- Apply settings here
    )

def clean_json_response(text):
    """Cleans potential markdown from Gemini JSON response."""
    return text.strip().replace('```json', '').replace('```', '').strip()

def process_text_with_gemini(report_text, filename):
    """
    Core logic: Gets summary from Gemini, saves to DB, and returns
    the new database record as a JSON string.
    """
    model = get_gemini_model(is_json=True)
    
    prompt = f"""
    You are an expert medical data extraction tool. From the following pathology report, perform two tasks:

    1.  Extract the following key information points. If a point is not mentioned, return "N/A".
        - "Final Diagnosis"
        - "Specimen Type"
        - "Tumor Size (cm)"
        - "Margin Status"
        - "Lymph Node Status"

    2.  Generate two summaries: a "technical_summary" for clinicians and a "patient_summary" for patients.

    Pathology Report:
    ---
    {report_text}
    ---

    Respond in a single, valid JSON object with the following structure:
    {{
        "key_info": {{ ... }},
        "summaries": {{ ... }}
    }}
    """
    
    response = None # Initialize response to None
    try:
        response = model.generate_content(prompt)
        
        # --- FIX: Robust response validation ---
        if not response.candidates or not response.candidates[0].content.parts:
            finish_reason = 'UNKNOWN'
            safety_ratings = 'N/A'
            if response.candidates:
                finish_reason = response.candidates[0].finish_reason.name
                safety_ratings = str(response.candidates[0].safety_ratings)
            raise Exception(f"Model returned no content. Finish Reason: {finish_reason}. Safety Ratings: {safety_ratings}")

        # If we have parts, build the text
        response_text = "".join(part.text for part in response.candidates[0].content.parts)
        # --- END FIX ---
        
        if not response_text:
             raise Exception("Model returned empty text content.")

        summary_data = json.loads(clean_json_response(response_text))
        
        report_record = {
            "filename": filename,
            "original_report_preview": report_text[:500] + "...",
            "key_info": summary_data.get("key_info"),
            "summaries": summary_data.get("summaries"),
            "created_at": datetime.utcnow()
        }
        inserted_result = reports_collection.insert_one(report_record)
        new_report = reports_collection.find_one({"_id": inserted_result.inserted_id})
        
        return json_util.dumps(new_report)
        
    except json.JSONDecodeError as e:
        # This will catch cases where MAX_TOKENS is hit, as the JSON will be incomplete
        print(f"JSONDecodeError: {e}. Model response: {response_text}")
        raise Exception(f"Model returned incomplete JSON (hit max tokens?). Response: {response_text[:200]}...")
    except Exception as e:
        # Print the full response if available and an error occurred
        if response:
            print(f"Full response object on error: {response}")
        print(f"An error occurred in process_text_with_gemini: {e}")
        raise e

# --- API Routes ---

@app.route('/summarize-text', methods=['POST'])
def summarize_text():
    """Endpoint for summarizing pasted text."""
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    data = request.get_json()
    report_text = data.get('report_text')
    if not report_text:
        return jsonify({"error": "The 'report_text' field is required."}), 400

    try:
        new_report_json = process_text_with_gemini(report_text, "pasted_text_report")
        response = make_response(new_report_json)
        response.mimetype = 'application/json'
        return response
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/summarize-file', methods=['POST'])
def summarize_file():
    """Endpoint for summarizing an uploaded file (PDF/DOCX)."""
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    report_text = ""
    try:
        if file.filename.endswith('.pdf'):
            doc = fitz.open(stream=file.read(), filetype="pdf")
            for page in doc:
                report_text += page.get_text()
            doc.close()
        elif file.filename.endswith('.docx'):
            doc = docx.Document(file)
            for para in doc.paragraphs:
                report_text += para.text + '\n'
        else:
            return jsonify({"error": "Unsupported file type. Please use .pdf or .docx"}), 400
    except Exception as e:
        return jsonify({"error": f"Failed to read file: {str(e)}"}), 500

    try:
        new_report_json = process_text_with_gemini(report_text, file.filename)
        response = make_response(new_report_json)
        response.mimetype = 'application/json'
        return response
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/explain', methods=['POST'])
def explain_term():
    """Endpoint for explaining a medical term."""
    data = request.get_json()
    term = data.get('term')
    context = data.get('context', '')
    if not term:
        return jsonify({"error": "Term is required"}), 400
        
    model = get_gemini_model(is_json=False) # Get model for plain text
    
    prompt = f"""
    Explain the medical term "{term}" in simple, easy-to-understand language for a patient.
    Context: "{context}"
    Keep the explanation to 1-2 concise sentences.
    """
    try:
        response = model.generate_content(prompt)

        # --- FIX: Robust check for explain route ---
        if not response.candidates or not response.candidates[0].content.parts:
            finish_reason = response.candidates[0].finish_reason.name if response.candidates else 'UNKNOWN'
            safety_ratings = str(response.candidates[0].safety_ratings) if response.candidates else 'N/A'
            raise Exception(f"Model returned no content for explanation. Finish Reason: {finish_reason}. Safety Ratings: {safety_ratings}")

        return jsonify({"explanation": response.text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/history', methods=['GET'])
def get_history():
    """Endpoint to retrieve all saved report summaries."""
    try:
        reports_cursor = reports_collection.find().sort("created_at", -1)
        reports_json = json_util.dumps(list(reports_cursor))
        response = make_response(reports_json)
        response.mimetype = 'application/json'
        return response
        
    except Exception as e:
        print(f"Error fetching history: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)

