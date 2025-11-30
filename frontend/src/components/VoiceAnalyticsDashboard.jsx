import React, { useState, useEffect } from 'react';
import './VoiceAnalyticsDashboard.css';

const VoiceAnalyticsDashboard = ({ sessionId, isOpen, onClose }) => {
  const [analytics, setAnalytics] = useState(null);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    if (isOpen && sessionId) {
      loadAnalytics();
    }
  }, [isOpen, sessionId]);

  const loadAnalytics = async () => {
    setLoading(true);
    setError(null);

    try {
      // Load session analytics
      const analyticsResponse = await fetch(`/api/voice-analytics/sessions/${sessionId}`);
      if (analyticsResponse.ok) {
        const analyticsData = await analyticsResponse.json();
        setAnalytics(analyticsData.analytics);
      }

      // Load comprehensive report
      const reportResponse = await fetch(`/api/voice-analytics/sessions/${sessionId}/report`);
      if (reportResponse.ok) {
        const reportData = await reportResponse.json();
        setReport(reportData.report);
      }
    } catch (err) {
      setError('Failed to load analytics data');
      console.error('Analytics loading error:', err);
    } finally {
      setLoading(false);
    }
  };

  const exportData = async () => {
    try {
      const response = await fetch(`/api/voice-analytics/sessions/${sessionId}/export`);
      if (response.ok) {
        const data = await response.json();
        
        // Create and download file
        const blob = new Blob([JSON.stringify(data.export_data, null, 2)], {
          type: 'application/json'
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `voice-analytics-${sessionId}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      }
    } catch (err) {
      console.error('Export error:', err);
    }
  };

  const formatDuration = (seconds) => {
    if (!seconds) return '0s';
    
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);
    
    if (minutes > 0) {
      return `${minutes}m ${remainingSeconds}s`;
    }
    return `${remainingSeconds}s`;
  };

  const formatPercentage = (value) => {
    return `${Math.round(value * 100)}%`;
  };

  const getQualityColor = (score) => {
    if (score >= 0.8) return '#22c55e'; // Green
    if (score >= 0.6) return '#f59e0b'; // Yellow
    return '#ef4444'; // Red
  };

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.8) return '#22c55e'; // Green
    if (confidence >= 0.6) return '#f59e0b'; // Yellow
    return '#ef4444'; // Red
  };

  if (!isOpen) return null;

  return (
    <div className="analytics-overlay" role="dialog" aria-labelledby="analytics-title" aria-modal="true">
      <div className="analytics-dashboard">
        <div className="analytics-header">
          <h2 id="analytics-title">Voice Analytics Dashboard</h2>
          <div className="analytics-actions">
            <button onClick={exportData} className="export-btn" title="Export analytics data">
              📊 Export
            </button>
            <button onClick={onClose} className="close-btn" aria-label="Close analytics dashboard">
              ×
            </button>
          </div>
        </div>

        {loading && (
          <div className="analytics-loading">
            <div className="loading-spinner"></div>
            <p>Loading analytics...</p>
          </div>
        )}

        {error && (
          <div className="analytics-error">
            <p>⚠️ {error}</p>
            <button onClick={loadAnalytics} className="retry-btn">Retry</button>
          </div>
        )}

        {analytics && !loading && (
          <div className="analytics-content">
            {/* Tab Navigation */}
            <div className="analytics-tabs">
              <button
                className={`tab ${activeTab === 'overview' ? 'active' : ''}`}
                onClick={() => setActiveTab('overview')}
              >
                Overview
              </button>
              <button
                className={`tab ${activeTab === 'quality' ? 'active' : ''}`}
                onClick={() => setActiveTab('quality')}
              >
                Quality
              </button>
              <button
                className={`tab ${activeTab === 'usage' ? 'active' : ''}`}
                onClick={() => setActiveTab('usage')}
              >
                Usage
              </button>
              <button
                className={`tab ${activeTab === 'insights' ? 'active' : ''}`}
                onClick={() => setActiveTab('insights')}
              >
                Insights
              </button>
            </div>

            {/* Overview Tab */}
            {activeTab === 'overview' && (
              <div className="tab-content">
                <div className="metrics-grid">
                  <div className="metric-card">
                    <h3>Total Interactions</h3>
                    <div className="metric-value">{analytics.total_interactions}</div>
                    <div className="metric-breakdown">
                      <span>Voice: {analytics.voice_interactions}</span>
                      <span>Text: {analytics.text_interactions}</span>
                      <span>Hybrid: {analytics.hybrid_interactions}</span>
                    </div>
                  </div>

                  <div className="metric-card">
                    <h3>Recording Time</h3>
                    <div className="metric-value">{formatDuration(analytics.total_recording_time)}</div>
                    <div className="metric-detail">
                      Avg: {formatDuration(analytics.average_recording_time)}
                    </div>
                  </div>

                  <div className="metric-card">
                    <h3>Success Rate</h3>
                    <div className="metric-value" style={{ color: getQualityColor(analytics.success_rate) }}>
                      {formatPercentage(analytics.success_rate)}
                    </div>
                    <div className="metric-detail">
                      Error Rate: {formatPercentage(analytics.error_rate)}
                    </div>
                  </div>

                  <div className="metric-card">
                    <h3>Average Confidence</h3>
                    <div className="metric-value" style={{ color: getConfidenceColor(analytics.average_confidence) }}>
                      {formatPercentage(analytics.average_confidence)}
                    </div>
                    <div className="metric-detail">
                      Quality Score: {Math.round(analytics.average_quality_score * 100)}%
                    </div>
                  </div>
                </div>

                <div className="session-info">
                  <h3>Session Information</h3>
                  <div className="info-grid">
                    <div className="info-item">
                      <label>Session ID:</label>
                      <span>{analytics.session_id}</span>
                    </div>
                    <div className="info-item">
                      <label>Candidate ID:</label>
                      <span>{analytics.candidate_id}</span>
                    </div>
                    <div className="info-item">
                      <label>Start Time:</label>
                      <span>{new Date(analytics.start_time).toLocaleString()}</span>
                    </div>
                    {analytics.end_time && (
                      <div className="info-item">
                        <label>End Time:</label>
                        <span>{new Date(analytics.end_time).toLocaleString()}</span>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Quality Tab */}
            {activeTab === 'quality' && report && (
              <div className="tab-content">
                <div className="quality-metrics">
                  <div className="quality-section">
                    <h3>Recognition Quality</h3>
                    <div className="quality-stats">
                      <div className="stat-item">
                        <label>Average Confidence:</label>
                        <div className="confidence-bar">
                          <div 
                            className="confidence-fill" 
                            style={{ 
                              width: `${analytics.average_confidence * 100}%`,
                              backgroundColor: getConfidenceColor(analytics.average_confidence)
                            }}
                          ></div>
                          <span>{formatPercentage(analytics.average_confidence)}</span>
                        </div>
                      </div>
                      
                      {report.quality_analysis?.recognitionAccuracy && (
                        <div className="recognition-distribution">
                          <h4>Confidence Distribution</h4>
                          <div className="distribution-bars">
                            <div className="dist-item">
                              <label>High (≥80%):</label>
                              <span>{report.quality_analysis.recognitionAccuracy.distribution?.high || 0}</span>
                            </div>
                            <div className="dist-item">
                              <label>Medium (60-80%):</label>
                              <span>{report.quality_analysis.recognitionAccuracy.distribution?.medium || 0}</span>
                            </div>
                            <div className="dist-item">
                              <label>Low (<60%):</label>
                              <span>{report.quality_analysis.recognitionAccuracy.distribution?.low || 0}</span>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="quality-section">
                    <h3>Audio Quality</h3>
                    {report.quality_analysis?.audioQuality && (
                      <div className="audio-stats">
                        <div className="stat-item">
                          <label>Average Level:</label>
                          <span>{Math.round(report.quality_analysis.audioQuality.average * 100)}%</span>
                        </div>
                        <div className="stat-item">
                          <label>Peak Level:</label>
                          <span>{Math.round(report.quality_analysis.audioQuality.peak * 100)}%</span>
                        </div>
                        <div className="stat-item">
                          <label>Consistency:</label>
                          <span>{Math.round(report.quality_analysis.audioQuality.consistency * 100)}%</span>
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="quality-section">
                    <h3>Processing Performance</h3>
                    {report.quality_analysis?.processingPerformance && (
                      <div className="performance-stats">
                        <div className="stat-item">
                          <label>Average Time:</label>
                          <span>{Math.round(report.quality_analysis.processingPerformance.average)}ms</span>
                        </div>
                        <div className="stat-item">
                          <label>95th Percentile:</label>
                          <span>{Math.round(report.quality_analysis.processingPerformance.p95)}ms</span>
                        </div>
                        <div className="stat-item">
                          <label>99th Percentile:</label>
                          <span>{Math.round(report.quality_analysis.processingPerformance.p99)}ms</span>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Usage Tab */}
            {activeTab === 'usage' && report && (
              <div className="tab-content">
                <div className="usage-analysis">
                  <div className="usage-section">
                    <h3>Mode Usage</h3>
                    <div className="mode-chart">
                      <div className="mode-item">
                        <label>Voice Only:</label>
                        <div className="usage-bar">
                          <div 
                            className="usage-fill voice" 
                            style={{ width: `${(analytics.voice_interactions / analytics.total_interactions) * 100}%` }}
                          ></div>
                          <span>{analytics.voice_interactions}</span>
                        </div>
                      </div>
                      <div className="mode-item">
                        <label>Text Only:</label>
                        <div className="usage-bar">
                          <div 
                            className="usage-fill text" 
                            style={{ width: `${(analytics.text_interactions / analytics.total_interactions) * 100}%` }}
                          ></div>
                          <span>{analytics.text_interactions}</span>
                        </div>
                      </div>
                      <div className="mode-item">
                        <label>Hybrid:</label>
                        <div className="usage-bar">
                          <div 
                            className="usage-fill hybrid" 
                            style={{ width: `${(analytics.hybrid_interactions / analytics.total_interactions) * 100}%` }}
                          ></div>
                          <span>{analytics.hybrid_interactions}</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="usage-section">
                    <h3>Engagement Metrics</h3>
                    <div className="engagement-stats">
                      <div className="stat-item">
                        <label>Total Replays:</label>
                        <span>{analytics.total_replays}</span>
                      </div>
                      <div className="stat-item">
                        <label>Total Edits:</label>
                        <span>{analytics.total_edits}</span>
                      </div>
                      <div className="stat-item">
                        <label>Mode Switches:</label>
                        <span>{analytics.mode_switches}</span>
                      </div>
                      <div className="stat-item">
                        <label>Fallback Rate:</label>
                        <span>{formatPercentage(analytics.fallback_rate)}</span>
                      </div>
                    </div>
                  </div>

                  {report.usage_patterns && (
                    <div className="usage-section">
                      <h3>Usage Patterns</h3>
                      <div className="pattern-stats">
                        <div className="stat-item">
                          <label>Preferred Mode:</label>
                          <span className="preferred-mode">{report.usage_patterns.preferred_mode}</span>
                        </div>
                        <div className="stat-item">
                          <label>Voice Adoption:</label>
                          <span>{formatPercentage(report.usage_patterns.voice_adoption_rate)}</span>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Insights Tab */}
            {activeTab === 'insights' && report && (
              <div className="tab-content">
                <div className="insights-section">
                  {report.insights && report.insights.length > 0 && (
                    <div className="insights-list">
                      <h3>📊 Key Insights</h3>
                      {report.insights.map((insight, index) => (
                        <div key={index} className="insight-item">
                          <span className="insight-icon">💡</span>
                          <p>{insight}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {report.recommendations && report.recommendations.length > 0 && (
                    <div className="recommendations-list">
                      <h3>🎯 Recommendations</h3>
                      {report.recommendations.map((recommendation, index) => (
                        <div key={index} className="recommendation-item">
                          <span className="recommendation-icon">🔧</span>
                          <p>{recommendation}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {report.error_analysis && (
                    <div className="error-analysis">
                      <h3>⚠️ Error Analysis</h3>
                      <div className="error-stats">
                        <div className="stat-item">
                          <label>Error Rate:</label>
                          <span style={{ color: analytics.error_rate > 0.1 ? '#ef4444' : '#22c55e' }}>
                            {formatPercentage(report.error_analysis.error_rate)}
                          </span>
                        </div>
                        <div className="stat-item">
                          <label>Recovery Rate:</label>
                          <span>{formatPercentage(report.error_analysis.recovery_rate)}</span>
                        </div>
                      </div>
                      
                      {report.error_analysis.error_types && Object.keys(report.error_analysis.error_types).length > 0 && (
                        <div className="error-breakdown">
                          <h4>Error Types</h4>
                          {Object.entries(report.error_analysis.error_types).map(([type, count]) => (
                            <div key={type} className="error-type">
                              <span>{type}:</span>
                              <span>{count}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default VoiceAnalyticsDashboard;