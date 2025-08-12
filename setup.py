#!/usr/bin/env python3
"""
Setup script for GPT5 Video Translate
"""
import subprocess
import sys
import os

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error during {description}:")
        print(f"Command: {command}")
        print(f"Return code: {e.returncode}")
        print(f"Error output: {e.stderr}")
        return False

def install_python_dependencies():
    """Install Python dependencies"""
    print("📦 Installing Python dependencies...")
    
    # Check if we're in a virtual environment
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("🐍 Virtual environment detected")
    else:
        print("⚠️  Virtual environment not detected. Consider using venv.")
    
    # Install requirements
    if not run_command("pip install -r requirements.txt", "Installing Python packages"):
        return False
    
    return True

def install_frontend_dependencies():
    """Install Node.js dependencies"""
    print("📦 Installing frontend dependencies...")
    
    # Check if Node.js is installed
    try:
        subprocess.run(["node", "--version"], check=True, capture_output=True)
        print("✅ Node.js found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Node.js not found. Please install Node.js first.")
        return False
    
    # Install npm dependencies
    if not run_command("cd frontend && npm install", "Installing Node.js packages"):
        return False
    
    return True

def create_directories():
    """Create necessary directories"""
    dirs = [".temp", "outputs", ".models"]
    for dir_name in dirs:
        os.makedirs(dir_name, exist_ok=True)
        print(f"📁 Created directory: {dir_name}")

def main():
    print("🚀 GPT5 Video Translate Setup")
    print("=" * 40)
    
    # Create directories
    create_directories()
    
    # Install Python dependencies
    if not install_python_dependencies():
        print("\n❌ Failed to install Python dependencies")
        sys.exit(1)
    
    # Install frontend dependencies
    if not install_frontend_dependencies():
        print("\n❌ Failed to install frontend dependencies")
        sys.exit(1)
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Edit .env file with your API keys")
    print("2. Start backend: python -m gpt5_video_translate.web.app")
    print("3. Start frontend: cd frontend && npm run dev")
    print("4. Open browser: http://localhost:5173")

if __name__ == "__main__":
    main()
