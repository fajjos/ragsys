#!/usr/bin/env python3
"""
Startup script for RAG System
Launches both FastAPI backend and Streamlit frontend
"""

import subprocess
import sys
import time
import os
import signal
import threading
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = ['fastapi', 'uvicorn', 'streamlit', 'requests']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing required packages: {', '.join(missing_packages)}")
        print("Please install them using: pip install -r requirements.txt")
        return False
    
    print("✅ All required packages are installed")
    return True

def start_fastapi():
    """Start the FastAPI backend"""
    print("🚀 Starting FastAPI backend...")
    try:
        # Start FastAPI server
        # Respect configured uvicorn log level to avoid noisy console
        from backend.config import settings as _settings
        process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "backend.api:app",
            "--host", "0.0.0.0", "--port", "8000", "--reload",
            "--log-level", str(_settings.UVICORN_LOG_LEVEL)
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a bit for the server to start
        time.sleep(3)
        
        # Check if server is running
        import requests
        try:
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                print("✅ FastAPI backend is running on http://localhost:8000")
                print("📚 API documentation available at http://localhost:8000/docs")
                return process
            else:
                print("❌ FastAPI backend failed to start properly")
                return None
        except requests.exceptions.RequestException:
            print("❌ FastAPI backend failed to start properly")
            return None
            
    except Exception as e:
        print(f"❌ Error starting FastAPI backend: {e}")
        return None

def start_streamlit():
    """Start the Streamlit frontend"""
    print("🎨 Starting Streamlit frontend...")
    try:
        # Start Streamlit app
        process = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "frontend/app.py",
            "--server.port", "8501",
            "--server.address", "localhost"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a bit for the server to start
        time.sleep(5)
        
        print("✅ Streamlit frontend is running on http://localhost:8501")
        return process
        
    except Exception as e:
        print(f"❌ Error starting Streamlit frontend: {e}")
        return None

def main():
    """Main function to start both services"""
    print("🤖 RAG System Startup")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check if required files exist
    required_files = ["backend/api.py", "frontend/app.py", "backend/rag_system.py"]
    for file in required_files:
        if not Path(file).exists():
            print(f"❌ Required file not found: {file}")
            sys.exit(1)
    
    print("✅ All required files found")
    print()
    
    # Start FastAPI backend
    fastapi_process = start_fastapi()
    if not fastapi_process:
        print("❌ Failed to start FastAPI backend. Exiting.")
        sys.exit(1)
    
    print()
    
    # Start Streamlit frontend
    streamlit_process = start_streamlit()
    if not streamlit_process:
        print("❌ Failed to start Streamlit frontend. Exiting.")
        fastapi_process.terminate()
        sys.exit(1)
    
    print()
    print("🎉 Both services are now running!")
    print("📱 Frontend: http://localhost:8501")
    print("🔧 Backend: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print()
    print("Press Ctrl+C to stop both services...")
    
    try:
        # Keep the script running
        while True:
            time.sleep(1)
            
            # Check if processes are still running
            if fastapi_process.poll() is not None:
                print("❌ FastAPI backend has stopped")
                break
            if streamlit_process.poll() is not None:
                print("❌ Streamlit frontend has stopped")
                break
                
    except KeyboardInterrupt:
        print("\n🛑 Shutting down services...")
        
        # Terminate processes
        if fastapi_process:
            fastapi_process.terminate()
            print("✅ FastAPI backend stopped")
        
        if streamlit_process:
            streamlit_process.terminate()
            print("✅ Streamlit frontend stopped")
        
        print("👋 Goodbye!")

if __name__ == "__main__":
    main()
