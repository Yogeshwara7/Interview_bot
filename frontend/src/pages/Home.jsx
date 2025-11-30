import { useNavigate } from 'react-router-dom';

export default function Home() {
    const navigate = useNavigate();

    return (
        <div className="flex flex-col items-center justify-center min-h-screen p-4">
            <div className="max-w-2xl w-full bg-gray-800 p-8 rounded-2xl shadow-2xl border border-gray-700 text-center">
                <h1 className="text-4xl font-bold mb-6 bg-gradient-to-r from-blue-400 to-purple-500 text-transparent bg-clip-text">
                    Adaptive Interview AI
                </h1>
                <p className="text-gray-300 mb-8 text-lg">
                    AI-powered technical interviews that adapt to candidate responses
                </p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="bg-gray-700 p-6 rounded-xl border border-gray-600">
                        <h2 className="text-xl font-semibold text-blue-400 mb-3">For Candidates</h2>
                        <p className="text-gray-300 mb-4 text-sm">
                            Take your technical interview with our adaptive AI system
                        </p>
                        <button
                            onClick={() => navigate('/')}
                            className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 px-6 rounded-lg transition-all"
                        >
                            Start Interview
                        </button>
                    </div>

                    <div className="bg-gray-700 p-6 rounded-xl border border-gray-600">
                        <h2 className="text-xl font-semibold text-green-400 mb-3">For Recruiters</h2>
                        <p className="text-gray-300 mb-4 text-sm">
                            Create jobs and manage candidate interviews
                        </p>
                        <button
                            onClick={() => navigate('/admin')}
                            className="w-full bg-green-600 hover:bg-green-500 text-white font-bold py-3 px-6 rounded-lg transition-all"
                        >
                            Admin Dashboard
                        </button>
                    </div>
                </div>

                <div className="mt-8 pt-6 border-t border-gray-700">
                    <h3 className="text-lg font-semibold text-white mb-4">Features</h3>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                        <div className="text-gray-400">
                            <div className="text-blue-400 font-semibold">Adaptive Difficulty</div>
                            Questions adjust based on performance
                        </div>
                        <div className="text-gray-400">
                            <div className="text-green-400 font-semibold">Real-time Evaluation</div>
                            Instant feedback and scoring
                        </div>
                        <div className="text-gray-400">
                            <div className="text-purple-400 font-semibold">Comprehensive Reports</div>
                            Detailed analysis for recruiters
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
