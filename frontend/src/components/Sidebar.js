import React from 'react';
import { Plus, MessageSquare, Trash2, X } from 'lucide-react';
import { ShurikenIcon } from './ShurikenLogo';
import { Button } from '../components/ui/button';
import { ScrollArea } from '../components/ui/scroll-area';

export const Sidebar = ({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  isOpen,
  onClose,
}) => {
  return (
    <>
      {isOpen && (
        <div
          data-testid="sidebar-overlay"
          className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40 md:hidden"
          onClick={onClose}
        />
      )}

      <aside
        data-testid="sidebar"
        className={`
          fixed md:relative z-50 md:z-auto
          w-60 h-full bg-[#0a1120] border-r border-slate-800/50
          flex flex-col transition-transform duration-200
          ${isOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'}
        `}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-3 py-3">
          <div className="flex items-center gap-2">
            <ShurikenIcon size={18} />
            <span className="text-sm font-semibold text-slate-200 font-['Outfit']">
              Shuriken
            </span>
          </div>
          <Button
            data-testid="sidebar-close-btn"
            variant="ghost"
            size="icon"
            className="md:hidden h-7 w-7 text-slate-500 hover:text-white"
            onClick={onClose}
          >
            <X size={15} />
          </Button>
        </div>

        {/* New Chat */}
        <div className="px-2 pb-2">
          <button
            data-testid="new-chat-btn"
            onClick={onNewChat}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-blue-600/10 border border-blue-500/20 text-blue-400 hover:bg-blue-600/20 text-sm font-medium transition-all"
          >
            <Plus size={15} />
            New Chat
          </button>
        </div>

        {/* Sessions */}
        <ScrollArea className="flex-1 px-2">
          <div className="space-y-0.5 py-1">
            {sessions.map((session) => (
              <div
                key={session.id}
                data-testid={`session-item-${session.id}`}
                className={`
                  group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer text-[13px] transition-all duration-100
                  ${session.id === currentSessionId
                    ? 'bg-slate-800/60 text-slate-100'
                    : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800/30'
                  }
                `}
                onClick={() => onSelectSession(session.id)}
              >
                <MessageSquare size={13} className="shrink-0 opacity-40" />
                <span className="truncate flex-1">{session.title}</span>
                <button
                  data-testid={`delete-session-${session.id}`}
                  className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:text-red-400 transition-all"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteSession(session.id);
                  }}
                >
                  <Trash2 size={11} />
                </button>
              </div>
            ))}
          </div>
        </ScrollArea>

        <div className="px-3 py-2 border-t border-slate-800/30">
          <p className="text-[9px] text-slate-700 text-center font-mono tracking-wider uppercase">
            Blade Beta
          </p>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
