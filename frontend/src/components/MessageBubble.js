import React, { useState } from 'react';
import { ExternalLink, ChevronDown, ChevronUp, Copy, Check } from 'lucide-react';
import { ShurikenIcon } from './ShurikenLogo';

// Simple markdown-like rendering
function renderMarkdown(text) {
  if (!text) return null;

  const lines = text.split('\n');
  const elements = [];
  let inList = false;
  let listItems = [];

  const processInline = (str, key) => {
    // Bold
    const parts = str.split(/\*\*(.*?)\*\*/g);
    return parts.map((part, i) =>
      i % 2 === 1
        ? <strong key={`${key}-b-${i}`} className="text-slate-200 font-semibold">{part}</strong>
        : <span key={`${key}-s-${i}`}>{part}</span>
    );
  };

  const flushList = () => {
    if (listItems.length > 0) {
      elements.push(
        <ul key={`ul-${elements.length}`} className="list-disc pl-5 my-2 space-y-1">
          {listItems.map((item, i) => (
            <li key={i} className="text-slate-300">{processInline(item, `li-${i}`)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
    inList = false;
  };

  lines.forEach((line, idx) => {
    const trimmed = line.trim();

    if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
      inList = true;
      listItems.push(trimmed.slice(2));
    } else {
      if (inList) flushList();
      if (trimmed === '') {
        elements.push(<br key={`br-${idx}`} />);
      } else {
        elements.push(
          <p key={`p-${idx}`} className="my-1">{processInline(trimmed, `p-${idx}`)}</p>
        );
      }
    }
  });

  if (inList) flushList();
  return elements;
}

// Math steps component
const MathSteps = ({ steps }) => {
  const [expanded, setExpanded] = useState(true);

  return (
    <div className="mt-3">
      <button
        data-testid="math-steps-toggle"
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1.5 text-xs text-blue-400 hover:text-blue-300 transition-colors mb-2"
      >
        {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        {expanded ? 'Hide' : 'Show'} step-by-step solution
      </button>
      {expanded && (
        <div className="space-y-1.5 animate-fade-in-up">
          {steps.map((s, i) => (
            <div key={i} data-testid={`math-step-${i}`} className="math-step">
              <div className="text-xs text-blue-400 font-medium mb-0.5">{s.step}</div>
              <div className="text-sm font-mono text-slate-200">{s.detail}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// Sources component
const Sources = ({ sources }) => {
  const [expanded, setExpanded] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3 pt-3 border-t border-slate-800/50">
      <button
        data-testid="sources-toggle"
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-400 transition-colors"
      >
        {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        {sources.length} source{sources.length !== 1 ? 's' : ''}
      </button>
      {expanded && (
        <div className="mt-2 space-y-1.5 animate-fade-in-up">
          {sources.map((src, i) => (
            <a
              key={i}
              data-testid={`citation-link-${i}`}
              href={src.url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-start gap-2 p-2 rounded-sm bg-slate-900/60 hover:bg-slate-800/60 transition-colors group"
            >
              <span className="citation-num shrink-0 mt-0.5">{i + 1}</span>
              <div className="flex-1 min-w-0">
                <div className="text-xs text-slate-300 group-hover:text-blue-400 transition-colors truncate">
                  {src.title}
                </div>
                <div className="text-[10px] text-slate-600 truncate">{src.url}</div>
              </div>
              <ExternalLink size={12} className="text-slate-600 group-hover:text-blue-400 shrink-0 mt-0.5" />
            </a>
          ))}
        </div>
      )}
    </div>
  );
};

// Main MessageBubble
export const MessageBubble = ({ message, index }) => {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (isUser) {
    return (
      <div
        data-testid={`chat-message-${index}`}
        className="msg-enter flex justify-end"
        style={{ animationDelay: `${index * 40}ms` }}
      >
        <div className="max-w-[75%] bg-blue-600/15 border border-blue-500/15 rounded-2xl rounded-br-sm px-4 py-2.5 text-sm text-slate-200 leading-relaxed">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div
      data-testid={`chat-message-${index}`}
      className="msg-enter flex gap-3"
      style={{ animationDelay: `${index * 40}ms` }}
    >
      <div className="shrink-0 w-6 h-6 rounded-full overflow-hidden mt-1 ring-1 ring-slate-700/50">
        <ShurikenIcon size={24} />
      </div>
      <div className="flex-1 min-w-0 max-w-[90%]">
        <div className="text-sm text-slate-300 leading-relaxed">
          <div className="prose-shuriken">
            {renderMarkdown(message.content)}
          </div>

          {message.math_steps && message.math_steps.length > 0 && (
            <MathSteps steps={message.math_steps} />
          )}

          {message.type === 'math' && message.content && (
            <div className="mt-4 py-2.5 px-3 bg-blue-500/8 border border-blue-500/15 rounded-lg">
              <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Result</div>
              <div className="text-lg font-mono font-medium text-blue-400">
                {message.content}
              </div>
            </div>
          )}

          {message.sources && <Sources sources={message.sources} />}
        </div>

        <div className="flex items-center gap-1 mt-2 opacity-0 hover:opacity-100 transition-opacity">
          <button
            data-testid={`copy-message-${index}`}
            onClick={handleCopy}
            className="p-1 rounded text-slate-600 hover:text-slate-400 transition-colors"
          >
            {copied ? <Check size={12} className="text-emerald-500" /> : <Copy size={12} />}
          </button>
        </div>
      </div>
    </div>
  );
};

// Loading bubble
export const LoadingBubble = () => (
  <div data-testid="loading-bubble" className="flex gap-3 msg-enter">
    <div className="shrink-0 w-6 h-6 rounded-full overflow-hidden mt-1 ring-1 ring-slate-700/50">
      <ShurikenIcon size={24} className="animate-spin-slow" />
    </div>
    <div className="pt-1.5">
      <div className="thinking-dots text-slate-500 text-sm">
        <span>Thinking</span>
        <span className="mx-0.5">.</span>
        <span>.</span>
        <span>.</span>
      </div>
    </div>
  </div>
);

export default MessageBubble;
