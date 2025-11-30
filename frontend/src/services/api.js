const API_URL = "http://localhost:8000/api";

// Candidate API endpoints
export const verifyAccessCode = async (accessCode) => {
    const response = await fetch(`${API_URL}/candidate/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ access_code: accessCode }),
    });
    if (!response.ok) throw new Error("Invalid access code");
    return response.json();
};

export const startCandidateSession = async (accessCode, name, email) => {
    const response = await fetch(`${API_URL}/candidate/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ access_code: accessCode, name, email }),
    });
    if (!response.ok) throw new Error("Failed to start interview session");
    return response.json();
};

export const submitAnswer = async (sessionId, answer) => {
    const response = await fetch(`${API_URL}/candidate/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, answer }),
    });
    if (!response.ok) throw new Error("Failed to submit answer");
    return response.json();
};

export const getInterviewResult = async (sessionId) => {
    const response = await fetch(`${API_URL}/candidate/session/${sessionId}/result`);
    if (!response.ok) throw new Error("Failed to get interview result");
    return response.json();
};

// Admin API endpoints
export const createJob = async (title, description, role) => {
    const response = await fetch(`${API_URL}/admin/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, description, role }),
    });
    if (!response.ok) throw new Error("Failed to create job");
    return response.json();
};

export const getAllJobs = async () => {
    const response = await fetch(`${API_URL}/admin/jobs`);
    if (!response.ok) throw new Error("Failed to fetch jobs");
    return response.json();
};

export const getJobInterviews = async (jobId) => {
    const response = await fetch(`${API_URL}/admin/jobs/${jobId}/interviews`);
    if (!response.ok) throw new Error("Failed to fetch job interviews");
    return response.json();
};

export const getInterviewDetails = async (interviewId) => {
    const response = await fetch(`${API_URL}/admin/interviews/${interviewId}`);
    if (!response.ok) throw new Error("Failed to fetch interview details");
    return response.json();
};

// Voice API endpoints
export const processVoiceAnswer = async (sessionId, audioData, languageCode = null) => {
    const response = await fetch(`${API_URL}/voice/process-answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
            session_id: sessionId, 
            audio_data: audioData,
            language_code: languageCode
        }),
    });
    if (!response.ok) throw new Error("Failed to process voice answer");
    return response.json();
};

export const generateQuestionAudio = async (text, voiceConfig = null, sessionId = null) => {
    const response = await fetch(`${API_URL}/voice/generate-question-audio`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
            text, 
            voice_config: voiceConfig,
            session_id: sessionId
        }),
    });
    if (!response.ok) throw new Error("Failed to generate question audio");
    return response.json();
};

export const replayQuestion = async (sessionId) => {
    const response = await fetch(`${API_URL}/voice/replay-question/${sessionId}`);
    if (!response.ok) throw new Error("Failed to replay question");
    return response.json();
};

export const switchInterviewMode = async (sessionId, mode) => {
    const response = await fetch(`${API_URL}/voice/switch-mode`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, mode }),
    });
    if (!response.ok) throw new Error("Failed to switch interview mode");
    return response.json();
};

export const getVoiceHealth = async () => {
    const response = await fetch(`${API_URL}/voice/health`);
    if (!response.ok) throw new Error("Failed to check voice health");
    return response.json();
};

export const getVoiceOptions = async () => {
    const response = await fetch(`${API_URL}/voice/voice-options`);
    if (!response.ok) throw new Error("Failed to get voice options");
    return response.json();
};
