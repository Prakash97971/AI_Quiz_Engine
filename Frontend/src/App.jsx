import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate } from 'react-router-dom';
import { GoogleLogin } from '@react-oauth/google';
import axios from 'axios';
import QuizGenerator from './pages/QuizGenerator';
import QuizLibrary from './pages/QuizLibrary';
import AttemptQuiz from './pages/AttemptQuiz';
import Leaderboard from './pages/Leaderboard';

function App() {
  const [user, setUser] = useState(null);

  // 1. NEW: Check localStorage when the app first loads
  useEffect(() => {
    const savedUser = localStorage.getItem('quiz_user');
    if (savedUser) {
      setUser(JSON.parse(savedUser));
    }
  }, []);

  const handleLoginSuccess = async (credentialResponse) => {
    try {
      // Use the environment variable, with a fallback to localhost for local testing
      const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:10000';
      
      const res = await axios.post(`${API_URL}/api/auth/google`, {
        token: credentialResponse.credential,
      });
      
      setUser(res.data.user);
      
      // 2. NEW: Save the user data to localStorage so it survives a refresh
      localStorage.setItem('quiz_user', JSON.stringify(res.data.user));
      
    } catch (err) {
      console.error("Login backend verification failed:", err);
    }
  };

  // 3. NEW: A simple logout function
  const handleLogout = () => {
    localStorage.removeItem('quiz_user');
    setUser(null);
  };

  if (!user) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', backgroundColor: '#f0f4f8', fontFamily: 'sans-serif' }}>
        <div style={{ backgroundColor: 'white', padding: '40px', borderRadius: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)', textAlign: 'center', maxWidth: '400px', width: '100%' }}>
          <h1 style={{ color: '#333', marginBottom: '10px' }}>Quiz Engine</h1>
          <p style={{ color: '#666', marginBottom: '30px' }}>Please sign in to access your dashboard.</p>
          <div style={{ display: 'flex', justifyContent: 'center' }}>
            <GoogleLogin 
              onSuccess={handleLoginSuccess} 
              onError={() => console.log('Login Failed')} 
            />
          </div>
        </div>
      </div>
    );
  }

  return (
    <Router>
      <div style={{ minHeight: '100vh', backgroundColor: '#f0f4f8', fontFamily: 'sans-serif' }}>
        
        <nav style={{ backgroundColor: 'white', padding: '15px 30px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ margin: 0, color: '#007bff' }}>Quiz Engine</h2>
          
          <div style={{ display: 'flex', gap: '25px', alignItems: 'center' }}>
            <Link to="/" style={{ textDecoration: 'none', fontWeight: '500', color: '#444' }}>Generate</Link>
            <Link to="/quizzes" style={{ textDecoration: 'none', fontWeight: '500', color: '#444' }}>Library</Link>
            
            <div style={{ display: 'flex', alignItems: 'center', gap: '15px', borderLeft: '1px solid #ddd', paddingLeft: '20px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <img src={user.picture} alt="profile" style={{ width: '36px', height: '36px', borderRadius: '50%', border: '2px solid #007bff' }} />
                <span style={{ fontWeight: '500', color: '#333' }}>{user.name.split(' ')[0]}</span>
              </div>
              
              {/* 4. NEW: Logout Button */}
              <button 
                onClick={handleLogout}
                style={{
                  padding: '6px 12px',
                  backgroundColor: '#dc3545',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer',
                  fontSize: '14px',
                  fontWeight: 'bold'
                }}
              >
                Logout
              </button>
            </div>
          </div>
        </nav>

        <main style={{ padding: '30px', maxWidth: '1000px', margin: '0 auto' }}>
          <Routes>
            <Route path="/" element={<QuizGenerator user={user} />} />
            <Route path="/quizzes" element={<QuizLibrary user={user} />} />
            {/* Add these two routes to make the buttons functional */}
            <Route path="/attempt/:id" element={<AttemptQuiz user={user} />} />
            <Route path="/leaderboard/:id" element={<Leaderboard />} />
            {/* Catch-all */}
            <Route path="*" element={<Navigate to="/" />} />
        </Routes>
        </main>
          
      </div>
    </Router>
  );
}

export default App;