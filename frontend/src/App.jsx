import { useState } from 'react'
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import CandidateLogin from './pages/CandidateLogin'
import AdminDashboard from './pages/AdminDashboard'
// import Interview from './pages/Interview'
import Result from './pages/Result'
import Home from './pages/Home' // Keeping Home as a fallback or dev route if needed
import RealtimeInterview from './components/RealtimeInterview'
import AudioTest from './pages/AudioTest'

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-900 text-white font-sans">
        <Routes>
          <Route path="/" element={<CandidateLogin />} />
          <Route path="/admin" element={<AdminDashboard />} />
          {/* <Route path="/interview/:sessionId" element={<Interview />} /> */}
          <Route path="/realtime-interview/:sessionId" element={<RealtimeInterview />} />
          <Route path="/result/:sessionId" element={<Result />} />
          <Route path="/audio-test" element={<AudioTest />} />
          <Route path="/dev" element={<Home />} />
        </Routes>
      </div>
    </Router>
  )
}

export default App
