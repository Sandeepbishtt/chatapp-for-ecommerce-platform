import axios from "axios";

// Base API instance
const api = axios.create({
  baseURL: "http://localhost:8000", // backend FastAPI server
  timeout: 30000, // 30 second timeout
});

// Send a chat message
export async function sendMessage(message) {
  try {
    const response = await api.post("/chat", { message });
    return response.data;
  } catch (error) {
    console.error("Error sending message:", error);
    
    // Enhanced error handling
    if (error.code === 'ECONNABORTED') {
      throw new Error('Request timeout');
    } else if (error.response) {
      // Server responded with error status
      throw new Error(`Server error: ${error.response.status} - ${error.response.data?.detail || 'Unknown error'}`);
    } else if (error.request) {
      // Request was made but no response received
      throw new Error('No response from server. Please check if the backend is running.');
    } else {
      // Something else happened
      throw new Error(`Request failed: ${error.message}`);
    }
  }
}
