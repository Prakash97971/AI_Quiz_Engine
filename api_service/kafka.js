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

const sendQuizRequest = async (quizId, topic) => {
    await producer.send({
        topic: 'generation_requests',
        messages: [{ value: JSON.stringify({ quiz_id: quizId, topic: topic }) }],
    });
    console.log(`Message pushed to Kafka for quiz: ${quizId}`);
};

module.exports = { connectKafkaProducer, sendQuizRequest };