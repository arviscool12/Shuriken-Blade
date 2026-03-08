import React, { useState, useRef, useEffect, useCallback } from 'react';
import { ArrowUp, Menu, Calculator, Search } from 'lucide-react';
import { ShurikenLogo } from './ShurikenLogo';
import { MessageBubble, LoadingBubble } from './MessageBubble';
import { Button } from '../components/ui/button';
import { ScrollArea } from '../components/ui/scroll-area';

const SUGGESTIONS = [
  { icon: Search, text: "What is quantum computing?" },
  { icon: Calculator, text: "Solve x^2 - 5x + 6 = 0" },
  { icon: Search, text: "Who invented the internet?" },
  { icon: Calculator, text: "Find the y-intercept of y = 3x + 7" },
];

const EmptyState = ({ onSuggestionClick }) => (
  <div className="flex flex-col items-center justify-center h-full px-4 animate-fade-in-up">
    <ShurikenLogo size={56} className="mb-5" />
    <h1
      data-testid="welcome-title"
      className="text-3xl md:text-4xl font-bold text-slate-50 font-['Outfit'] tracking-tight"
    >
      Shuriken
    </h1>
    <p className="text-xs text-slate-500 font-mono mt-1 mb-10 tracking-widest uppercase">Blade Beta</p>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-md">
      {SUGGESTIONS.map((s, i) => (
        <button
          key={i}
          data-testid={`suggestion-${i}`}
          onClick={() => onSuggestionClick(s.text)}
          className="flex items-center gap-2 px-3.5 py-3 rounded-xl bg-slate-900/40 border border-slate-800/60 hover:border-slate-600 text-left text-[13px] text-slate-400 hover:text-slate-200 transition-all duration-150"
        >
          <s.icon size={13} className="text-blue-500/70 shrink-0" />
          <span className="truncate">{s.text}</span>
        </button>
      ))}
    </div>
  </div>
);

export const ChatInterface = ({
  messages,
  isLoading,
  onSendMessage,
  onToggleSidebar,
}) => {
  const [input, setInput] = useState('');
  const scrollRef = useRef(null);
  const textareaRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
    }
  }, [input]);

  const handleSend = useCallback(() => {
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;
    onSendMessage(trimmed);
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  }, [input, isLoading, onSendMessage]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSuggestion = (text) => {
    onSendMessage(text);
  };

  const hasMessages = messages.length > 0;

  return (
    <div className="flex-1 flex flex-col relative bg-[#020617] h-full">
      {/* Minimal top bar — mobile only */}
      <div className="flex items-center px-4 py-2.5 md:hidden">
        <Button
          data-testid="toggle-sidebar-btn"
          variant="ghost"
          size="icon"
          className="h-8 w-8 text-slate-400 hover:text-white hover:bg-slate-800"
          onClick={onToggleSidebar}
        >
          <Menu size={18} />
        </Button>
      </div>

      {/* Messages */}
      {hasMessages ? (
        <ScrollArea className="flex-1" ref={scrollRef}>
          <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8 space-y-7">
            {messages.map((msg, i) => (
              <MessageBubble key={msg.id || i} message={msg} index={i} />
            ))}
            {isLoading && <LoadingBubble />}
            <div ref={messagesEndRef} />
          </div>
        </ScrollArea>
      ) : (
        <div className="flex-1 flex items-center justify-center">
          <EmptyState onSuggestionClick={handleSuggestion} />
        </div>
      )}

      {/* Input */}
      <div className="bg-gradient-to-t from-[#020617] via-[#020617] to-transparent pt-6 pb-4 px-4">
        <div className="max-w-2xl mx-auto">
          <div
            data-testid="chat-input-container"
            className="input-glow flex items-end gap-2 bg-slate-900/60 backdrop-blur-sm border border-slate-700/60 rounded-2xl px-4 py-2.5 transition-all"
          >
            <textarea
              ref={textareaRef}
              data-testid="search-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything..."
              rows={1}
              className="auto-textarea flex-1 bg-transparent text-slate-200 placeholder:text-slate-500 text-sm outline-none py-1 leading-relaxed"
            />
            <button
              data-testid="send-button"
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              className="shrink-0 h-8 w-8 flex items-center justify-center bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 disabled:text-slate-500 text-white rounded-xl transition-all duration-150"
            >
              <ArrowUp size={16} strokeWidth={2.5} />
            </button>
          </div>
          <p className="text-[10px] text-slate-600 text-center mt-2.5 font-mono tracking-wide">
            Powered by DuckDuckGo search + SymPy math engine
          </p>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
