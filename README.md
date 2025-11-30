# 🤖 Adaptive Interview Agent

An AI-powered technical interview system with **voice conversation capabilities** that adapts question difficulty based on candidate performance.

## ✨ Features

### 🎙️ Voice Interview System
- **Natural Voice Conversations**: Speak your answers naturally using Google Speech-to-Text
- **AI Voice Interviewer**: Questions spoken aloud with Google Text-to-Speech Neural2 voices
- **Real-time Processing**: Ultra-low latency voice interactions (< 1.5s end-to-end)
- **Automatic Fallbacks**: Seamless degradation to text mode when needed
- **Accessibility**: Full keyboard navigation, screen reader support, and voice guidance

### 🧠 Intelligent Interview Engine
- **Adaptive Difficulty**: Questions adjust based on candidate performance
- **Real-time Evaluation**: Instant AI feedback and scoring using Google Gemini
- **Voice Analytics**: Detailed metrics on voice interaction quality and performance
- **Comprehensive Reports**: Interview analytics with voice interaction insights

### 🎯 User Experience
- **Dual Interview Modes**: Choose between standard voice or real-time streaming interviews
- **Modern UI**: Clean, responsive design with voice controls and visual feedback
- **Error Recovery**: Intelligent error handling with clear user guidance
- **Multi-modal Input**: Voice, text, or hybrid input methods

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Supabase account (free tier works)
- Google Cloud Project with Speech-to-Text and Text-to-Speech APIs enabled

### 1. Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

Create `.env` file in `backend/` directory:
```env
# Google AI/Cloud Configuration
GOOGLE_API_KEY=your_gemini_api_key_here
GOOGLE_CLOUD_PROJECT_ID=your_google_cloud_project_id
GOOGLE_APPLICATION_CREDENTIALS=./google-cloud-credentials.json

# Supabase Configuration
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key

# Voice Service Configuration
STT_LANGUAGE_CODE=en-US
TTS_LANGUAGE_CODE=en-US
TTS_VOICE_NAME=en-US-Neural2-F
VOICE_PROCESSING_TIMEOUT=30
MAX_AUDIO_DURATION=300
```

**Voice Services Setup:**
1. Create a Google Cloud Project and enable Speech-to-Text and Text-to-Speech APIs
2. Create a service account with appropriate permissions
3. Download the service account key as `google-cloud-credentials.json` in the `backend/` directory

Run the database schema:
```sql
-- Copy and run the contents of backend/schema.sql in your Supabase SQL editor
```

### 2. Frontend Setup

```bash
cd frontend
npm install
```

### 3. Start the Application

**Option 1: Using batch files (Windows)**
- Double-click `start_backend.bat`
- Double-click `start_frontend.bat`

**Option 2: Manual start**

Terminal 1 (Backend):
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### 4. Access the Application

- **Candidate Portal**: http://localhost:5173
- **Admin Dashboard**: http://localhost:5173/admin
- **API Documentation**: http://localhost:8000/docs

## 🎙️ Voice Interview Features

### Interview Modes
- **Standard Voice Interview**: Traditional turn-based conversation with voice input/output
- **Real-time Voice Interview**: Streaming conversation with ultra-low latency
- **Text Fallback**: Automatic fallback to text mode if voice services are unavailable

### Voice Controls
- **Space Bar**: Toggle recording on/off
- **R Key**: Replay current question
- **H Key**: Open accessibility help
- **Volume Control**: Adjust audio output level
- **Visual Feedback**: Real-time audio level indicators and processing status

### Accessibility Features
- **Screen Reader Support**: Full ARIA labels and live regions
- **Keyboard Navigation**: Complete keyboard-only operation
- **Voice Guidance**: Audio instructions for first-time users
- **Multiple Input Methods**: Voice, text, or hybrid input options

## 📋 Usage Flow

### For Recruiters (Admin)
1. Go to `/admin`
2. Create a new job posting with voice interview options
3. Share the generated access code with candidates
4. Review detailed analytics including voice interaction metrics

