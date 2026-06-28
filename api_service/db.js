const { MongoClient } = require('mongodb');
require('dotenv').config();

const client = new MongoClient(process.env.MONGODB_URI);

let dbConnection;

module.exports = {
  connectToServer: async function () {
    try {
      await client.connect();
      dbConnection = client.db('quiz_engine');
      console.log("Successfully connected to MongoDB Atlas!");
    } catch (err) {
      console.error("MongoDB connection error:", err);
      process.exit(1); 
    }
  },

  getDb: function () {
    return dbConnection;
  }
};