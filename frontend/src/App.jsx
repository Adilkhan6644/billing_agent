import React, { useState } from "react";
import axios from "axios";
import { 
  LiveKitRoom, 
  RoomAudioRenderer, 
  StartAudio,
  AudioConference 
} from "@livekit/components-react";
import "@livekit/components-styles";
function App() {
  const [connected, setConnected] = useState(false);
  const [token, setToken] = useState("");
  const [serverUrl, setServerUrl] = useState("");
  
  const API_ENDPOINT = "http://localhost:8080/tokens";
  const joinRoom = async () => {
    try {
      console.log("Creating new token...");
      // Create a new token for this session
      const res = await axios.post("http://localhost:8080/create-token");
      console.log("Token creation response:", res.data);
      
      if (res.data && res.data.token) {
        const tokenData = res.data;
        console.log("New token data:", tokenData);
        setToken(tokenData.token);
        
        // Use worker_url if available and not empty, otherwise use default LiveKit server URL
        const liveKitServerUrl = tokenData.worker_url && tokenData.worker_url.trim() !== "" 
          ? tokenData.worker_url 
          : "wss://demo-nlcdm8dr.livekit.cloud";
        
        setServerUrl(liveKitServerUrl);
        setConnected(true);
        
        console.log("Connected with agent:", tokenData.agent_name);
        console.log("Room name:", tokenData.room_name);
        console.log("Token ID:", tokenData.id);
        console.log("Using server URL:", liveKitServerUrl);
      } else {
        console.log("No token in response:", res.data);
        alert("Failed to create new token!");
      }
    } catch (error) {
      console.error("Detailed error:", error);
      console.error("Error status:", error.response?.status);
      console.error("Error message:", error.response?.data);
      console.error("Error config:", error.config);
      
      let errorMessage = "there is a problem in creating token!";
      if (error.code === 'ECONNREFUSED') {
        errorMessage = "Backend server is not running! Please start your Python app.py";
      } else if (error.response?.status === 404) {
        errorMessage = "API endpoint not found! Check if backend is running on port 8080";
      } else if (error.response?.status === 500) {
        errorMessage = "Database error! Check your database connection in backend";
      }
      
      alert(errorMessage);
    }
  };
  return (
    <div className="h-screen flex items-center justify-center bg-gray-100">
      {!connected ? (
        <div className="bg-white shadow-lg rounded-2xl p-6 w-96">
          <h2 className="text-xl font-bold mb-4 text-center">Dental AI Agent</h2>
          <p className="text-gray-600 text-sm mb-4 text-center">
            Connect to your AI dental assistant for consultation
          </p>
          <button
            onClick={joinRoom}
            className="w-full bg-blue-600 text-white p-3 rounded-lg hover:bg-blue-700 font-semibold transition-colors"
          >
            🦷 Connect to Dental Agent
          </button>
        </div>
      ) : (
        <LiveKitRoom
          token={token}
          serverUrl={serverUrl}
          connect={true}
          style={{ height: "100vh" }}
        >
          <div className="flex flex-col items-center justify-center h-full bg-gradient-to-b from-blue-50 to-white">
            <div className="bg-white rounded-xl shadow-lg p-8 m-4 max-w-md">
              <h1 className="text-2xl font-bold text-center mb-4 text-gray-800">
                🦷 Connected to Dental AI
              </h1>
              <p className="text-center text-gray-600 mb-4">
                Your AI dental assistant is ready to help you with your dental concerns.
              </p>
              <p className="text-center text-sm text-gray-500 mb-6">
                The AI will greet you automatically. Speak clearly into your microphone to ask questions.
              </p>
              <div className="text-center mb-4">
                <div className="inline-block bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-medium">
                  ● Live Connection Active
                </div>
              </div>
              <div className="text-center">
                <StartAudio 
                  label="Enable Audio"
                  className="bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg"
                />
              </div>
            </div>
          </div>
          
          {/* Audio renderer for playing agent's voice */}
          <RoomAudioRenderer />
          
          {/* Audio conference component */}
          <AudioConference />
        </LiveKitRoom>
      )}
    </div>
  );
}
export default App;