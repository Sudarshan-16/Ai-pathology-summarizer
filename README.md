AI-Enhanced Pathology Report Summarizer




A full-stack web application that uses the Google Gemini API to summarize complex pathology and radiology reports into clear, understandable language for both clinicians and patients.
This tool ingests raw medical text (from a file or paste-in) and acts as an interactive assistant, allowing patients to not only understand their reports but also ask questions about them.
The Problem

Pathology reports are lengthy, dense, and filled with complex medical jargon. This makes them difficult for patients to understand and time-consuming for clinicians to review. This tool uses advanced NLP (Natural Language Processing) to make these critical reports accessible and actionable for everyone.

Core Features

Dual AI Summaries: Generates two distinct summaries: one for medical professionals (technical) and one for patients (simplified).

Key Information Extraction: Automatically scans the report and pulls out critical data points like "Final Diagnosis," "Tumor Size (cm)," and "Margin Status" for a quick, at-a-glance overview.

Interactive Terminology: Click on any complex medical term within a summary to get an instant, AI-powered explanation in simple language.

"Ask a Follow-up Question": A conversational AI feature. After a summary is generated, patients can ask specific follow-up questions (e.g., "What does 'margins positive' mean?") and get an answer based only on the context of their report.

Multi-Format Input: Accepts reports by either pasting in raw text or by uploading .pdf and .docx files.

Persistent History: Securely saves all generated summaries, key info, and the original report text to a MongoDB database, allowing you to review and manage past reports from a "History" tab.

Technology Stack

Area

Technology

Frontend

React.js (with Hooks), Axios

Backend

Python, Flask, Flask-CORS

AI / NLP

Google Gemini API (gemini-1.5-pro-latest)

Database

MongoDB (with MongoDB Atlas), PyMongo, BSON

File Parsing

PyMuPDF (for .pdf), python-docx (for .docx)

Getting Started

Follow these instructions to get a copy of the project up and running on your local machine for development and testing.

Prerequisites

Node.js and npm

Python 3.10+

A Google Gemini API Key (get one from Google AI Studio)

A MongoDB Atlas Account (a free M0 cluster is all you need)

1. Clone the Repository

git clone [https://github.com/YOUR_USERNAME/pathology-summarizer.git](https://github.com/YOUR_USERNAME/pathology-summarizer.git)
cd pathology-summarizer


2. Backend Setup

Navigate to the backend directory, create a virtual environment, and install the required Python packages.

cd backend

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies from requirements.txt (if provided) or manually:
pip install flask flask-cors python-dotenv google-generativeai pymongo PyMuPDF python-docx


3. Frontend Setup

In a separate terminal, navigate to the frontend directory and install the Node.js dependencies.

cd frontend

# Install dependencies
npm install


4. Configuration (API Keys)

This is the most important step. You must provide your API keys for the backend to function.

In the backend directory, create a file named .env

Open this .env file and add your keys:

# Get this from Google AI Studio
GEMINI_API_KEY="your-google-gemini-api-key-here"

# Get this from your MongoDB Atlas cluster
# Make sure to replace <password> with your database user's password
MONGO_URI="mongodb+srv://your-db-user:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"


Note: For your MongoDB URI, make sure you have whitelisted your IP address in the MongoDB Atlas "Network Access" tab. (Using 0.0.0.0/0 - "Allow Access from Anywhere" is the easiest for development).

How to Run the Application

You will need two terminals running simultaneously.

Terminal 1: Run the Backend Server

Navigate to the backend directory.

Activate your virtual environment (source venv/bin/activate).

Run the Flask app.

cd backend
source venv/bin/activate
python app.py


The backend will start running on http://localhost:5001. You should see a message: "Pinged your deployment. You successfully connected to MongoDB!"

Terminal 2: Run the Frontend App

Navigate to the frontend directory.

Run the React app.

cd frontend
npm start


The application will automatically open in your browser at http://localhost:3000.

You can now use the application!
