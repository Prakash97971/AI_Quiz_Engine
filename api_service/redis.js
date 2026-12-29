const { createClient } = require('redis');

const redisClient = createClient({
    url: process.env.REDIS_URL,
    // This forces an application-level PING every 30 seconds to keep the hotspot socket alive
    pingInterval: 30000, 
    socket: {
        keepAlive: 5000, // OS-level keep-alive
        reconnectStrategy: (retries) => {
            // Smooth exponential backoff for reconnections
            return Math.min(retries * 50, 2000); 
        }
    }
});

redisClient.on('error', (err) => {
    // Catch the specific hotspot disconnect error and log a clean, single line
    if (err.name === 'SocketClosedUnexpectedlyError' || err.message.includes('Socket closed unexpectedly')) {
        console.log('Redis connection flickered. Auto-reconnecting in the background...');
    } else {
        // Only log full red errors for actual catastrophic failures
        console.error('Redis Critical Error:', err);
    }
});

const connectToRedis = async () => {
    await redisClient.connect();
    console.log("Successfully connected to Redis (Valkey)!");
};

module.exports = { redisClient, connectToRedis };