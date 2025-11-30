import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getInterviewResult } from '../services/api';

export default function Result() {
    const { sessionId } = useParams();
    const navigate = useNavigate();
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchResult = async () => {
            try {
                const data = await getInterviewResult(sessionId);
                setResult(data);
                setError(null);
            } catch (error) {
                console.error("Error fetching result:", error);
                setError(error.message || "Failed to load interview results");
            } finally {
                setLoading(false);
            }
        };
        fetchResult();
    }, [sessionId]);

    if (loading) return <div className="flex justify-center items-center h-screen text-white">Loading results...</div>;
    if (error) return <div className="text-center mt-20 text-red-400">Error: {error}</div>;
    if (!result) return <div className="text-center mt-20 text-gray-400">Result not found.</div>;

    const averageScore = result.overall_score || 0;

    return (
        <div className="max-w-4xl mx-auto p-6 min-h-screen">
            <div className="text-center mb-10">
                <h1 className="text-4xl font-bold bg-gradient-to-r from-green-400 to-blue-500 text-transparent bg-clip-text mb-2">
                    Interview Completed
                </h1>
                <p className="text-gray-400">Role: {result.job_title || 'Unknown Role'}</p>
                <p className="text-gray-500 text-sm">Candidate: {result.candidate_name || 'Unknown Candidate'}</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div className="bg-gray-800 p-6 rounded-xl border border-gray-700 text-center">
                    <h3 className="text-gray-400 text-sm uppercase">Overall Score</h3>
                    <p className="text-5xl font-bold text-white mt-2">{averageScore.toFixed(1)}<span className="text-xl text-gray-500">/10</span></p>
                </div>
                <div className="bg-gray-800 p-6 rounded-xl border border-gray-700 text-center">
                    <h3 className="text-gray-400 text-sm uppercase">Questions Answered</h3>
                    <p className="text-5xl font-bold text-white mt-2">{result.total_questions || 0}</p>
                </div>
                <div className="bg-gray-800 p-6 rounded-xl border border-gray-700 text-center">
                    <h3 className="text-gray-400 text-sm uppercase">Performance</h3>
                    <p className="text-3xl font-bold text-blue-400 mt-4">{result.performance || 'Unknown'}</p>
                </div>
            </div>

            <div className="space-y-6">
                <h2 className="text-2xl font-semibold text-white mb-4">Detailed Feedback</h2>
                {result.questions_and_answers && result.questions_and_answers.length > 0 ? result.questions_and_answers.map((item, idx) => (
                    <div key={idx} className="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div className="flex justify-between items-start mb-4">
                            <h3 className="font-medium text-blue-300">Question {idx + 1}</h3>
                            <span className={`px-3 py-1 rounded-full text-xs font-bold ${(item.score || 0) >= 8 ? 'bg-green-900 text-green-300' :
                                    (item.score || 0) >= 5 ? 'bg-yellow-900 text-yellow-300' :
                                        'bg-red-900 text-red-300'
                                }`}>
                                Score: {item.score || 0}/10
                            </span>
                        </div>
                        <p className="text-gray-300 mb-4 font-medium">{item.question || 'Question not available'}</p>
                        <div className="bg-gray-900 p-4 rounded-lg mb-4">
                            <p className="text-sm text-gray-400 mb-1">Your Answer:</p>
                            <p className="text-gray-300 italic">"{item.answer || 'No answer recorded'}"</p>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                            <div>
                                <p className="text-green-400 font-semibold mb-1">Strengths</p>
                                <p className="text-gray-400">{item.strengths || 'No strengths noted'}</p>
                            </div>
                            <div>
                                <p className="text-red-400 font-semibold mb-1">Weaknesses</p>
                                <p className="text-gray-400">{item.weaknesses || 'No weaknesses noted'}</p>
                            </div>
                        </div>
                        <div className="mt-4 pt-4 border-t border-gray-700">
                            <p className="text-blue-400 font-semibold mb-1">Feedback</p>
                            <p className="text-gray-400">{item.feedback || 'No feedback available'}</p>
                        </div>
                    </div>
                )) : (
                    <div className="text-center text-gray-400 py-8">
                        No detailed feedback available.
                    </div>
                )}
            </div>

            <div className="mt-10 text-center">
                <button
                    onClick={() => navigate('/')}
                    className="bg-gray-700 hover:bg-gray-600 text-white font-bold py-3 px-8 rounded-lg transition-colors"
                >
                    Back to Home
                </button>
            </div>
        </div>
    );
}
