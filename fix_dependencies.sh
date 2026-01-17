#!/bin/bash
# Fix Dependencies Script
# Use this if setup.sh fails due to dependency issues

cd backend
source venv/bin/activate

echo "🔧 Fixing Python dependencies for Python 3.12..."

# Upgrade pip and setuptools first
pip install --upgrade pip setuptools wheel

# Install numpy first (with compatible version)
echo "📦 Installing numpy..."
pip install "numpy>=1.26.0"

# Install other dependencies one by one to catch any issues
echo "📦 Installing core dependencies..."
pip install fastapi==0.104.1
pip install "uvicorn[standard]==0.24.0"
pip install python-multipart==0.0.6
pip install pydantic-settings==2.1.0
pip install aiohttp==3.9.1

echo "📦 Installing ML dependencies..."
pip install chromadb==0.4.22
pip install sentence-transformers==2.2.2
pip install PyPDF2==3.0.1
pip install langchain==0.0.340
pip install psutil==5.9.6

echo "✅ Dependencies fixed!"
echo ""
echo "You can now try running: ./start.sh"

