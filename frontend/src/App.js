import React, { useState, useEffect, useCallback } from 'react';
import '@/App.css';
import axios from 'axios';
import { Sidebar } from '@/components/Sidebar';
import { ChatInterface } from '@/components/ChatInterface';
import { Toaster } from '@/components/ui/sonner';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Fetch sessions on mount
  useEffect(() => {
    fetchSessions();
  }, []);

  const fetchSessions = async () => {
    try {
      const res = await axios.get(`${API}/sessions`);
      const data = res.data;
      setSessions(data);
      if (data.length > 0 && !currentSessionId) {
        setCurrentSessionId(data[0].id);
        loadMessages(data[0].id);
      } else if (data.length === 0) {
        createNewSession();
      }
    } catch (e) {
      console.error('Failed to fetch sessions', e);
    }
  };

  const loadMessages = async (sessionId) => {
    try {
      const res = await axios.get(`${API}/sessions/${sessionId}`);
      setMessages(res.data.messages || []);
    } catch (e) {
      console.error('Failed to load messages', e);
      setMessages([]);
    }
  };

  const createNewSession = async () => {
    try {
      const res = await axios.post(`${API}/sessions`, { title: 'New Chat' });
      const newSession = res.data;
      setSessions((prev) => [newSession, ...prev]);
      setCurrentSessionId(newSession.id);
      setMessages([]);
      setSidebarOpen(false);
    } catch (e) {
      console.error('Failed to create session', e);
      toast.error('Failed to create new chat');
    }
  };

  const selectSession = useCallback((sessionId) => {
    setCurrentSessionId(sessionId);
    loadMessages(sessionId);
    setSidebarOpen(false);
  }, []);

  const deleteSession = async (sessionId) => {
    try {
      await axios.delete(`${API}/sessions/${sessionId}`);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (sessionId === currentSessionId) {
        const remaining = sessions.filter((s) => s.id !== sessionId);
        if (remaining.length > 0) {
          setCurrentSessionId(remaining[0].id);
          loadMessages(remaining[0].id);
        } else {
          createNewSession();
        }
      }
    } catch (e) {
      console.error('Failed to delete session', e);
      toast.error('Failed to delete chat');
    }
  };

  const sendMessage = async (text) => {
    if (!currentSessionId || !text.trim() || isLoading) return;

    // Optimistically add user message
    const userMsg = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content: text,
      type: 'text',
      sources: [],
      math_steps: [],
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);

    try {
      const res = await axios.post(`${API}/chat`, {
        session_id: currentSessionId,
        message: text,
      });

      const data = res.data;
      const assistantMsg = {
        id: `resp-${Date.now()}`,
        role: 'assistant',
        content: data.answer,
        type: data.type,
        sources: data.sources || [],
        math_steps: data.math_steps || [],
        thinking: data.thinking || '',
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);

      // Refresh sessions to update title
      fetchSessions();
    } catch (e) {
      console.error('Chat error', e);
      const errorMsg = {
        id: `err-${Date.now()}`,
        role: 'assistant',
        content: 'Something went wrong. Please try again.',
        type: 'error',
        sources: [],
        math_steps: [],
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
      toast.error('Failed to get response');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="h-screen w-full flex overflow-hidden bg-[#020617] text-slate-50">
      <Sidebar
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSelectSession={selectSession}
        onNewChat={createNewSession}
        onDeleteSession={deleteSession}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />
      <ChatInterface
        messages={messages}
        isLoading={isLoading}
        onSendMessage={sendMessage}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
      />
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#0f172a',
            border: '1px solid #1e293b',
            color: '#f8fafc',
          },
        }}
      />
    </div>
  );
}

export default App;
