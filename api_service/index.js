const express = require('express');
// import express from express 
const cors = require('cors');
require('dotenv').config();
const { connectToServer, getDb } = require('./db');
const { connectKafkaProducer, sendQuizRequest } = require('./kafka'); 

const { OAuth2Client } = require('google-auth-library');
const googleClient = new OAuth2Client(process.env.GOOGLE_CLIENT_ID);
const { ObjectId } = require('mongodb');

const app = express();
const PORT = process.env.PORT || 10000;

const { redisClient, connectToRedis } = require('./redis');
const rateLimit = require('express-rate-limit');
const { RedisStore } = require('rate-limit-redis');

app.use(cors());
app.use(express.json());


let quizLimiter;

// 1. Google Login Route
app.post('/api/auth/google', async (req, res) => {
    try {
        const { token } = req.body;
        const ticket = await googleClient.verifyIdToken({
            idToken: token,
            audience: process.env.GOOGLE_CLIENT_ID,
        });
        
        const payload = ticket.getPayload();
        const db = getDb(); 
        
        let user = await db.collection('users').findOne({ email: payload.email });
        if (!user) {
            user = { 
                email: payload.email, 
                name: payload.name, 
                picture: payload.picture,
                createdAt: new Date()
            };
            await db.collection('users').insertOne(user);
        }
        res.json({ message: "Login successful", user: user });
    } catch (err) {
        res.status(500).json({ error: "Auth failed" });
    }
});

// 2. Submit Quiz Result Route
app.post('/api/quizzes/submit', async (req, res) => {
    try {
        const { quizId, email, score, userName } = req.body;
        const db = getDb();
        const { ObjectId } = require('mongodb');

        // 1. First, remove the existing entry for this specific email
        await db.collection('quizzes').updateOne(
            { _id: new ObjectId(quizId) },
            { $pull: { submissions: { email: email } } }
        );

        // 2. Then, push the new entry
        await db.collection('quizzes').updateOne(
            { _id: new ObjectId(quizId) },
            { $push: { submissions: { email, userName, score, submittedAt: new Date() } } }
        );
        
        res.json({ message: "Score updated successfully!" });
    } catch (error) {
        console.error("Submission Error:", error);
        res.status(500).json({ error: "Failed to save score" });
    }
});

// 3. Get All Quizzes
app.get('/api/quizzes/all', async (req, res) => {
    try {
        const db = getDb();
        const allQuizzes = await db.collection('quizzes').find({}).toArray();
        res.json(allQuizzes);
    } catch (error) {
        console.error("Error in /api/quizzes/all:", error);
        res.status(500).json({ error: "Server failed to fetch quizzes" });
    }
});

// 4. Get Specific Quiz (Includes results AND submissions for Leaderboard)
app.get('/api/quizzes/:id', async (req, res) => {
    try {
        const db = getDb(); 
        const quizId = req.params.id;
        const quiz = await db.collection('quizzes').findOne({ _id: new ObjectId(quizId) });
        
        if (!quiz) return res.status(404).json({ error: "Quiz not found" });
        
        res.json({ 
            quiz_id: quiz._id, 
            status: quiz.status, 
            result: quiz.result || null,
            topic: quiz.topic,
            submissions: quiz.submissions || [] 
        });
    } catch (error) {
        res.status(500).json({ error: "Invalid ID or server error" });
    }
});

// 5. Generate Quiz Route
app.post('/api/quizzes', (req, res, next) => quizLimiter(req, res, next), async (req, res) => {
    try {
        const db = getDb();
        const topic = req.body.topic.toLowerCase().trim();
        const numQuestions = req.body.numQuestions || 10;

        // 1. CHECK CACHE FIRST (O(1) Lookup)
        const cacheKey = `quiz:${topic}:${numQuestions}`;
        const cachedQuizId = await redisClient.get(cacheKey);

        if (cachedQuizId) {
            console.log(`Cache Hit for topic: ${topic}`);
            // MUST have 'return' here to stop function execution!
            return res.json({ 
                message: "Retrieved from cache!", 
                quiz_id: cachedQuizId, 
                status: "completed" 
            });
        }

        // 2. CHECK MONGODB (Fallback)
        const existingQuiz = await db.collection('quizzes').findOne({ topic: topic });
        if (existingQuiz) {
            // Populate cache for the next time
            await redisClient.setEx(cacheKey, 86400, existingQuiz._id.toString());
            return res.json({ message: "Quiz already exists!", quiz_id: existingQuiz._id, status: "completed" });
        }

        // 3. GENERATE NEW QUIZ
        const quizId = new ObjectId();
        
        await db.collection('quizzes').insertOne({
            _id: quizId,
            topic: topic,
            numQuestions: numQuestions,
            status: "pending",
            createdAt: new Date()
        });

        // Send to Kafka for async AI processing
        await sendQuizRequest({ quiz_id: quizId.toString(), topic: topic, num_questions: numQuestions });
        
        // Populate cache so duplicate requests instantly get this ID
        await redisClient.setEx(cacheKey, 86400, quizId.toString());

        res.json({ quiz_id: quizId, status: "pending" });
    } catch (error) {
        console.error("Error creating quiz:", error);
        res.status(500).json({ error: "Failed to generate quiz" });
    }
});

// Start Server
const startServer = async () => {
    try {
        console.log("Booting up connections...");
        
        await connectToServer(); 
        await connectKafkaProducer(); 
        await connectToRedis(); 

        // NOW we initialize the limiter, because Redis is fully awake!
        quizLimiter = rateLimit({
            store: new RedisStore({
                sendCommand: (...args) => redisClient.sendCommand(args),
            }),
            windowMs: 5 * 60 * 1000, // 5 minutes
            max: 5, 
            message: { error: "You are generating quizzes too fast! Please wait 5 minutes." }
        });

        // Start listening ONLY after connections and limiters are established
        app.listen(PORT, () => {
            console.log(`Server is running and fully connected on port ${PORT}!`);
        });
    } catch (error) {
        console.error("Failed to boot server:", error);
    }
};

startServer();