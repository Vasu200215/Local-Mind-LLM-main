#!/bin/bash
# LocalMind Setup Script
# Installs dependencies and sets up the environment

set -e  # Exit on error, but we'll handle some errors manually

echo "🚀 Setting up LocalMind..."

# Check Python version
echo "📋 Checking Python version..."
python3 --version || { echo "❌ Python 3.8+ required"; exit 1; }

# Setup backend
echo "🔧 Setting up backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install PyTorch CPU-only first (for low RAM)
echo "🔥 Installing PyTorch (CPU-only)..."
pip install torch --index-url https://download.pytorch.org/whl/cpu

# Install other dependencies
echo "📚 Installing Python dependencies..."
set +e  # Temporarily disable exit on error
pip install -r requirements.txt
BACKEND_INSTALL_STATUS=$?
set -e  # Re-enable exit on error

if [ $BACKEND_INSTALL_STATUS -ne 0 ]; then
    echo "⚠️  Some dependencies failed. This might be due to version conflicts."
    echo "   Trying to install with more flexible versions..."
    set +e
    pip install fastapi uvicorn[standard] python-multipart pydantic-settings aiohttp chromadb sentence-transformers "numpy>=1.26.0" PyPDF2 langchain psutil
    BACKEND_INSTALL_STATUS=$?
    set -e
    if [ $BACKEND_INSTALL_STATUS -ne 0 ]; then
        echo "❌ Backend dependencies installation failed."
        echo "   Try running: ./fix_dependencies.sh"
        echo "   Or install manually: cd backend && source venv/bin/activate && pip install -r requirements.txt"
        echo "   Continuing with frontend setup..."
    else
        echo "✅ Backend dependencies installed successfully!"
    fi
else
    echo "✅ Backend dependencies installed successfully!"
fi

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✅ Created .env file. Please review and adjust if needed."
fi

# Create data directories
mkdir -p data/chroma_db
mkdir -p data/documents
touch data/documents/.gitkeep

cd ..

# Setup frontend
echo "🎨 Setting up frontend..."
cd frontend

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 16+ first."
    exit 1
fi

# Install npm dependencies
echo "📦 Installing npm dependencies..."
npm install

cd ..

# Check Ollama
echo "🤖 Checking Ollama installation..."
if ! command -v ollama &> /dev/null; then
    echo "⚠️  Ollama not found. Please install Ollama:"
    echo "   curl -fsSL https://ollama.com/install.sh | sh"
    echo ""
    echo "   Then pull the model:"
    echo "   ollama pull phi3:mini"
else
    echo "✅ Ollama found!"
    echo ""
    echo "📥 Pulling phi3:mini model (if not already present)..."
    ollama pull phi3:mini || echo "⚠️  Model pull failed or already exists"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📖 Next steps:"
echo "   1. Review backend/.env configuration"
echo "   2. Run: ./start.sh"
echo "   3. Open http://localhost:3000 in your browser"
echo ""


