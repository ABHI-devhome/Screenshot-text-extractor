# Screenshot Extractor Pro

A secure, high-performance web application that extracts code and text from screenshots using the Google Cloud Vision API. Designed with privacy and security in mind, the application processes all images entirely in memory and features real-time progress updates via WebSockets.

## Features

- **High-Accuracy OCR:** Utilizes Google Cloud Vision API for reliable text and code extraction from images.
- **Real-Time Progress:** WebSocket integration provides instant feedback and progress bars during multi-file uploads.
- **In-Memory Processing:** Images are decoded and processed in memory using OpenCV. No user uploads are ever saved to the server's disk.
- **Session Quotas:** Enforces a strict 50MB upload limit per session to prevent abuse, tracked via an embedded SQLite database.
- **Glassmorphic UI:** A modern, responsive React frontend built with Vite.

## Security Mitigations

This application includes several built-in security features to protect against common web vulnerabilities and abuse:

- **DDoS & Brute Force Protection:** Implements IP-based rate limiting using `slowapi` (e.g., max 30 requests/minute on the root endpoint) to mitigate volumetric attacks.
- **Resource Exhaustion Prevention:** Strict upload quotas (50MB per session) prevent storage and memory exhaustion attacks.
- **Credential Security:** Relies on `.env` files for secure credential injection. A robust `.gitignore` is included to ensure `*.json` keys and `.env` files are never committed to version control.
- **Data Privacy:** Zero-disk footprint for uploaded files.

## Prerequisites

- Python 3.10+
- Node.js & npm (for building the frontend)
- A Google Cloud Project with the **Cloud Vision API** enabled and Billing activated.
- A Service Account JSON key for authentication.

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd "Screenshot code extractor"
   ```

2. **Set up the Python Virtual Environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: .\venv\Scripts\activate
   pip install -r web_requirements.txt
   ```

3. **Build the Frontend:**
   ```bash
   cd frontend
   npm install
   npm run build
   cd ..
   ```

4. **Configure Google Cloud Credentials:**
   Create a `.env` file in the root directory and add the path to your service account JSON file:
   ```env
   GOOGLE_APPLICATION_CREDENTIALS=D:/path/to/your-gcp-service-account-key.json
   ```

## Running the Application

Start the FastAPI server using Uvicorn:

```bash
uvicorn web_main:app --host 127.0.0.1 --port 8000
```

Open your browser and navigate to `http://127.0.0.1:8000`.

## Architecture

- **Backend:** Python / FastAPI / SQLAlchemy / WebSockets
- **Frontend:** React / Vite / Vanilla CSS
- **Database:** SQLite (for session quota tracking)
- **Image Processing:** OpenCV (`cv2`) / NumPy
