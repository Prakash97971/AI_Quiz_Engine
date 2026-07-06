import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:10000';

function AttemptQuiz({ user }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [quiz, setQuiz] = useState(null);
  const [loading, setLoading] = useState(true);
  const [userAnswers, setUserAnswers] = useState({});
  useEffect(() => {
    axios.get(`${API_URL}/api/quizzes/${id}`)
      .then(res => {
        setQuiz(res.data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error loading quiz:", err);
        setLoading(false);
      });
  }, [id]);

  // Define loading/null states first
  if (loading) return <div style={{ textAlign: 'center', padding: '50px' }}>Loading quiz...</div>;
  if (!quiz) return <div style={{ textAlign: 'center', padding: '50px' }}>Quiz not found.</div>;

  // Now calculate helper variables safely
  const hasAttempted = quiz.submissions?.find(s => s.email === user?.email);
  const questionList = Array.isArray(quiz.result) ? quiz.result : (quiz.result?.questions || []);

  const handleOptionChange = (questionIndex, selectedOption) => {
    setUserAnswers({ ...userAnswers, [questionIndex]: selectedOption });
  };

  const handleSubmit = async () => {
    // Now hasAttempted is accessible here
    if (hasAttempted && !window.confirm("Retaking this quiz will overwrite your previous score. Continue?")) {
      return;
    }

    let correctCount = 0;
    questionList.forEach((item, index) => {
      if (userAnswers[index] === item.answer) {
        correctCount++;
      }
    });

    const score = Math.round((correctCount / questionList.length) * 100);

    try {
      await axios.post(`${API_URL}/api/quizzes/submit`, {
        quizId: id,
        email: user.email,
        userName: user.name,
        score: score
      });
      alert(`Quiz submitted! Your score: ${score}%`);
      navigate(`/leaderboard/${id}`);
    } catch (err) {
      console.error("Submission failed", err);
      alert("Failed to submit score.");
    }
  };

  return (
    <div style={{ maxWidth: '700px', margin: '0 auto', padding: '20px' }}>
      <button onClick={() => navigate('/quizzes')} style={{ marginBottom: '20px', cursor: 'pointer' }}>
        ← Back to Library
      </button>
      
      <h2>Topic: {quiz.topic}</h2>
      
      {questionList.length > 0 ? (
        questionList.map((item, index) => (
          <div key={index} style={{ backgroundColor: 'white', padding: '20px', borderRadius: '8px', marginBottom: '20px', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
            <p><strong>{index + 1}. {item.question}</strong></p>
            {Array.isArray(item.options) && item.options.map((opt, i) => (
              <div key={i} style={{ margin: '10px 0' }}>
                <input 
                  type="radio" 
                  name={`question-${index}`} 
                  id={`q${index}-opt${i}`} 
                  onChange={() => handleOptionChange(index, opt)}
                />
                <label htmlFor={`q${index}-opt${i}`} style={{ marginLeft: '10px' }}>{opt}</label>
              </div>
            ))}
          </div>
        ))
      ) : (
        <p>This quiz is still being processed or data is empty.</p>
      )}

      <button 
        onClick={handleSubmit}
        style={{ 
            width: '100%', 
            padding: '15px', 
            color: 'white', 
            border: 'none', 
            borderRadius: '8px', 
            fontSize: '16px', 
            cursor: 'pointer', 
            backgroundColor: '#28a745' // Always green
        }}
        >
        Submit Quiz
        </button>
    </div>
  );
}

export default AttemptQuiz;