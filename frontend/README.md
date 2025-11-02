# SRS Creator RAG Chatbot Frontend

React frontend for the RAG-powered chatbot with evidence traceability.

## 🚀 Setup

### Prerequisites

- Node.js 16+
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Edit environment file with your backend URL
nano .env
```

### Development

```bash
# Start development server
npm start

# Open http://localhost:3000
```

### Build for Production

```bash
# Build static files
npm run build

# The build folder contains the production build
```

## 🏗️ Architecture

### Components

- **Chatbot**: Main chat interface with message display
- **FileUpload**: KB file upload component with preview
- **App**: Main app component with layout

### Services

- **chatbotService**: API client for backend communication

## 🔧 Configuration

Edit `.env` to configure:

```bash
REACT_APP_API_URL=http://localhost:8000  # Backend URL
REACT_APP_PROJECT_ID=default-project     # Project ID
```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── components/          # React components
│   │   ├── Chatbot.tsx      # Chat interface
│   │   ├── FileUpload.tsx   # Upload component
│   │   └── *.css           # Component styles
│   ├── services/            # API services
│   │   └── chatbotService.ts
│   ├── App.tsx              # Main app
│   ├── index.tsx            # Entry point
│   └── config.ts            # Configuration
├── public/                  # Static files
├── package.json
└── tsconfig.json
```

## 🎨 Features

- Clean, modern UI with gradient design
- Real-time chat interface
- File upload with preview
- Source references in responses
- Responsive design
- Loading states and error handling

## 🚢 Deployment

### Firebase Hosting

```bash
# Install Firebase CLI
npm install -g firebase-tools

# Login
firebase login

# Build
npm run build

# Deploy
firebase deploy --only hosting
```

### Docker

```bash
# Build
docker build -t srs-rag-chatbot-frontend .

# Run
docker run -p 3000:80 srs-rag-chatbot-frontend
```

## 🔗 API Integration

The frontend communicates with the backend API at the configured URL:

- `POST /chatbot/upload-kb`: Upload KB files
- `POST /chatbot/query`: Query the chatbot

See the backend documentation for API details.

