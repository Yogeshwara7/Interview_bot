import { useState, useEffect } from 'react';
import { createJob, getAllJobs, getJobInterviews, getInterviewDetails } from '../services/api';

export default function AdminDashboard() {
    const [jobs, setJobs] = useState([]);
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [selectedJob, setSelectedJob] = useState(null);
    const [interviews, setInterviews] = useState([]);
    const [selectedInterview, setSelectedInterview] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        fetchJobs();
    }, []);

    const fetchJobs = async () => {
        try {
            const data = await getAllJobs();
            setJobs(data.jobs);
        } catch (err) {
            console.error("Failed to fetch jobs", err);
        }
    };

    const fetchJobInterviews = async (jobId) => {
        try {
            setLoading(true);
            const data = await getJobInterviews(jobId);
            setInterviews(data.interviews);
        } catch (err) {
            console.error("Failed to fetch interviews", err);
        } finally {
            setLoading(false);
        }
    };

    const handleJobSelect = (job) => {
        setSelectedJob(job);
        setSelectedInterview(null);
        fetchJobInterviews(job.id);
    };

    const handleInterviewSelect = async (interview) => {
        try {
            const data = await getInterviewDetails(interview.id);
            setSelectedInterview(data);
        } catch (err) {
            console.error("Failed to fetch interview details", err);
        }
    };

    const handleCreateJob = async (e) => {
        e.preventDefault();
        try {
            await createJob(title, description, title);
            setTitle("");
            setDescription("");
            fetchJobs();
            alert("Job Created Successfully!");
        } catch (err) {
            console.error("Error creating job", err);
            alert("Failed to create job");
        }
    };

    return (
        <div className="min-h-screen bg-gray-900 text-white p-8">
            <h1 className="text-3xl font-bold mb-8 text-blue-400">Admin Dashboard</h1>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Create Job */}
                <div className="bg-gray-800 p-6 rounded-xl border border-gray-700">
                    <h2 className="text-xl font-semibold mb-4">Create New Job</h2>
                    <form onSubmit={handleCreateJob} className="space-y-4">
                        <div>
                            <label className="block text-sm text-gray-400 mb-1">Job Title</label>
                            <input
                                type="text"
                                className="w-full bg-gray-700 p-2 rounded border border-gray-600 focus:border-blue-500 outline-none"
                                value={title}
                                onChange={(e) => setTitle(e.target.value)}
                                required
                            />
                        </div>
                        <div>
                            <label className="block text-sm text-gray-400 mb-1">Description / Requirements</label>
                            <textarea
                                className="w-full bg-gray-700 p-2 rounded border border-gray-600 focus:border-blue-500 outline-none h-32"
                                value={description}
                                onChange={(e) => setDescription(e.target.value)}
                                required
                            />
                        </div>
                        <button type="submit" className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded font-bold w-full">
                            Create Job
                        </button>
                    </form>
                </div>

                {/* Job List & Access Code Display */}
                <div className="bg-gray-800 p-6 rounded-xl border border-gray-700">
                    <h2 className="text-xl font-semibold mb-4">Active Jobs</h2>
                    <div className="space-y-4 max-h-[500px] overflow-y-auto pr-2 custom-scrollbar">
                        {jobs.map(job => (
                            <div
                                key={job.id}
                                className={`p-4 rounded border cursor-pointer transition-colors ${selectedJob?.id === job.id ? 'border-blue-500 bg-gray-700' : 'border-gray-600 hover:bg-gray-700'}`}
                                onClick={() => handleJobSelect(job)}
                            >
                                <div className="flex justify-between items-start">
                                    <div>
                                        <h3 className="font-bold text-lg">{job.title}</h3>
                                        <p className="text-sm text-gray-400 truncate w-64">{job.description}</p>
                                    </div>
                                    <div className="text-right">
                                        <span className="block text-xs text-gray-500">Access Code</span>
                                        <span className="font-mono text-xl text-green-400 font-bold tracking-widest">{job.access_code}</span>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>

                    {selectedJob && (
                        <div className="mt-6 pt-6 border-t border-gray-700 animate-fade-in">
                            <h3 className="font-semibold mb-2 text-blue-300">Job Details: {selectedJob.title}</h3>
                            <div className="bg-gray-900 p-4 rounded border border-gray-600">
                                <p className="text-sm text-gray-400 mb-1">Share this Access Code with candidates:</p>
                                <p className="font-mono text-3xl text-green-400 font-bold tracking-widest select-all">{selectedJob.access_code}</p>
                            </div>
                        </div>
                    )}
                </div>

                {/* Interview Management */}
                {selectedJob && (
                    <div className="bg-gray-800 p-6 rounded-xl border border-gray-700">
                        <h2 className="text-xl font-semibold mb-4">Interviews for {selectedJob.title}</h2>
                        {loading ? (
                            <div className="text-center py-8">Loading interviews...</div>
                        ) : interviews.length === 0 ? (
                            <div className="text-center py-8 text-gray-400">No interviews yet</div>
                        ) : (
                            <div className="space-y-3 max-h-[400px] overflow-y-auto">
                                {interviews.map(interview => (
                                    <div
                                        key={interview.id}
                                        className="p-3 rounded border border-gray-600 hover:bg-gray-700 cursor-pointer transition-colors"
                                        onClick={() => handleInterviewSelect(interview)}
                                    >
                                        <div className="flex justify-between items-start">
                                            <div>
                                                <h4 className="font-medium">{interview.candidate_name}</h4>
                                                <p className="text-sm text-gray-400">{interview.candidate_email}</p>
                                                <p className="text-xs text-gray-500">
                                                    {new Date(interview.start_time).toLocaleDateString()}
                                                </p>
                                            </div>
                                            <span className={`px-2 py-1 rounded text-xs font-bold ${
                                                interview.status === 'completed' 
                                                    ? 'bg-green-900 text-green-300' 
                                                    : 'bg-yellow-900 text-yellow-300'
                                            }`}>
                                                {interview.status}
                                            </span>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}

                        {selectedInterview && (
                            <div className="mt-6 pt-6 border-t border-gray-700">
                                <h3 className="font-semibold mb-4 text-blue-300">
                                    Interview Details - {selectedInterview.interview.candidate_name}
                                </h3>
                                <div className="grid grid-cols-2 gap-4 mb-4">
                                    <div className="bg-gray-900 p-3 rounded">
                                        <p className="text-sm text-gray-400">Overall Score</p>
                                        <p className="text-2xl font-bold text-white">
                                            {selectedInterview.overall_score}/10
                                        </p>
                                    </div>
                                    <div className="bg-gray-900 p-3 rounded">
                                        <p className="text-sm text-gray-400">Questions Answered</p>
                                        <p className="text-2xl font-bold text-white">
                                            {selectedInterview.answered_questions}/{selectedInterview.total_questions}
                                        </p>
                                    </div>
                                </div>
                                <div className="space-y-2 max-h-[200px] overflow-y-auto">
                                    {selectedInterview.interview.history?.filter(q => q.answer).map((q, idx) => (
                                        <div key={idx} className="bg-gray-900 p-3 rounded text-sm">
                                            <p className="text-blue-300 font-medium mb-1">Q{idx + 1}: {q.question}</p>
                                            <p className="text-gray-300 mb-1">A: {q.answer}</p>
                                            <p className="text-green-400">Score: {q.score}/10</p>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
