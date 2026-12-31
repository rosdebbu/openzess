import { useState, useRef, useEffect, useMemo } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { Radio, Hash, Volume2, Shield, Bell, Send, User, Bot, Loader2, Play, Square, MessageSquare, type LucideIcon } from 'lucide-react';
import { useVirtualizer } from '@tanstack/react-virtual';
import { useToast } from '../contexts/ToastContext';
import { prepare, layout } from '@chenglou/pretext';

interface Channel {
  id: string;
  name: string;
  icon: LucideIcon;
  unread: number;
  desc: string;
}

// Real agent-activity messages loaded live from the backend (/api/activity).
// No mock data: the feed shows what your agent actually did, and channels
// stay honestly empty when there is no activity yet.
interface ActivityMessage {
  id: string;
  sender: string;
  role: string;
  align?: 'left' | 'right';
  text: string;
  time: string;
}

export default function Channels() {
  const { showToast } = useToast();
  const [activeChannel, setActiveChannel] = useState('telegram');
  const [inputVal, setInputVal] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);
  
  // Telegram State
  const [telegramToken, setTelegramToken] = useState(localStorage.getItem('openzess_telegram_token') || '');
  const [isTelegramRunning, setIsTelegramRunning] = useState(false);
  const [isToggling, setIsToggling] = useState(false);
  
  // Discord State
  const [discordToken, setDiscordToken] = useState(localStorage.getItem('openzess_discord_token') || '');
  const [isDiscordRunning, setIsDiscordRunning] = useState(false);
  const [containerWidth, setContainerWidth] = useState(600); // fallback width

  // Real Activity Feed State
  const [feedMessages, setFeedMessages] = useState<ActivityMessage[]>([]);
  const [errorCount, setErrorCount] = useState(0);

  useEffect(() => {
    if (!scrollRef.current) return;
    const observer = new ResizeObserver(entries => {
      for (const entry of entries) {
        setContainerWidth(entry.contentRect.width);
      }
    });
    observer.observe(scrollRef.current);
    return () => observer.disconnect();
  }, [activeChannel]); // Re-bind on channel swap if ref mounts

  useEffect(() => {
    // Check Telegram Status
    axios.get('http://localhost:8000/api/channels/telegram/status')
      .then(res => setIsTelegramRunning(res.data.is_running))
      .catch(() => console.error("Could not fetch telegram status"));

    // Check Discord Status
    axios.get('http://localhost:8000/api/channels/discord/status')
      .then(res => setIsDiscordRunning(res.data.is_running))
      .catch(() => console.error("Could not fetch discord status"));

    // Load the real agent-activity feed (recent messages + error count)
    axios.get('http://localhost:8000/api/activity')
      .then(res => {
        const feed = (res.data.feed || []) as Array<{ id: string | number; role?: string; content?: string; created_at?: string }>;
        setFeedMessages(feed.map((m) => {
          const role = m.role || 'agent';
          const sender = role === 'user' ? 'You' : role === 'tool' ? 'Tool Runner' : (role.startsWith('agent:') ? role.slice(6) : 'Agent');
          let time = '';
          try {
            time = m.created_at ? new Date(m.created_at).toLocaleTimeString() : '';
          } catch { time = ''; }
          return {
            id: String(m.id),
            sender,
            role: role === 'user' ? 'user' : role === 'tool' ? 'system' : 'agent',
            align: 'left' as const,
            text: m.content || '',
            time,
          };
        }));
        setErrorCount(res.data.error_count || 0);
      })
      .catch(() => console.error("Could not fetch activity feed"));
  }, []);

  const toggleTelegram = async () => {
    if (!telegramToken) {
       showToast("Please provide a Telegram Bot Token first.", "error"); return;
    }
    
    setIsToggling(true);
    localStorage.setItem('openzess_telegram_token', telegramToken);
    try {
       if (isTelegramRunning) {
          await axios.post('http://localhost:8000/api/channels/telegram/stop');
          setIsTelegramRunning(false);
          showToast("Telegram Bridge offline.", "info");
       } else {
          const provider = localStorage.getItem('openzess_provider') || 'gemini';
          const apiKey = localStorage.getItem('openzess_api_key') || '';
          await axios.post('http://localhost:8000/api/channels/telegram/start', {
             bot_token: telegramToken,
             provider,
             api_key: apiKey
          });
          setIsTelegramRunning(true);
          showToast("Telegram Bridge is now securely listening!", "success");
       }
    } catch (err: unknown) {
       const errorMessage = axios.isAxiosError(err) ? (err.response?.data?.detail || "Failed to toggle Telegram Bridge.") : "Failed to toggle Telegram Bridge.";
       showToast(errorMessage, "error");
    } finally {
       setIsToggling(false);
    }
  };

  const toggleDiscord = async () => {
    if (!discordToken) {
       showToast("Please provide a Discord Bot Token first.", "error"); return;
    }
    
    setIsToggling(true);
    localStorage.setItem('openzess_discord_token', discordToken);
    try {
       if (isDiscordRunning) {
          await axios.post('http://localhost:8000/api/channels/discord/stop');
          setIsDiscordRunning(false);
          showToast("Discord Bridge offline.", "info");
       } else {
          const provider = localStorage.getItem('openzess_provider') || 'gemini';
          const apiKey = localStorage.getItem('openzess_api_key') || '';
          await axios.post('http://localhost:8000/api/channels/discord/start', {
             bot_token: discordToken,
             provider,
             api_key: apiKey
          });
          setIsDiscordRunning(true);
          showToast("Discord Bridge is now securely listening!", "success");
       }
    } catch (err: unknown) {
       const errorMessage = axios.isAxiosError(err) ? (err.response?.data?.detail || "Failed to toggle Discord Bridge.") : "Failed to toggle Discord Bridge.";
       showToast(errorMessage, "error");
    } finally {
       setIsToggling(false);
    }
  };

  // Badges show real counts: Alerts = agent errors logged in the DB,
  // General Logs = recent activity entries. The bridges have no unread
  // concept, so they stay honestly at 0 instead of showing fake numbers.
  const channels: Channel[] = [
    { id: 'telegram', name: 'Telegram Bridge', icon: Send, unread: 0, desc: 'External Messaging Configuration.' },
    { id: 'discord', name: 'Discord Bridge', icon: MessageSquare, unread: 0, desc: 'Setup Discord Bot integration.' },
    { id: 'general', name: 'General Logs', icon: Hash, unread: feedMessages.length, desc: 'Live agent-activity feed from your sessions.' },
    { id: 'alerts', name: 'Alerts', icon: Bell, unread: errorCount, desc: 'Agent errors and execution failures logged in the DB.' },
    { id: 'deployments', name: 'Deployments', icon: Volume2, unread: 0, desc: 'CI/CD pipeline updates and server handshakes.' },
    { id: 'security', name: 'Security', icon: Shield, unread: 0, desc: 'Audit logs and vulnerability scans.' },
  ];

  const currentChannel = channels.find(c => c.id === activeChannel);

  // Pretext Preparation (Calculated instantly bypassing DOM)
  const measuredHeights = useMemo(() => {
      // 80% max width container minus internal paddings roughly
      const availableTextWidth = (containerWidth * 0.8) - 48; 
      return feedMessages.map((msg: ActivityMessage) => {
          // Prepare the plain text via Canvas
          const handle = prepare(msg.text, '14px sans-serif'); 
          // layout args: handle, width limit, line height approximation
          const stats = layout(handle, availableTextWidth, 22);
          
          // Math layout: text height + 32px (p-4 padding) + 20px (header) + 24px (gap)
          return stats.height + 32 + 20 + 24; 
      });
  }, [containerWidth, feedMessages]);

  const virtualizer = useVirtualizer({
    count: feedMessages.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: (i) => measuredHeights[i] || 100, // Pretext provides 100% accurate mathematical sizes
    overscan: 20
  });

  return (
    <div className="flex h-full w-full overflow-hidden bg-transparent text-[#3A3838] dark:text-[#E2DAD2]">
      {/* Sidebar for Channels */}
      <div className="w-72 border-r border-[#E2DAD2] dark:border-border bg-white/50 dark:bg-surface/50 flex flex-col backdrop-blur-md">
        <div className="p-6 border-b border-[#E2DAD2] dark:border-border">
          <div className="w-12 h-12 bg-brand/10 text-brand rounded-2xl flex items-center justify-center mb-4 shadow-sm">
            <Radio size={24} />
          </div>
          <h1 className="text-xl font-semibold mb-1 text-[#3A3838] dark:text-[#E2DAD2]">Channels</h1>
          <p className="text-xs text-[#B8AFA8] dark:text-[#B8AFA8]">High-Velocity Logs</p>
        </div>
        
        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          {channels.map((c) => (
            <button
              key={c.id}
              onClick={() => setActiveChannel(c.id)}
              className={`w-full flex items-center gap-3 p-3 rounded-xl transition-all duration-200 text-left ${activeChannel === c.id ? 'bg-brand/10 text-brand' : 'hover:bg-[#EDE8E2] dark:hover:bg-surface text-[#3A3838]/80 dark:text-[#B8AFA8]'}`}
            >
              <c.icon size={18} className={activeChannel === c.id ? 'text-brand' : 'text-[#B8AFA8]'} />
              <span className="font-medium text-sm flex-1">{c.name}</span>
              {c.unread > 0 && (
                <span className="bg-brand text-white text-[10px] font-bold px-2 py-0.5 rounded-full shadow-sm">{c.unread > 999 ? '999+' : c.unread}</span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Main Channel Area */}
      <div className="flex-1 flex flex-col bg-[#EDE8E2] dark:bg-[#1A1818]/50 relative overflow-hidden">
        <div className="p-6 border-b border-[#E2DAD2] dark:border-border bg-white/50 dark:bg-surface/50 backdrop-blur-md flex items-center gap-4 z-10">
          <div className="w-10 h-10 rounded-full bg-brand/10 flex items-center justify-center text-brand">
            {currentChannel && <currentChannel.icon size={20} />}
          </div>
          <div>
            <h2 className="font-semibold text-[#3A3838] dark:text-[#E2DAD2] flex items-center gap-2">
              #{currentChannel?.name}
              {activeChannel !== 'telegram' && activeChannel !== 'discord' && <span className="bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded-md text-[10px] uppercase font-bold tracking-wider ml-2">Pretext V-Sync</span>}
              {activeChannel === 'telegram' && isTelegramRunning && <span className="bg-emerald-500 text-white px-2 py-0.5 rounded-md text-[10px] uppercase font-bold tracking-wider ml-2 shadow-sm animate-pulse">Online</span>}
              {activeChannel === 'discord' && isDiscordRunning && <span className="bg-emerald-500 text-white px-2 py-0.5 rounded-md text-[10px] uppercase font-bold tracking-wider ml-2 shadow-sm animate-pulse">Online</span>}
            </h2>
            <p className="text-xs text-[#B8AFA8] dark:text-[#B8AFA8]">{currentChannel?.desc}</p>
          </div>
        </div>

        <AnimatePresence mode="wait">
          <motion.div
            key={activeChannel}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            className="flex-1 flex flex-col overflow-hidden"
          >
            {activeChannel === 'telegram' ? (
               <div className="flex-1 p-8 overflow-y-auto">
                  <div className="max-w-2xl mx-auto bg-white dark:bg-surface border border-[#E2DAD2] dark:border-border p-8 rounded-2xl shadow-sm">
                     <div className="w-16 h-16 rounded-2xl bg-blue-500/10 text-blue-500 flex items-center justify-center mb-6 shadow-sm">
                        <Send size={32} />
                     </div>
                     <h2 className="text-2xl font-bold mb-2">Connect Telegram</h2>
                     <p className="text-[#B8AFA8] mb-8 text-sm leading-relaxed">
                       Link your Openzess local environment to a Telegram Bot. Once active, any message sent to your bot from anywhere in the world goes straight to your local AI array.
                     </p>
                     
                     <div className="space-y-6">
                        <div>
                          <label className="block text-sm font-medium mb-2 text-[#3A3838] dark:text-[#E2DAD2]">Bot API Token</label>
                          <input
                            type="password"
                            placeholder="1234567890:AAH_XxXxXxXxXxXxXxXxXxXxXxXxXx"
                            value={telegramToken}
                            onChange={e => setTelegramToken(e.target.value)}
                            className="w-full bg-[#EDE8E2] dark:bg-[#1E1C1C] border border-[#E2DAD2] dark:border-border rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-brand transition-colors font-mono"
                            disabled={isTelegramRunning}
                          />
                          <p className="text-xs text-[#B8AFA8] mt-2">Get this from @BotFather on Telegram.</p>
                        </div>

                        <button
                           onClick={toggleTelegram}
                           disabled={isToggling}
                           className={`w-full flex items-center justify-center gap-2 py-3.5 rounded-xl font-semibold transition-all transform active:scale-[0.98] ${
                              isTelegramRunning 
                              ? 'bg-red-500/10 text-red-600 border border-red-500/30 hover:bg-red-500 hover:text-white shadow-xl shadow-red-500/10' 
                              : 'bg-brand text-white hover:bg-brand-hover shadow-xl shadow-brand/20'
                           }`}
                        >
                           {isToggling && <Loader2 size={18} className="animate-spin" />}
                           {!isToggling && isTelegramRunning && <Square size={18} className="fill-current" />}
                           {!isToggling && !isTelegramRunning && <Play size={18} className="fill-current" />}
                           
                           {isToggling 
                              ? 'Switching State...' 
                              : isTelegramRunning 
                                 ? 'Terminate Telegram Bridge' 
                                 : 'Start Telegram Listener'
                           }
                        </button>
                        
                        {isTelegramRunning && (
                           <div className="mt-6 p-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 text-emerald-600 dark:text-emerald-400 text-sm flex items-start gap-3">
                             <Shield className="shrink-0 mt-0.5" size={18} />
                             <div>
                                <span className="font-semibold block mb-1">Bridge Active and Secured</span>
                                Messages sent to your connected Bot are physically executed directly on this machine's local instance.
                             </div>
                           </div>
                        )}
                     </div>
                  </div>
               </div>
            ) : activeChannel === 'discord' ? (
               <div className="flex-1 p-8 overflow-y-auto">
                  <div className="max-w-2xl mx-auto bg-white dark:bg-surface border border-[#E2DAD2] dark:border-border p-8 rounded-2xl shadow-sm">
                     <div className="w-16 h-16 rounded-2xl bg-brand/10 text-brand flex items-center justify-center mb-6 shadow-sm">
                        <MessageSquare size={32} />
                     </div>
                     <h2 className="text-2xl font-bold mb-2">Connect Discord</h2>
                     <p className="text-[#B8AFA8] mb-8 text-sm leading-relaxed">
                       Link your Openzess local environment to a Discord Bot. Ensure your bot has the Message Content intent enabled in the Discord Developer Portal.
                     </p>
                     
                     <div className="space-y-6">
                        <div>
                          <label className="block text-sm font-medium mb-2 text-[#3A3838] dark:text-[#E2DAD2]">Bot Token</label>
                          <input
                            type="password"
                            placeholder="MTAx..._xxx..."
                            value={discordToken}
                            onChange={e => setDiscordToken(e.target.value)}
                            className="w-full bg-[#EDE8E2] dark:bg-[#1E1C1C] border border-[#E2DAD2] dark:border-border rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-brand transition-colors font-mono"
                            disabled={isDiscordRunning}
                          />
                        </div>

                        <button
                           onClick={toggleDiscord}
                           disabled={isToggling}
                           className={`w-full flex items-center justify-center gap-2 py-3.5 rounded-xl font-semibold transition-all transform active:scale-[0.98] ${
                              isDiscordRunning 
                              ? 'bg-red-500/10 text-red-600 border border-red-500/30 hover:bg-red-500 hover:text-white shadow-xl shadow-red-500/10' 
                              : 'bg-brand text-white hover:bg-brand-hover shadow-xl shadow-brand/20'
                           }`}
                        >
                           {isToggling && <Loader2 size={18} className="animate-spin" />}
                           {!isToggling && isDiscordRunning && <Square size={18} className="fill-current" />}
                           {!isToggling && !isDiscordRunning && <Play size={18} className="fill-current" />}
                           
                           {isToggling 
                              ? 'Switching State...' 
                              : isDiscordRunning 
                                 ? 'Terminate Discord Bridge' 
                                 : 'Start Discord Listener'
                           }
                        </button>
                        
                        {isDiscordRunning && (
                           <div className="mt-6 p-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 text-emerald-600 dark:text-emerald-400 text-sm flex items-start gap-3">
                             <Shield className="shrink-0 mt-0.5" size={18} />
                             <div>
                                <span className="font-semibold block mb-1">Bridge Active and Secured</span>
                                Messages sent to your connected Bot are physically executed directly on this machine's local instance.
                             </div>
                           </div>
                        )}
                     </div>
                  </div>
               </div>
            ) : (
              <>
                <div 
                  ref={scrollRef} 
                  className="flex-1 overflow-y-auto px-6 pt-6 custom-scrollbar"
                >
                  <div
                    style={{
                      height: `${virtualizer.getTotalSize()}px`,
                      width: '100%',
                      position: 'relative',
                    }}
                  >
                    {virtualizer.getVirtualItems().map((virtualRow) => {
                      const msg = feedMessages[virtualRow.index];
                      return (
                        <div
                          key={virtualRow.index}
                          style={{
                            position: 'absolute',
                            top: 0,
                            left: 0,
                            width: '100%',
                            height: `${virtualRow.size}px`,
                            transform: `translateY(${virtualRow.start}px)`,
                          }}
                        >
                          <div className={`flex flex-col max-w-[80%] pb-6 ${msg.align === 'right' ? 'self-end ml-auto' : 'self-start'}`}>
                            <div className={`flex items-center gap-2 mb-1 text-xs ${msg.align === 'right' ? 'justify-end flex-row-reverse' : ''}`}>
                               {msg.role === 'system' && <Radio size={12} className="text-[#B8AFA8]" />}
                               {msg.role === 'agent' && <Bot size={12} className="text-brand" />}
                               {msg.role === 'user' && <User size={12} className="text-blue-500" />}
                               <span className="font-medium text-[#B8AFA8]">{msg.sender}</span>
                               <span className="text-[#B8AFA8]">{msg.time}</span>
                            </div>
                            <div className={`p-4 rounded-2xl shadow-sm text-sm leading-[22px] ${msg.align === 'right' ? 'bg-brand text-white rounded-tr-sm' : 'bg-white dark:bg-surface border border-[#E2DAD2] dark:border-border text-[#3A3838] dark:text-[#E2DAD2] rounded-tl-sm'}`}>
                              {msg.text}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {feedMessages.length === 0 && (
                    <div className="text-center py-16 text-[#B8AFA8]">
                      <Radio size={36} className="mx-auto opacity-40 mb-3" />
                      <p className="text-sm font-medium">No activity yet</p>
                      <p className="text-xs">Chat with your agent or connect a bridge — activity appears here live.</p>
                    </div>
                  )}
                </div>

                <div className="p-4 border-t border-[#E2DAD2] dark:border-border bg-white/50 dark:bg-surface/50 backdrop-blur-md shrink-0">
                  <div className="flex items-center gap-2 max-w-4xl mx-auto relative">
                     <input
                        type="text"
                        placeholder={`Read-only activity feed — connect Telegram or Discord to interact.`}
                        value={inputVal}
                        onChange={e => setInputVal(e.target.value)}
                        className="w-full bg-[#EDE8E2] dark:bg-[#1E1C1C] border border-[#E2DAD2] dark:border-border rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-brand/50 transition-colors"
                        disabled
                     />
                     <button disabled className="absolute right-2 p-2 bg-brand text-white rounded-lg opacity-50 cursor-not-allowed">
                        <Send size={16} />
                     </button>
                  </div>
                </div>
              </>
            )}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