### For Candidates
1. Go to the main page and enter your details with the access code
2. **Choose Interview Mode**:
   - Standard Voice Interview for traditional experience
   - Real-time Voice Interview for conversational flow
3. **Grant Microphone Permission** (for voice features)
4. **Complete the Interview**:
   - Speak your answers naturally or type as needed
   - Listen to AI-generated questions
   - Get real-time feedback and scoring
5. **View Results** with comprehensive voice interaction analytics

## 🏗️ Architecture

```
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # LLM integration
│   │   ├── db/             # Database layer
│   │   └── services/       # Business logic
│   └── requirements.txt
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # Reusable components
│   │   ├── pages/          # Page components
│   │   └── services/       # API client
│   └── package.json
└── README.md
```

## 🔧 API Endpoints

### Candidate Endpoints
- `POST /api/candidate/verify` - Verify access code
- `POST /api/candidate/start` - Start interview session
- `POST /api/candidate/answer` - Submit answer
- `GET /api/candidate/session/{id}/result` - Get results

### Admin Endpoints
- `POST /api/admin/jobs` - Create job
- `GET /api/admin/jobs` - List all jobs
- `GET /api/admin/jobs/{id}/interviews` - Get job interviews
- `GET /api/admin/interviews/{id}` - Get interview details

## 🛠️ Configuration

### Environment Variables

**Backend (.env)**
```env
GOOGLE_API_KEY=your_gemin
## 🎯 Voice
 System Testing

### Test Voice Components
```bash
cd backend
python simple_voice_test.py
```

### Check Voice Health
```bash
curl http://localhost:8000/api/voice/health
```

### Browser Compatibility
- **Chrome/Edge**: Full support for all voice features
- **Firefox**: Full support with minor audio format differences  
- **Safari**: Supported with WebKit audio limitations
- **Mobile**: Responsive design with touch-friendly voice controls

## 🔧 Troubleshooting

### Voice Issues

**Microphone Not Working**
- Check browser permissions for microphone access
- Ensure microphone is not being used by other applications
- Try refreshing the page and granting permissions again

**Audio Playback Issues**
- Check system volume and browser audio settings
- Verify speakers/headphones are connected properly
- Try different browsers if audio codec issues occur

**Voice Recognition Problems**
- Speak clearly and at normal pace
- Ensure quiet environment with minimal background noise
- Check internet connection for Google Speech-to-Text API
- Use text fallback if voice recognition consistently fails

**Google Cloud API Issues**
- Verify `GOOGLE_APPLICATION_CREDENTIALS` path is correct
- Check that Speech-to-Text and Text-to-Speech APIs are enabled
- Ensure service account has proper permissions
- Monitor API quotas and billing in Google Cloud Console

### Performance Issues

**High Latency**
- Check internet connection speed
- Verify Google Cloud region settings
- Monitor backend logs for processing bottlenecks
- Consider using real-time voice interview mode for better performance

**Audio Quality**
- Use headphones to prevent echo and feedback
- Ensure stable internet connection
- Check microphone quality and positioning
- Adjust audio settings in voice controls

## 📊 Voice Analytics

The system provides comprehensive voice interaction analytics:

- **Audio Quality Metrics**: Signal strength, noise levels, clarity scores
- **Processing Performance**: STT/TTS latency, end-to-end response times
- **User Behavior**: Voice vs text usage, retry patterns, error recovery
- **Accessibility Usage**: Keyboard shortcuts, screen reader interactions
- **Interview Flow**: Question replay frequency, mode switching patterns

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Google Cloud AI**: Speech-to-Text and Text-to-Speech APIs
- **Google Gemini**: Advanced language model for interview evaluation
- **Supabase**: Backend-as-a-Service for data management
- **React**: Frontend framework for modern UI
- **FastAPI**: High-performance Python web framework

---

**Ready to revolutionize technical interviews with AI-powered voice conversations!** 🚀🎙️