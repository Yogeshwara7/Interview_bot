import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { verifyAccessCode, startCandidateSession } from '../services/api';

export default function CandidateLogin() {
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [accessCode, setAccessCode] = useState("");
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleLogin = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            // 1. Verify Code
            await verifyAccessCode(accessCode);

            // 2. Start Session
            const data = await startCandidateSession(accessCode, name, email);
            
            navigate(`/realtime-interview/${data.session_id}`, {
                state: {
                    question: data.question,
                    jobTitle: data.job_title
                }
            });
        } catch (err) {
            console.error("Login error", err);
            alert(err.message || "Something went wrong");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="flex flex-col items-center justify-center min-h-screen p-4 bg-gray-900 text-white">
            <div className="max-w-md w-full bg-gray-800 p-8 rounded-2xl shadow-2xl border border-gray-700">
                <h1 className="text-3xl font-bold mb-2 text-center bg-gradient-to-r from-green-400 to-blue-500 text-transparent bg-clip-text">
                    Candidate Portal
                </h1>
                <p className="text-center text-gray-400 mb-8">Enter your details to begin the interview</p>

                <form onSubmit={handleLogin} className="space-y-4">
                    <div>
                        <label className="block text-sm text-gray-400 mb-1">Full Name</label>
                        <input
                            type="text"
                            className="w-full bg-gray-700 p-3 rounded-lg border border-gray-600 focus:border-blue-500 outline-none text-white"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            required
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-gray-400 mb-1">Email Address</label>
                        <input
                            type="email"
                            className="w-full bg-gray-700 p-3 rounded-lg border border-gray-600 focus:border-blue-500 outline-none text-white"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-gray-400 mb-1">Access Code</label>
                        <input
                            type="text"
                            className="w-full bg-gray-700 p-3 rounded-lg border border-gray-600 focus:border-blue-500 outline-none text-white font-mono tracking-widest uppercase"
                            placeholder="XXXXXX"
                            value={accessCode}
                            onChange={(e) => setAccessCode(e.target.value.toUpperCase())}
                            required
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-green-600 hover:bg-green-500 text-white font-bold py-3 px-6 rounded-lg transition-all transform hover:scale-105 disabled:opacity-50 mt-4"
                    >
                        {loading ? "Verifying..." : "Start Interview"}
                    </button>
                </form>
            </div>
            <p className="mt-8 text-gray-600 text-sm">Powered by Adaptive Interview AI</p>
        </div>
    );
}
