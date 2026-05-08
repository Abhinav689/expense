#!/usr/bin/env python3
"""
Convenience script to run the Expense Tracker API
"""
import os
import sys
import subprocess
from dotenv import load_dotenv


def main():
    # Load environment variables
    load_dotenv()

    # Check if uploads directory exists
    os.makedirs("uploads/bills", exist_ok=True)
    os.makedirs("uploads/ocr", exist_ok=True)
    os.makedirs("uploads/temp", exist_ok=True)
    os.makedirs("uploads/exports", exist_ok=True)

    # Get configuration
    host = os.getenv("HOST", "0.0.0.0")
    port = os.getenv("PORT", "8000")
    reload = "--reload" if os.getenv("ENVIRONMENT") == "development" else ""

    # Run uvicorn
    cmd = f"uvicorn app.main:app --host {host} --port {port} {reload}"

    print(f"Starting Expense Tracker API on {host}:{port}")
    print(f"API Documentation: http://{host}:{port}/docs")
    print(f"Health Check: http://{host}:{port}/health")

    try:
        subprocess.run(cmd.split(), check=True)
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)


if __name__ == "__main__":
    main()
