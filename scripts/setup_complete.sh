#!/bin/bash

# Complete setup script - runs everything needed

set -e

echo "🚀 Complete Setup for SRS RAG Chatbot"
echo "======================================"
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.9+"
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 16+"
    exit 1
fi

if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI not found. Installing..."
    echo "   Visit: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

echo "✅ Prerequisites check passed"
echo ""

# Step 1: Setup Vertex AI
echo "🔧 Step 1: Setting up Vertex AI..."
bash scripts/setup_vertex_ai.sh

echo ""
echo "⏸️  Pause: Please review the output above"
echo "   Press Enter to continue..."
read

# Step 2: Setup Backend
echo ""
echo "🔧 Step 2: Setting up Backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Backend setup complete"
cd ..

# Step 3: Setup Frontend
echo ""
echo "🔧 Step 3: Setting up Frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "Installing Node dependencies..."
    npm install
fi

echo "✅ Frontend setup complete"
cd ..

# Step 4: Verify credentials
echo ""
echo "🔍 Step 4: Verifying credentials..."
CRED_PATH="../firebase-credentials.json"

if [ -f "$CRED_PATH" ]; then
    echo "✅ Found Firebase credentials: $CRED_PATH"
else
    echo "⚠️  Firebase credentials not found at: $CRED_PATH"
    echo "   Please download from:"
    echo "   https://console.firebase.google.com/project/srs-creator-app/settings/serviceaccounts/adminsdk"
fi

# Step 5: Create .env file if needed
echo ""
echo "🔧 Step 5: Checking configuration..."
if [ ! -f "backend/.env" ]; then
    echo "Creating backend/.env from configs/secrets.env..."
    cp configs/secrets.env backend/.env
    echo "⚠️  Please edit backend/.env with your actual API keys"
else
    echo "✅ backend/.env already exists"
fi

if [ ! -f "frontend/.env.local" ]; then
    echo "Creating frontend/.env.local..."
    echo "REACT_APP_API_URL=http://localhost:8000" > frontend/.env.local
    echo "REACT_APP_PROJECT_ID=default-project" >> frontend/.env.local
    echo "✅ Created frontend/.env.local"
else
    echo "✅ frontend/.env.local already exists"
fi

echo ""
echo "✅ Setup Complete!"
echo ""
echo "📝 Next Steps:"
echo ""
echo "1. Edit backend/.env with your API keys"
echo "2. Start backend:"
echo "   cd backend && source venv/bin/activate && python run_server.py"
echo ""
echo "3. In another terminal, start frontend:"
echo "   cd frontend && npm start"
echo ""
echo "4. Open http://localhost:3000"
echo ""
echo "📚 Documentation:"
echo "   - Credentials: docs/CREDENTIALS_EXPLAINED.md"
echo "   - Setup: SETUP_GUIDE.md"
echo "   - Architecture: docs/ARCHITECTURE.md"

