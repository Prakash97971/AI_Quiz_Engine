const { Kafka } = require('kafkajs');
require('dotenv').config();

const kafka = new Kafka({
  clientId: 'quiz-api-gateway',
  brokers: [process.env.KAFKA_BROKER],
  ssl: {
    rejectUnauthorized: false 
  }, 
  sasl: {
    mechanism: 'scram-sha-256',
    username: process.env.KAFKA_USERNAME,
    password: process.env.KAFKA_PASSWORD,
  },
});

const producer = kafka.producer({ createPartitioner: require('kafkajs').Partitioners.LegacyPartitioner });

const connectKafkaProducer = async () => {
    try {
        await producer.connect();
        console.log("Successfully connected to Aiven Kafka via SASL!");
    } catch (error) {
        console.error("Kafka connection error:", error);
    }
};

// 1. Destructure the exact object properties you are passing from index.js
const sendQuizRequest = async ({ quiz_id, topic, num_questions }) => {
    try {
        await producer.send({
            topic: 'generation_requests',
            messages: [{ 
                // 2. Pass all properties into the JSON payload
                value: JSON.stringify({ 
                    quiz_id: quiz_id, 
                    topic: topic,
                    num_questions: num_questions 
                }) 
            }],
        });
        // 3. Log the clean string
        console.log(`Message pushed to Kafka for quiz: ${quiz_id}`);
    } catch (error) {
        console.error(`Failed to push message to Kafka for quiz ${quiz_id}:`, error);
    }
};
module.exports = { connectKafkaProducer, sendQuizRequest };