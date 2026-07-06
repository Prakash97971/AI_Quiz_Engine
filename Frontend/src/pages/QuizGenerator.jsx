import React, { useState } from 'react';
import axios from 'axios';

function QuizGenerator({ user }) {
  const [topic, setTopic] = useState('');
  const [numQuestions, setNumQuestions] = useState('');
  const [statusMessage, setStatusMessage] = useState('');

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!user) {
      setStatusMessage('⚠️ Please log in with Google first before creating a quiz!');
      return;
    }

    setStatusMessage('Checking database and submitting request...');
    const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:10000';
    try {
      const response = await axios.post(`${API_URL}/api/quizzes`, {
        topic: topic,
        // Send specified number, or leave empty so backend defaults to 10
        numQuestions: numQuestions ? parseInt(numQuestions) : undefined
      });

      if (response.data.message === "Quiz already exists!") {
        setStatusMessage(`🎉 This quiz already exists in our community library! You can find it under ID: ${response.data.quiz_id}`);
      } else {
        setStatusMessage('🚀 New quiz request submitted! It is generating right now. Check the Library in a moment.');
      }
    } catch (err) {
      console.error(err);
      setStatusMessage('❌ Failed to process quiz creation request.');
    }
  };

  return (
    <div style={{ 
      padding: '30px', 
      backgroundColor: 'white', 
      borderRadius: '12px', 
      boxShadow: '0 4px 12px rgba(0,0,0,0.05)', 
      maxWidth: '500px', 
      margin: '0 auto' 
    }}>
      <h2 style={{ marginTop: '0', color: '#333', marginBottom: '20px' }}>Create a New Quiz</h2>
      
      <form onSubmit={handleGenerate} style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '8px', fontWeight: '500', color: '#555' }}>
            Topic Name:
          </label>
          <input 
            type="text" 
            placeholder="e.g., Dynamic Programming, Operating Systems" 
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            required
            style={{ 
              width: '100%', 
              padding: '12px', 
              boxSizing: 'border-box', 
              border: '1px solid #ccc', 
              borderRadius: '6px', 
              fontSize: '16px' 
            }}
          />
        </div>
        
        <div>
          <label style={{ display: 'block', marginBottom: '8px', fontWeight: '500', color: '#555' }}>
            Number of Questions (Optional, defaults to 10):
          </label>
          <input 
            type="number" 
            placeholder="10" 
            value={numQuestions}
            onChange={(e) => setNumQuestions(e.target.value)}
            style={{ 
              width: '100%', 
              padding: '12px', 
              boxSizing: 'border-box', 
              border: '1px solid #ccc', 
              borderRadius: '6px', 
              fontSize: '16px' 
            }}
          />
        </div>

        <button 
          type="submit" 
          style={{ 
            padding: '14px', 
            background: '#007bff', 
            color: 'white', 
            border: 'none', 
            cursor: 'pointer', 
            borderRadius: '6px', 
            fontSize: '16px', 
            fontWeight: 'bold', 
            marginTop: '10px' 
          }}
        >
          Generate
        </button>
      </form>

      {statusMessage && (
        <div style={{ 
          marginTop: '25px', 
          padding: '15px', 
          background: '#f8f9fa', 
          borderLeft: '4px solid #007bff', 
          borderRadius: '4px', 
          fontWeight: '500', 
          color: '#333',
          lineHeight: '1.5'
        }}>
          {statusMessage}
        </div>
      )}
    </div>
  );
}

export default QuizGenerator;