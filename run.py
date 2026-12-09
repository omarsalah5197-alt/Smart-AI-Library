# Load environment variables from .env
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")

# Import and create Flask application
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)