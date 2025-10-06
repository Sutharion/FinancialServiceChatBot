#!/usr/bin/env python3
"""
Startup script for Financial Services Chat Server
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """Main startup function"""
    print("🚀 Starting Financial Services Chat Server (Python)")
    
    # Check if we're in the right directory
    if not Path("server/main.py").exists():
        print("❌ Error: server/main.py not found. Please run from the project root.")
        sys.exit(1)
    
    # Add the current directory to Python path
    sys.path.insert(0, os.getcwd())
    
    # Set environment variables
    os.environ.setdefault("ENVIRONMENT", "development")
    
    # Start the server
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "server.main:app",
            "--host", "0.0.0.0",
            "--port", "3000",
            "--reload"
        ], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as error:
        print(f"❌ Error starting server: {error}")
        sys.exit(1)

if __name__ == "__main__":
    main()
