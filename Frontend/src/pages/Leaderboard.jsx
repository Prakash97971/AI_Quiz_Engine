import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

function Leaderboard() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState({ topic: 'Loading...', scores: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:10000';
    // Fetch the quiz document which contains the submissions
    axios.get(`${API_URL}/api/quizzes/${id}`)
      .then(res => {
        // Access submissions directly from res.data as per the backend structure
        const submissions = res.data.submissions || []; 
        
        // Sort scores descending (Highest first)
        const sortedScores = [...submissions].sort((a, b) => b.score - a.score);
        
        setData({
          topic: res.data.topic || "Quiz",
          scores: sortedScores
        });
        
        setLoading(false);
      })
      .catch(err => {
        console.error("Error loading leaderboard:", err);
        setLoading(false);
      });
  }, [id]);

  if (loading) return <div style={{ textAlign: 'center', padding: '50px' }}>Loading leaderboard...</div>;

  return (
    <div style={{ maxWidth: '600px', margin: '0 auto', padding: '20px' }}>
      <button onClick={() => navigate('/quizzes')} style={{ marginBottom: '20px', cursor: 'pointer', padding: '8px 12px' }}>
        ← Back to Library
      </button>

      <div style={{ backgroundColor: 'white', padding: '30px', borderRadius: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.05)' }}>
        <h2 style={{ marginTop: 0, color: '#333' }}>Leaderboard: {data.topic}</h2>
        
        {data.scores.length === 0 ? (
          <p style={{ textAlign: 'center', color: '#777' }}>No submissions yet. Be the first to play!</p>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: '20px' }}>
            <thead>
              <tr style={{ borderBottom: '2px solid #f0f0f0' }}>
                <th style={{ textAlign: 'left', padding: '10px' }}>Rank</th>
                <th style={{ textAlign: 'left', padding: '10px' }}>Name</th>
                <th style={{ textAlign: 'right', padding: '10px' }}>Score</th>
              </tr>
            </thead>
            <tbody>
              {data.scores.map((entry, index) => (
                <tr key={index} style={{ borderBottom: '1px solid #f9f9f9' }}>
                  <td style={{ padding: '15px' }}>#{index + 1}</td>
                  <td style={{ padding: '15px' }}>{entry.userName}</td>
                  <td style={{ padding: '15px', textAlign: 'right', fontWeight: 'bold', color: '#007bff' }}>{entry.score}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

export default Leaderboard;