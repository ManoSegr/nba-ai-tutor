#!/bin/bash

# NBA AI Tutor - Quick Setup Script
# This script automates the initial setup process

set -e  # Exit on error

echo "🏀 NBA AI Tutor - Quick Setup"
echo "================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Check prerequisites
echo "Checking prerequisites..."
echo ""

# Check Node.js
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    print_success "Node.js installed: $NODE_VERSION"
else
    print_error "Node.js is not installed. Please install Node.js 18+ from https://nodejs.org/"
    exit 1
fi

# Check Python
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    print_success "Python installed: $PYTHON_VERSION"
else
    print_error "Python 3 is not installed. Please install Python 3.11+ from https://python.org/"
    exit 1
fi

# Check npm
if command -v npm &> /dev/null; then
    NPM_VERSION=$(npm --version)
    print_success "npm installed: v$NPM_VERSION"
else
    print_error "npm is not installed."
    exit 1
fi

echo ""
echo "================================"
echo ""

# Backend Setup
echo "📦 Setting up Backend..."
echo ""

cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    print_info "Creating Python virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_info "Virtual environment already exists"
fi

# Activate virtual environment
print_info "Activating virtual environment..."
source venv/bin/activate

# Install Python dependencies
print_info "Installing Python dependencies..."
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
print_success "Python dependencies installed"

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    print_info "Creating backend .env file..."
    cp .env.example .env
    print_success "Backend .env created - Please edit with your API keys"
else
    print_info "Backend .env already exists"
fi

cd ..

echo ""
echo "================================"
echo ""

# Frontend Setup
echo "🎨 Setting up Frontend..."
echo ""

cd frontend

# Install Node dependencies
print_info "Installing Node.js dependencies..."
npm install --silent
print_success "Node.js dependencies installed"

# Create .env.local file if it doesn't exist
if [ ! -f ".env.local" ]; then
    print_info "Creating frontend .env.local file..."
    cp .env.example .env.local
    print_success "Frontend .env.local created - Please edit with your configuration"
else
    print_info "Frontend .env.local already exists"
fi

cd ..

echo ""
echo "================================"
echo ""
echo "✅ Setup Complete!"
echo ""
echo "📝 Next Steps:"
echo ""
echo "1. Configure your environment variables:"
echo "   - backend/.env (add OPENAI_API_KEY and DATABASE_URL)"
echo "   - frontend/.env.local (add NEXT_PUBLIC_SUPABASE_URL and keys)"
echo ""
echo "2. Set up your database:"
echo "   - Create a PostgreSQL database (or use Supabase)"
echo "   - Update DATABASE_URL in backend/.env"
echo ""
echo "3. Start the development servers:"
echo ""
echo "   Backend:"
echo "   $ cd backend"
echo "   $ source venv/bin/activate"
echo "   $ python main.py"
echo ""
echo "   Frontend (in a new terminal):"
echo "   $ cd frontend"
echo "   $ npm run dev"
echo ""
echo "4. Open http://localhost:3000 in your browser"
echo ""
echo "📚 For detailed instructions, see docs/SETUP.md"
echo ""
echo "🎉 Happy coding!"
