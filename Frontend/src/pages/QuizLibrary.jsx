import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom'; 
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:10000';
// Receive 'user' as a prop from App.jsx
function QuizLibrary({ user }) {
  const [quizzes, setQuizzes] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate(); 

  // 1. Initial Fetch on Component Mount
  useEffect(() => {
    axios.get(`${API_URL}/api/quizzes/all`)
      .then(res => {
        setQuizzes(res.data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error loading library quizzes:", err);
        setLoading(false);
      });
  }, []);

  // 2. Automatic Polling for "Pending" Quizzes
  useEffect(() => {
    // Check if there are any quizzes still processing
    const hasPending = quizzes.some(q => q.status === 'pending');
    let interval;

    if (hasPending) {
      // If there are pending quizzes, ping the server every 3 seconds
      interval = setInterval(() => {
        axios.get(`${API_URL}/api/quizzes/all`)
          .then(res => {
            setQuizzes(res.data);
          })
          .catch(err => {
            console.error("Polling error:", err);
          });
      }, 3000); // 3000 milliseconds = 3 seconds
    }

    // Cleanup function to stop polling when the component unmounts 
    // or when there are no more pending quizzes
    return () => {
      if (interval) {
        clearInterval(interval);
      }
    };
  }, [quizzes]);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', marginTop: '50px', color: '#555', fontSize: '18px' }}>
        Loading community dashboard...
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto' }}>
      <h2 style={{ color: '#333', marginBottom: '25px', borderBottom: '2px solid #eaeaea', paddingBottom: '10px' }}>
        Community Library
      </h2>
      
      {quizzes.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px', backgroundColor: 'white', borderRadius: '12px', color: '#666' }}>
          <p>No quizzes generated yet. Be the first to create one!</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {quizzes.map((quiz) => {
            // Check if this specific user has submitted to this specific quiz
            const hasAttempted = quiz.submissions?.some(s => s.email === user?.email);
            
            return (
              <div 
                key={quiz._id} 
                style={{ 
                  padding: '20px', 
                  borderRadius: '12px', 
                  backgroundColor: 'white', 
                  boxShadow: '0 4px 6px rgba(0,0,0,0.05)',
                  display: 'flex', 
                  justifyContent: 'space-between', 
                  alignItems: 'center',
                  border: '1px solid #f0f0f0'
                }}
              >
                <div>
                  <h3 style={{ margin: '0 0 10px 0', textTransform: 'capitalize', color: '#222' }}>
                    {quiz.topic}
                  </h3>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px' }}>
                    <span style={{ color: '#666' }}>Status:</span>
                    <span style={{ 
                      padding: '4px 10px', 
                      borderRadius: '20px', 
                      fontSize: '12px',
                      fontWeight: 'bold',
                      backgroundColor: quiz.status === 'completed' ? '#e6f4ea' : '#fef5e5',
                      color: quiz.status === 'completed' ? '#1e8e3e' : '#f29900'
                    }}>
                      {quiz.status.toUpperCase()}
                    </span>
                  </div>
                </div>
                
                <div style={{ display: 'flex', gap: '12px' }}>
                  <button 
                    disabled={quiz.status !== 'completed'}
                    onClick={() => navigate(`/attempt/${quiz._id}`)}
                    style={{ 
                      padding: '10px 16px', 
                      background: quiz.status === 'completed' ? '#007bff' : '#e0e0e0', 
                      color: quiz.status === 'completed' ? 'white' : '#999', 
                      border: 'none', 
                      borderRadius: '6px', 
                      cursor: quiz.status === 'completed' ? 'pointer' : 'not-allowed',
                      fontWeight: '600'
                    }}
                  >
                    {/* Logic: Show "Retake Quiz" if already attempted, otherwise "Attempt Quiz" */}
                    {hasAttempted ? "Retake Quiz" : "Attempt Quiz"}
                  </button>
                  <button 
                    onClick={() => navigate(`/leaderboard/${quiz._id}`)}
                    style={{ 
                      padding: '10px 16px', 
                      background: '#f8f9fa', 
                      color: '#333', 
                      border: '1px solid #ccc', 
                      borderRadius: '6px', 
                      cursor: 'pointer',
                      fontWeight: '600'
                    }}
                  >
                    Leaderboard
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default QuizLibrary;