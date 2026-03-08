import React, { useState } from 'react';
import { ExternalLink, ChevronDown, ChevronUp, Copy, Check } from 'lucide-react';
import { ShurikenIcon } from './ShurikenLogo';

function renderMarkdown(text) {
  if (!text) return null;
  const lines = text.split('\n');
  const elements = [];
  let listItems = [];

  const processInline = (str, key) => {
    const parts = str.split(/\*\*(.*?)\*\*/g);
    return parts.map((part, i) =>
      i % 2 === 1
        ? <strong key={`${key}-b-${i}`} className="text-slate-100 font-semibold">{part}</strong>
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
  };

  lines.forEach((line, idx) => {
    const trimmed = line.trim();
    if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
      listItems.push(trimmed.slice(2));
    } else {
      flushList();
      if (trimmed === '') {
        elements.push(<div key={`sp-${idx}`} className="h-2" />);
      } else {
        elements.push(
          <p key={`p-${idx}`} className="my-1 leading-relaxed">{processInline(trimmed, `p-${idx}`)}</p>
        );
      }
    }
  });
  flushList();
  return elements;
}

const MathSteps = ({ steps }) => {
  const [expanded, setExpanded] = useState(true);
  return (
    <div className="mt-4">
      <button
        data-testid="math-steps-toggle"
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1.5 text-xs text-blue-400/80 hover:text-blue-300 transition-colors mb-2"
      >
        {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        {expanded ? 'Hide' : 'Show'} solution steps
      </button>
      {expanded && (
        <div className="space-y-2 animate-fade-in-up">
          {steps.map((s, i) => (
            <div key={i} data-testid={`math-step-${i}`} className="math-step">
              <div className="text-[11px] text-blue-400/70 font-medium tracking-wide uppercase">{s.step}</div>
              <div className="text-sm font-mono text-slate-200 mt-0.5">{s.detail}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const SourceCards = ({ sources }) => {
  const [expanded, setExpanded] = useState(true);
  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-4">
      <button
        data-testid="sources-toggle"
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-400 transition-colors mb-2"
      >
        {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        {sources.length} source{sources.length !== 1 ? 's' : ''}
      </button>
      {expanded && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5 animate-fade-in-up">
          {sources.map((src, i) => (
            <a
              key={i}
              data-testid={`citation-link-${i}`}
              href={src.url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex flex-col gap-1 p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/30 hover:border-slate-600/50 hover:bg-slate-800/60 transition-all group"
            >
              <div className="flex items-center gap-1.5">
                <span className="w-4 h-4 rounded flex items-center justify-center bg-blue-500/10 text-blue-400 text-[9px] font-bold shrink-0">
                  {i + 1}
                </span>
                <span className="text-[11px] text-slate-300 group-hover:text-blue-400 transition-colors truncate font-medium">
                  {src.title}
                </span>
              </div>
              <span className="text-[10px] text-slate-600 truncate pl-5.5">
                {(src.url || '').replace(/https?:\/\/(www\.)?/, '').split('/')[0]}
              </span>
            </a>
          ))}
        </div>
      )}
    </div>
  );
};

export const MessageBubble = ({ message, index }) => {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleCopy = async () => {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(message.content);
      } else {
        const textarea = document.createElement('textarea');
        textarea.value = message.content;
        textarea.style.position = 'fixed';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Silently fail if copy not supported
    }
  };

  if (isUser) {
    return (
      <div
        data-testid={`chat-message-${index}`}
        className="msg-enter flex justify-end"
        style={{ animationDelay: `${index * 30}ms` }}
      >
        <div className="max-w-[75%] bg-blue-600/12 border border-blue-500/10 rounded-2xl rounded-br-sm px-4 py-2.5 text-[14px] text-slate-200 leading-relaxed">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div
      data-testid={`chat-message-${index}`}
      className="msg-enter"
      style={{ animationDelay: `${index * 30}ms` }}
    >
      {/* Shuriken header */}
      <div className="flex items-center gap-2 mb-2">
        <div className="w-5 h-5 rounded-full overflow-hidden ring-1 ring-slate-700/40">
          <ShurikenIcon size={20} />
        </div>
        <span className="text-[11px] text-slate-500 font-medium tracking-wide">Shuriken</span>
      </div>

      {/* Answer content */}
      <div className="pl-7 text-[14px] text-slate-300 leading-[1.7]">
        <div className="prose-shuriken">
          {renderMarkdown(message.content)}
        </div>

        {/* Math steps */}
        {message.math_steps && message.math_steps.length > 0 && (
          <MathSteps steps={message.math_steps} />
        )}

        {/* Math answer highlight */}
        {message.type === 'math' && message.content && (
          <div className="mt-4 py-3 px-4 bg-blue-500/[0.06] border border-blue-500/10 rounded-xl">
            <div className="text-[10px] uppercase tracking-widest text-slate-500 mb-1">Result</div>
            <div className="text-lg font-mono font-semibold text-blue-400">
              {message.content}
            </div>
          </div>
        )}

        {/* Source cards */}
        {message.sources && <SourceCards sources={message.sources} />}

        {/* Copy action */}
        <div className="mt-2 opacity-0 hover:opacity-100 transition-opacity duration-200 inline-block">
          <button
            data-testid={`copy-message-${index}`}
            onClick={handleCopy}
            className="flex items-center gap-1 px-2 py-1 rounded-md text-[11px] text-slate-500 hover:text-slate-300 hover:bg-slate-800/50 transition-colors"
          >
            {copied ? <><Check size={11} className="text-emerald-400" /> Copied</> : <><Copy size={11} /> Copy</>}
          </button>
        </div>
      </div>
    </div>
  );
};

export const LoadingBubble = () => (
  <div data-testid="loading-bubble" className="msg-enter">
    <div className="flex items-center gap-2 mb-2">
      <div className="w-5 h-5 rounded-full overflow-hidden ring-1 ring-slate-700/40">
        <ShurikenIcon size={20} className="animate-spin-slow" />
      </div>
      <span className="text-[11px] text-slate-500 font-medium tracking-wide">Shuriken</span>
    </div>
    <div className="pl-7">
      <div className="flex items-center gap-1.5">
        <div className="w-1.5 h-1.5 rounded-full bg-blue-500/60 animate-pulse" />
        <div className="w-1.5 h-1.5 rounded-full bg-blue-500/40 animate-pulse" style={{ animationDelay: '200ms' }} />
        <div className="w-1.5 h-1.5 rounded-full bg-blue-500/20 animate-pulse" style={{ animationDelay: '400ms' }} />
        <span className="text-xs text-slate-600 ml-1">Searching & analyzing...</span>
      </div>
    </div>
  </div>
);

export default MessageBubble;
