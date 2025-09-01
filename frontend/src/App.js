import React, { useState, useEffect, useRef } from 'react';
import { Send, MessageCircle, Activity, Clock, AlertCircle, Heart, RefreshCw } from 'lucide-react';

const App = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState('');
  const [showDisclaimer, setShowDisclaimer] = useState(true);
  const [connectionStatus, setConnectionStatus] = useState('checking');
  const messagesEndRef = useRef(null);

  // ====== CONFIGURATION - REPLACE WITH YOUR BACKEND URL ======
  const API_BASE_URL = 'http://localhost:5000'; // Replace with your backend URL

  useEffect(() => {
    // Generate unique session ID
    const newSessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    setSessionId(newSessionId);
    
    // Check backend connection
    checkBackendConnection();
    
    // Load initial welcome message
    setMessages([
      {
        id: 1,
        text: "Hello! I'm your medical information assistant. I can help provide general medical information and answer health-related questions. Please remember that I'm not a substitute for professional medical advice, diagnosis, or treatment.",
        sender: 'bot',
        timestamp: new Date()
      }
    ]);
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const checkBackendConnection = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/health`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        }
      });
      
      if (response.ok) {
        setConnectionStatus('connected');
        console.log('Backend connection successful');
      } else {
        setConnectionStatus('error');
        console.log('Backend responded with error');
      }
    } catch (error) {
      setConnectionStatus('error');
      console.error('Backend connection failed:', error);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      id: Date.now(),
      text: inputMessage,
      sender: 'user',
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    const currentMessage = inputMessage;
    setInputMessage('');
    setIsLoading(true);

    try {
      console.log('Sending message to backend:', currentMessage);
      
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: currentMessage,
          session_id: sessionId
        })
      });

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorText = await response.text();
        console.error('Backend error response:', errorText);
        throw new Error(`Server responded with ${response.status}: ${errorText}`);
      }

      const data = await response.json();
      console.log('Received response:', data);

      const botMessage = {
        id: Date.now() + 1,
        text: data.response,
        sender: 'bot',
        timestamp: new Date(),
        sources: data.relevant_sources || 0
      };

      setMessages(prev => [...prev, botMessage]);
      setConnectionStatus('connected');

    } catch (error) {
      console.error('Error sending message:', error);
      setConnectionStatus('error');
      
      const errorMessage = {
        id: Date.now() + 1,
        text: `I'm sorry, I'm having trouble connecting to the medical knowledge server. Error: ${error.message}. Please check that the backend server is running on ${API_BASE_URL} and try again.`,
        sender: 'bot',
        timestamp: new Date(),
        isError: true
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = () => {
    setMessages([
      {
        id: 1,
        text: "Chat cleared. How can I help you with medical information today?",
        sender: 'bot',
        timestamp: new Date()
      }
    ]);
  };

  const retryConnection = () => {
    setConnectionStatus('checking');
    checkBackendConnection();
  };

  const formatTime = (timestamp) => {
    return timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const handleSuggestionClick = (suggestion) => {
    setInputMessage(suggestion);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Medical Disclaimer Modal */}
      {showDisclaimer && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center mb-4">
              <AlertCircle className="w-6 h-6 text-red-500 mr-2" />
              <h3 className="text-lg font-semibold text-gray-800">Medical Disclaimer</h3>
            </div>
            <div className="text-gray-600 mb-4 text-sm space-y-2">
              <p>This chatbot provides general medical information for educational purposes only.</p>
              <p className="font-medium">This is NOT a substitute for professional medical advice, diagnosis, or treatment.</p>
              <p>Always consult qualified healthcare professionals for medical concerns.</p>
              <p className="text-red-600 font-medium">For emergencies, call your local emergency number immediately.</p>
            </div>
            <button
              onClick={() => setShowDisclaimer(false)}
              className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors"
            >
              I Understand
            </button>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="bg-blue-600 p-2 rounded-lg">
                <Heart className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-800">Medical Assistant</h1>
                <div className="flex items-center space-x-2">
                  <p className="text-sm text-gray-500">AI-Powered Medical Information</p>
                  <div className={`w-2 h-2 rounded-full ${
                    connectionStatus === 'connected' ? 'bg-green-500' :
                    connectionStatus === 'checking' ? 'bg-yellow-500' : 'bg-red-500'
                  }`}></div>
                  <span className="text-xs text-gray-400">
                    {connectionStatus === 'connected' ? 'Connected' :
                     connectionStatus === 'checking' ? 'Connecting...' : 'Disconnected'}
                  </span>
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              {connectionStatus === 'error' && (
                <button
                  onClick={retryConnection}
                  className="px-3 py-1 text-sm bg-red-100 text-red-600 rounded-lg hover:bg-red-200 transition-colors flex items-center space-x-1"
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>Retry</span>
                </button>
              )}
              <button
                onClick={clearChat}
                className="px-4 py-2 text-sm bg-gray-100 text-gray-600 rounded-lg hover:bg-gray-200 transition-colors"
              >
                Clear Chat
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Connection Error Banner */}
      {connectionStatus === 'error' && (
        <div className="max-w-4xl mx-auto px-4 py-2">
          <div className="bg-red-50 border border-red-200 rounded-lg p-3">
            <div className="flex items-center">
              <AlertCircle className="w-4 h-4 text-red-500 mr-2" />
              <p className="text-sm text-red-700">
                Unable to connect to backend server. Please ensure the Flask server is running on {API_BASE_URL}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Chat Container */}
      <div className="max-w-4xl mx-auto p-4 h-screen flex flex-col">
        {/* Messages Area */}
        <div className="flex-1 bg-white rounded-xl shadow-lg mb-4 overflow-hidden flex flex-col">
          <div className="flex-1 p-4 overflow-y-auto space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-xs lg:max-w-2xl px-4 py-3 rounded-xl ${
                    message.sender === 'user'
                      ? 'bg-blue-600 text-white'
                      : message.isError
                      ? 'bg-red-50 text-red-800 border border-red-200'
                      : 'bg-gray-100 text-gray-800'
                  }`}
                >
                  <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.text}</p>
                  <div className="flex items-center justify-between mt-2">
                    <span className="text-xs opacity-70">
                      {formatTime(message.timestamp)}
                    </span>
                    {message.sources > 0 && (
                      <span className="text-xs bg-blue-500 text-white px-2 py-1 rounded-full">
                        {message.sources} medical sources
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
            
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 text-gray-800 px-4 py-3 rounded-xl max-w-xs">
                  <div className="flex items-center space-x-2">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                    <span className="text-sm">Analyzing medical information...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input Area */}
        <div className="bg-white rounded-xl shadow-lg p-4">
          <div className="flex space-x-3">
            <textarea
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask me about medical conditions, symptoms, treatments, or general health information..."
              className="flex-1 p-3 border border-gray-300 rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              rows="2"
              disabled={isLoading || connectionStatus === 'error'}
            />
            <button
              onClick={sendMessage}
              disabled={isLoading || !inputMessage.trim() || connectionStatus === 'error'}
              className="bg-blue-600 text-white p-3 rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors flex items-center justify-center"
            >
              <Send className="w-5 h-5" />
            </button>
          </div>
          
          {/* Quick Suggestions */}
          <div className="mt-3">
            <p className="text-xs text-gray-500 mb-2">Try asking about:</p>
            <div className="flex flex-wrap gap-2">
              {[
                'What is diabetes and its symptoms?',
                'How to manage high blood pressure?',
                'Signs of depression',
                'COVID-19 prevention tips',
                'What causes headaches?',
                'Asthma treatment options',
                'Heart attack warning signs',
                'Thyroid disorder symptoms'
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => handleSuggestionClick(suggestion)}
                  className="px-3 py-1 text-xs bg-gray-100 text-gray-600 rounded-full hover:bg-blue-100 hover:text-blue-700 transition-colors disabled:opacity-50"
                  disabled={isLoading || connectionStatus === 'error'}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="text-center mt-4">
          <p className="text-xs text-gray-500">
            ⚕️ Always consult healthcare professionals for medical advice • Not for emergency use • For emergencies call 911
          </p>
          {connectionStatus === 'connected' && (
            <p className="text-xs text-green-600 mt-1">
              ✅ Connected to medical knowledge base
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

export default App;