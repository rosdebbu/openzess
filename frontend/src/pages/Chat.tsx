import { useState, useEffect, useRef } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Send, Terminal, Sparkles, Code, Globe, ShieldAlert, ShieldCheck, MonitorPlay, X, Mic, Brain, Focus, Clock, RotateCcw, Paperclip, Copy, CheckCircle2, Download, Play, FileText, Plus, Image, Zap } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { PERSONAS } from '../utils/personas';

interface Message {
  id: string;
  role: 'user' | 'agent';
  content: string;
}

interface ToolExecution {
  tool: string;
  args: Record<string, unknown>;
  output: string;
}

interface PendingToolCall {
  id?: string;
  name?: string;
  function?: { name?: string; arguments?: string };
  args?: Record<string, unknown>;
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [terminalLogs, setTerminalLogs] = useState<ToolExecution[]>([]);
  const [pendingCalls, setPendingCalls] = useState<PendingToolCall[] | null>(null);
  const [autoApprove, setAutoApprove] = useState(() => localStorage.getItem('openzess_auto_approve') === 'true');
  const [isEscalation, setIsEscalation] = useState(false);
  const [escalationReason, setEscalationReason] = useState<string | null>(null);
  const [useTools, setUseTools] = useState(() => localStorage.getItem('openzess_use_tools') !== 'false');
  const [useSwarm] = useState(false);
  const [showLogs, setShowLogs] = useState(false);
  const [zenMode, setZenMode] = useState(false);
  const [isPlusMenuOpen, setIsPlusMenuOpen] = useState(false);
  
  const [activeArtifact, setActiveArtifact] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [lastProcessedMsgId, setLastProcessedMsgId] = useState<string | null>(null);
  const isStreamingRef = useRef(false);
  const [currentPersonaKey, setCurrentPersonaKey] = useState(() => localStorage.getItem('openzess_persona') || 'architect');

  
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef<any>(null);
  
  const fileInputRef = useRef<HTMLInputElement>(null);
  const plusMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (plusMenuRef.current && !plusMenuRef.current.contains(event.target as Node)) {
        setIsPlusMenuOpen(false);
      }
    }
    const handlePersonaChanged = () => {
      setCurrentPersonaKey(localStorage.getItem('openzess_persona') || 'architect');
    };
    const handleAutoApproveChanged = () => {
      setAutoApprove(localStorage.getItem('openzess_auto_approve') === 'true');
    };
    
    document.addEventListener("mousedown", handleClickOutside);
    window.addEventListener("persona-changed", handlePersonaChanged);
    window.addEventListener("auto-approve-changed", handleAutoApproveChanged);
    
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      window.removeEventListener("persona-changed", handlePersonaChanged);
      window.removeEventListener("auto-approve-changed", handleAutoApproveChanged);
    };
  }, []);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
      if (e.target.files && e.target.files.length > 0) {
          const file = e.target.files[0];
          setInput(prev => prev + `\n[Attached File: ${file.name}]\n`);
          e.target.value = ''; // trigger reset
      }
  };

  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const sessionId = searchParams.get('session_id');
  // Ref mirror of sessionId: survives the render-tick race where a second
  // message is sent before setSearchParams re-renders (prevents the backend
  // from forking a second session and splitting history).
  const sessionIdRef = useRef<string | null>(sessionId);

  const handleDownload = (code: string, language: string) => {
      const ext = language || 'txt';
      const blob = new Blob([code], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `openzess_snippet.${ext}`;
      a.click();
      URL.revokeObjectURL(url);
  };

  const handleRun = (code: string) => {
      setActiveArtifact(code);
  };

  useEffect(() => {
    if (sessionId && !isStreamingRef.current) {
      localStorage.setItem('openzess_current_session', sessionId);
      loadSessionHistory(sessionId);
    } else if (!sessionId) {
      const isNewReq = searchParams.get('new') === 'true';
      const storedSession = localStorage.getItem('openzess_current_session');
      
      if (isNewReq) {
         localStorage.removeItem('openzess_current_session');
         setSearchParams({}, { replace: true });
         setMessages([]);
         setTerminalLogs([]);
         setPendingCalls(null);
         setActiveArtifact(null);
         setLastProcessedMsgId(null);
      } else if (storedSession) {
         setSearchParams({ session_id: storedSession }, { replace: true });
      } else {
         setMessages([]);
         setTerminalLogs([]);
         setPendingCalls(null);
         setActiveArtifact(null);
         setLastProcessedMsgId(null);
      }
    }
  }, [sessionId]);

  const loadSessionHistory = async (id: string) => {
    try {
      setIsLoading(true);
      const response = await axios.get(`http://localhost:8000/api/sessions/${id}/messages`);
      if (response.data.messages) {
        const history: Message[] = response.data.messages.map((m: { id: string | number; role: 'user' | 'agent'; content: string }) => ({
          id: m.id.toString(),
          role: m.role,
          content: m.content
        }));
        setMessages(history);
      }
    } catch (error) {
      console.error("Failed to load session history", error);
    } finally {
      setIsLoading(false);
    }
  };
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const terminalEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: isStreamingRef.current ? 'auto' : 'smooth' });
    
    // Live UI Artifact Scanner
    const reversedMessages = [...messages].reverse();
    const latestHtmlMsg = reversedMessages.find(m => m.role === 'agent' && m.content.includes('```html'));
    
    if (latestHtmlMsg && latestHtmlMsg.id !== lastProcessedMsgId) {
       const match = latestHtmlMsg.content.match(/```html([\s\S]*?)```/);
       if (match && match[1]) {
           setActiveArtifact(match[1].trim());
           setLastProcessedMsgId(latestHtmlMsg.id);
       }
    }
  }, [messages, isLoading, pendingCalls]);

  useEffect(() => {
    terminalEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [terminalLogs]);

  const handleSendRef = useRef<any>(null);

  const inputRef = useRef(input);
  useEffect(() => {
    inputRef.current = input;
  }, [input]);

  const finalTranscriptRef = useRef<string>('');
  const silenceTimerRef = useRef<any>(null);
  const lastProcessedIndexRef = useRef<number>(0);

  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = true; 
      recognition.interimResults = true;
      recognition.lang = 'en-US';

      recognition.onstart = () => {
        setIsListening(true);
        // Seed with whatever text is already in the input box
        finalTranscriptRef.current = inputRef.current ? inputRef.current.trim() : '';
        lastProcessedIndexRef.current = 0;
      };
      
      recognition.onresult = (event: any) => {
        let interimTranscript = '';

        // Only process NEW final results from lastProcessedIndex onward
        for (let i = lastProcessedIndexRef.current; i < event.results.length; ++i) {
          if (event.results[i].isFinal) {
            const transcript = event.results[i][0].transcript.trim();
            if (transcript) {
              finalTranscriptRef.current = (finalTranscriptRef.current + ' ' + transcript).trim();
            }
            lastProcessedIndexRef.current = i + 1;
          } else {
            interimTranscript += event.results[i][0].transcript;
          }
        }
        
        const displayText = (finalTranscriptRef.current + (interimTranscript ? ' ' + interimTranscript : '')).trim();
        setInput(displayText);

        if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
        
        // Auto-send: if we just got a final result and there's no more interim speech
        if (lastProcessedIndexRef.current > 0 && interimTranscript.trim().length === 0 && finalTranscriptRef.current.trim().length > 0) {
            const textToSend = finalTranscriptRef.current.trim();
            silenceTimerRef.current = setTimeout(() => {
                handleSendRef.current(textToSend);
                // Reset state after auto-send
                finalTranscriptRef.current = '';
                lastProcessedIndexRef.current = 0;
                recognition.stop();
            }, 2500);
        }
      };

      recognition.onerror = (event: any) => {
        console.error('Speech recognition error:', event.error);
        setIsListening(false);
        // Don't kill recognition on 'no-speech' — user might just be quiet for a moment
        if (event.error === 'aborted' || event.error === 'not-allowed') {
          finalTranscriptRef.current = '';
          lastProcessedIndexRef.current = 0;
        }
      };

      recognition.onend = () => {
         setIsListening(false);
         if (silenceTimerRef.current) {
           clearTimeout(silenceTimerRef.current);
           silenceTimerRef.current = null;
         }
         // Reset tracking for next session
         finalTranscriptRef.current = '';
         lastProcessedIndexRef.current = 0;
      };

      recognitionRef.current = recognition;
    }
  }, []);

  const toggleListen = () => {
    if (isListening) {
      // Manual stop — keep whatever text is in the input
      if (silenceTimerRef.current) {
        clearTimeout(silenceTimerRef.current);
        silenceTimerRef.current = null;
      }
      recognitionRef.current?.stop();
      setIsListening(false);
    } else {
      if (!recognitionRef.current) {
        alert("Speech Recognition is not supported in this browser. Please use Chrome or Edge.");
        return;
      }
      // Reset refs before starting fresh
      finalTranscriptRef.current = inputRef.current ? inputRef.current.trim() : '';
      lastProcessedIndexRef.current = 0;
      try { recognitionRef.current.start(); } catch(e) { console.warn('Recognition start failed:', e); }
    }
  };


  const handleSend = async (suggestedText?: string) => {
    const textToSend = suggestedText ?? input;
    if (!textToSend.trim()) return;

    const apiKey = localStorage.getItem('openzess_api_key') || '';

    const userMessage: Message = { id: Date.now().toString(), role: 'user', content: textToSend };
    setMessages(prev => [...prev, userMessage]);
    if (!suggestedText) {
       setInput('');
       setTimeout(() => {
           const tas = document.querySelectorAll('textarea');
           tas.forEach(ta => ta.style.height = 'auto');
       }, 10);
    }
    setIsLoading(true);
    isStreamingRef.current = true;
    setPendingCalls(null);
    setIsEscalation(false);
    setEscalationReason(null);

    // Swarm Native Parser
    const textTrimmed = textToSend.trim();
    let systemInstruction = localStorage.getItem('openzess_sys_inst') || undefined;
    const allowedTools: string[] = [];

    const isSwarm = textTrimmed.startsWith('@');
    const triggerKeyword = isSwarm ? textTrimmed.split(' ')[0].substring(1).toLowerCase() : null;
    // @keyword triggers a full swarm debate only when swarm keys are
    // configured; otherwise the hot-swap persona flow stays as-is.
    const hasSwarmKeys = Boolean(
      localStorage.getItem('openzess_deepseek2_key') ||
      localStorage.getItem('openzess_deepseek3_key') ||
      localStorage.getItem('openzess_glm_key')
    );
    
    // Combine standard personas with local storage skills
    let activePersona = null;
    if (triggerKeyword) {
        if (PERSONAS[triggerKeyword]) {
            activePersona = PERSONAS[triggerKeyword];
        } else {
            const customStored = localStorage.getItem('openzess_custom_skills');
            if (customStored) {
                try {
                    const parsed = JSON.parse(customStored);
                    if (parsed[triggerKeyword]) {
                        activePersona = parsed[triggerKeyword];
                    }
                } catch(e) { console.error(e); }
            }
        }
    }
    
    if (!useTools) {
       // User opted for Fast Chat mode (Tools disabled entirely)
       // allowedTools remains empty []
    } else if (triggerKeyword && activePersona) {
       // Deep Hot Swap Activated for Swarm Agent
       systemInstruction = activePersona.instruction;
       const t = activePersona.tools;
       if (t.run_terminal_command) allowedTools.push('run_terminal_command');
       if (t.search_the_web) allowedTools.push('search_the_web');
       if (t.read_web_page) allowedTools.push('read_web_page');
       if (t.create_file) allowedTools.push('create_file');
       if (t.read_file) allowedTools.push('read_file');
       if (t.edit_code) allowedTools.push('edit_code');
    } else {
       // Standard Load
       if (localStorage.getItem('openzess_tool_term') !== 'false') allowedTools.push('run_terminal_command');
       if (localStorage.getItem('openzess_tool_web') !== 'false') allowedTools.push('search_the_web');
       if (localStorage.getItem('openzess_tool_read') !== 'false') allowedTools.push('read_web_page');
       if (localStorage.getItem('openzess_tool_create') !== 'false') allowedTools.push('create_file');
       if (localStorage.getItem('openzess_tool_readf') !== 'false') allowedTools.push('read_file');
       if (localStorage.getItem('openzess_tool_edit') !== 'false') allowedTools.push('edit_code');
    }

    try {
      const requestBody = {
        message: userMessage.content,
        api_key: apiKey,
        provider: localStorage.getItem('openzess_provider') || 'glm',
        session_id: sessionIdRef.current || sessionId || undefined,
        system_instruction: systemInstruction,
        allowed_tools: allowedTools,
        auto_approve: autoApprove,
        stream: true,
        use_swarm: useSwarm || (isSwarm && hasSwarmKeys),
        matrix_keys: {
            deepseek2: localStorage.getItem('openzess_deepseek2_key') || '',
            deepseek3: localStorage.getItem('openzess_deepseek3_key') || '',
            glm: localStorage.getItem('openzess_glm_key') || '',
        }
      };

      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody)
      });

      if (!response.ok) {
          let errorMsg = `Request failed (${response.status})`;
          try {
              const errJson = JSON.parse(await response.text());
              if (errJson?.detail) errorMsg = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
          } catch { /* non-JSON error body — keep the default message */ }
          throw new Error(errorMsg);
      }

      if (!response.body) throw new Error("No response body");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      
      const responseId = Date.now().toString() + 'r';
      let done = false;
      let streamedResponse = '';
      let buffer = '';
      let messageAdded = false;

      while (!done) {
        const { value, done: doneReading } = await reader.read();
        done = doneReading;
        if (value) {
            buffer += decoder.decode(value, { stream: true });
            
            const lines = buffer.split('\n\n');
            buffer = lines.pop() || '';
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const dataStr = line.replace('data: ', '');
                    try {
                        const data = JSON.parse(dataStr);
                        
                        if (data.type === 'session') {
                            if (data.session_id && data.session_id !== sessionIdRef.current) {
                              sessionIdRef.current = data.session_id;
                              setSearchParams({ session_id: data.session_id }, { replace: true });
                            }
                        } else if (data.type === 'content') {
                            setIsLoading(false);
                            streamedResponse += data.content;
                            if (!messageAdded) {
                              messageAdded = true;
                              setMessages(prev => [...prev, { id: responseId, role: 'agent', content: streamedResponse }]);
                            } else {
                              setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: streamedResponse } : m));
                            }
                        } else if (data.type === 'tool_start') {
                            setIsLoading(false);
                            streamedResponse += `\n\n⚙️ Executing \`${data.tool}\`...\n\n`;
                            if (!messageAdded) {
                              messageAdded = true;
                              setMessages(prev => [...prev, { id: responseId, role: 'agent', content: streamedResponse }]);
                            } else {
                              setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: streamedResponse } : m));
                            }
                        } else if (data.type === 'tool_result') {
                            setTerminalLogs(prev => [...prev, { tool: data.tool, args: data.args, output: data.output }]);
                        } else if (data.type === 'auth_required') {
                            setIsLoading(false);
                            setPendingCalls(data.pending_calls);
                            setIsEscalation(Boolean(data.is_escalation));
                            setEscalationReason(data.escalation_reason || null);
                        } else if (data.type === 'auto_approved') {
                            setTerminalLogs(prev => [...prev, {
                                tool: 'auto_approve',
                                args: { tools: data.tools },
                                output: data.notice || 'Auto-approve is enabled. Permission prompts will be approved automatically. Sandbox escalation prompts are always excluded.'
                            }]);
                        } else if (data.type === 'error') {
                            setIsLoading(false);
                            streamedResponse += `\n\n❌ Error: ${data.error}`;
                            if (!messageAdded) {
                              messageAdded = true;
                              setMessages(prev => [...prev, { id: responseId, role: 'agent', content: streamedResponse }]);
                            } else {
                              setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: streamedResponse } : m));
                            }
                        }
                    } catch (e) {
                        console.error('Error parsing SSE data', e);
                    }
                }
            }
        }
      }

      // If stream finished without any message being added
      if (!messageAdded && !streamedResponse) {
          setMessages(prev => [...prev, {
              id: Date.now().toString() + 'err',
              role: 'agent',
              content: '⚠️ No response received from server or model provider. Please check your provider & API key in Settings.'
          }]);
      }

      // Phase 3 trigger
      const electronAPI = (window as Window & { electronAPI?: { companionSpeak?: (text: string) => void } }).electronAPI;
      if (streamedResponse && electronAPI?.companionSpeak) {
          electronAPI.companionSpeak(streamedResponse);
      }
    } catch (error: unknown) {
      console.error(error);
      const errMsg = error instanceof Error ? error.message : 'Unknown error occurred.';
      setMessages(prev => [...prev, { id: 'err', role: 'agent', content: `Error: ${errMsg}` }]);
      if (errMsg.includes('API Key')) {
        window.dispatchEvent(new Event('open-settings'));
      }
    } finally {
      setIsLoading(false);
      isStreamingRef.current = false;
    }
  };
  
  handleSendRef.current = handleSend;

  const handleApproval = async (approved: boolean) => {
      setIsLoading(true);
      const callsRef = pendingCalls;
      setPendingCalls(null);
      setIsEscalation(false);
      setEscalationReason(null);
      
      try {
         const response = await fetch('http://localhost:8000/api/chat/approve', {
             method: 'POST',
             headers: { 'Content-Type': 'application/json' },
             body: JSON.stringify({
                 session_id: sessionId,
                 pending_calls: callsRef,
                 approved: approved,
                 stream: true
             })
         });
         
         if (!response.ok) {
             const errorText = await response.text();
             throw new Error(errorText);
         }

         if (!response.body) throw new Error("No response body");

         const reader = response.body.getReader();
         const decoder = new TextDecoder();
         
         const responseId = Date.now().toString() + 'r';
         setMessages(prev => [...prev, { id: responseId, role: 'agent', content: '' }]);

         let done = false;
         let streamedResponse = '';
         let buffer = '';

         while (!done) {
             const { value, done: doneReading } = await reader.read();
             done = doneReading;
             if (value) {
                 buffer += decoder.decode(value, { stream: true });
                 
                 const lines = buffer.split('\n\n');
                 buffer = lines.pop() || '';
                 
                 for (const line of lines) {
                     if (line.startsWith('data: ')) {
                         const dataStr = line.replace('data: ', '');
                         try {
                             const data = JSON.parse(dataStr);
                             
                             if (data.type === 'content') {
                                 streamedResponse += data.content;
                                 setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: streamedResponse } : m));
                             } else if (data.type === 'tool_start') {
                                 streamedResponse += `\n\n⚙️ Executing \`${data.tool}\`...\n\n`;
                                 setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: streamedResponse } : m));
                             } else if (data.type === 'tool_result') {
                                 setTerminalLogs(prev => [...prev, { tool: data.tool, args: data.args, output: data.output }]);
                             } else if (data.type === 'auth_required') {
                                 setPendingCalls(data.pending_calls);
                                 setIsEscalation(Boolean(data.is_escalation));
                                 setEscalationReason(data.escalation_reason || null);
                             } else if (data.type === 'auto_approved') {
                                 setTerminalLogs(prev => [...prev, {
                                     tool: 'auto_approve',
                                     args: { tools: data.tools },
                                     output: data.notice || 'Auto-approve is enabled. Permission prompts will be approved automatically. Sandbox escalation prompts are always excluded.'
                                 }]);
                             } else if (data.type === 'error') {
                                 streamedResponse += `\n\n❌ Error: ${data.error}`;
                                 setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: streamedResponse } : m));
                             }
                         } catch (e) {
                             console.error('Error parsing SSE data', e);
                         }
                     }
                 }
             }
         }
         
         if (!streamedResponse) {
             setMessages(prev => prev.map(m => m.id === responseId ? { ...m, content: '⚠️ Tool execution finished with no further response.' } : m));
         }

         // Phase 3 trigger
         const electronAPI = (window as Window & { electronAPI?: { companionSpeak?: (text: string) => void } }).electronAPI;
         if (streamedResponse && electronAPI?.companionSpeak) {
             electronAPI.companionSpeak(streamedResponse);
         }
      } catch (error: unknown) {
          console.error(error);
          const errMsg = error instanceof Error ? error.message : String(error);
          setMessages(prev => [...prev, { id: 'err', role: 'agent', content: `Error fulfilling execution: ${errMsg}` }]);
      } finally {
          setIsLoading(false);
      }
  };

  const handleToolToggle = () => {
    const val = !useTools;
    setUseTools(val);
    localStorage.setItem('openzess_use_tools', val.toString());
  };

  const toggleAutoApprove = () => {
    const val = !autoApprove;
    setAutoApprove(val);
    localStorage.setItem('openzess_auto_approve', val.toString());
    window.dispatchEvent(new Event('auto-approve-changed'));
  };

  const handleDeleteMessage = async (msgId: string) => {
      setMessages(prev => prev.filter(m => m.id !== msgId));
      if (!msgId.includes('r') && msgId !== 'err' && sessionId) {
          try {
              await axios.delete(`http://localhost:8000/api/messages/${msgId}?session_id=${sessionId}`);
          } catch(e) { console.error("Failed to delete", e); }
      }
  };

  return (
    <div className={`flex flex-1 h-full w-full bg-[#F5F0EB] dark:bg-[#1A1818] transition-colors duration-500 overflow-hidden relative ${zenMode ? 'p-2 md:p-6' : 'p-0'}`}>
      <div className={`flex flex-col relative h-full transition-all duration-500 ease-in-out shrink-0 ${activeArtifact ? 'w-1/2 border-r border-[#E2DAD2] dark:border-[#3A3838]' : 'w-full'} ${zenMode ? 'rounded-2xl border border-[#E2DAD2] dark:border-[#3A3838] shadow-2xl bg-[#F5F0EB]/50 dark:bg-[#1E1C1C]/20 overflow-hidden backdrop-blur-xl scale-[0.98]' : ''}`}>
        
        {/* Modern Clean Header */}
        <div className={`w-full px-5 pt-5 pb-2 z-30 flex items-center justify-between shrink-0 transition-all ${zenMode ? 'px-8 pt-8' : ''}`}>
            {/* Left Header - Dropdowns */}
            <div className="flex items-center gap-1">
               <div className="flex items-center gap-2 px-3 py-1.5 bg-[#EDE8E2] dark:bg-[#2A2828] rounded-xl border border-[#E2DAD2] dark:border-[#3A3838]">
                  <span className="w-2 h-2 rounded-full bg-brand animate-pulse"></span>
                  <span className="text-[13px] font-medium text-[#3A3838] dark:text-[#E2DAD2]">
                     {PERSONAS[currentPersonaKey]?.name || 'Developer'}
                  </span>
               </div>
               <div className="w-[1px] h-4 bg-[#E2DAD2] dark:bg-[#3A3838] mx-1"></div>
                <div className="flex items-center gap-1.5 px-3 py-1.5 bg-[#EDE8E2]/60 dark:bg-[#2A2828]/60 rounded-xl border border-[#E2DAD2] dark:border-[#3A3838] text-[12px] font-mono text-[#3A3838]/80 dark:text-[#E2DAD2]/80">
                   <Zap size={13} className="text-brand" />
                   <span className="capitalize">{localStorage.getItem('openzess_provider') || 'nvidia'}</span>
                </div>
            </div>

            {/* Right Header - Actions */}
            <div className="flex items-center gap-1.5">
                <button 
                  onClick={() => {
                     setMessages([]);
                     setTerminalLogs([]);
                     setPendingCalls(null);
                     setActiveArtifact(null);
                     setSearchParams({ new: 'true' }, { replace: true });
                  }}
                  title="New Chat / Refresh" 
                  className="w-[36px] h-[36px] rounded-full flex items-center justify-center text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2] hover:bg-[#EDE8E2] dark:hover:bg-white/10 transition-colors"
                >
                    <RotateCcw size={16} />
                </button>
                <div className="w-[1px] h-4 bg-[#E2DAD2] dark:bg-[#2A2828] mx-1"></div>
                <button 
                  onClick={() => setShowLogs(!showLogs)}
                  title="Memory Vault / Tool Output" 
                  className={`w-[36px] h-[36px] rounded-full transition-colors group flex items-center justify-center ${showLogs ? 'bg-blue-50 dark:bg-blue-500/10 text-blue-600 dark:text-blue-400' : 'text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2] hover:bg-[#EDE8E2] dark:hover:bg-white/10'}`}
                >
                    <Brain size={16} />
                </button>
                <button 
                  onClick={() => {
                     const newZen = !zenMode;
                     setZenMode(newZen);
                     window.dispatchEvent(new CustomEvent('toggle-zen-mode', { detail: newZen }));
                  }}
                  title="Focus Mode" 
                  className={`w-[36px] h-[36px] rounded-full transition-colors flex items-center justify-center ${zenMode ? 'bg-amber-50 dark:bg-amber-500/10 text-amber-600 dark:text-amber-400' : 'text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2] hover:bg-[#EDE8E2] dark:hover:bg-white/10'}`}
                >
                    <Focus size={16} />
                </button>
                <button 
                  onClick={() => navigate('/sessions')}
                  title="History" 
                  className="w-[36px] h-[36px] rounded-full flex items-center justify-center text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2] hover:bg-[#EDE8E2] dark:hover:bg-white/10 transition-colors"
                >
                    <Clock size={16} />
                </button>
            </div>
        </div>

        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col justify-center p-6 md:p-10 relative overflow-y-auto max-w-4xl mx-auto w-full custom-scrollbar">
             <div className="mt-auto pb-8 pt-20">
                <h1 className="text-[44px] md:text-[52px] font-semibold bg-gradient-to-r from-[#A89080] via-[#B8AFA8] to-[#3A3838] bg-clip-text text-transparent pb-2 tracking-tight leading-tight">Hello, {PERSONAS[currentPersonaKey]?.name || 'Developer'}</h1>
                <p className="text-[32px] md:text-[38px] font-medium text-[#B8AFA8] dark:text-[#B8AFA8] tracking-tight mt-1 leading-tight">How can I help you today?</p>
             </div>
             
             <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 w-full mt-auto mb-8 md:mb-12">
                <button onClick={() => setInput("Link and explore this Github repository: ")} className="flex flex-col gap-3 p-4 rounded-[1.5rem] bg-[#EDE8E2] hover:bg-[#E2DAD2] dark:bg-[#252222] dark:hover:bg-[#2A2828] transition-colors text-left group h-40 justify-between">
                    <div className="font-medium text-[#3A3838]/80 dark:text-[#E2DAD2]/80 text-[15px] leading-snug">Explore a<br/>GitHub Repository</div>
                    <div className="w-10 h-10 rounded-full bg-brand/5 dark:bg-brand/10 border border-brand/10 shadow-sm flex items-center justify-center shrink-0 self-end transition-colors group-hover:bg-brand/10">
                       <Globe size={18} className="text-blue-500" />
                    </div>
                </button>
                <button onClick={() => setInput("Let's brainstorm ideas and analysis for: ")} className="flex flex-col gap-3 p-4 rounded-[1.5rem] bg-[#EDE8E2] hover:bg-[#E2DAD2] dark:bg-[#252222] dark:hover:bg-[#2A2828] transition-colors text-left group h-40 justify-between">
                    <div className="font-medium text-[#3A3838]/80 dark:text-[#E2DAD2]/80 text-[15px] leading-snug">Brainstorm ideas<br/>& workflow logic</div>
                    <div className="w-10 h-10 rounded-full bg-brand/5 dark:bg-brand/10 border border-brand/10 shadow-sm flex items-center justify-center shrink-0 self-end transition-colors group-hover:bg-brand/10">
                       <Brain size={18} className="text-brand" />
                    </div>
                </button>
                <button onClick={() => setInput("Analyze the attached PDF report: ")} className="flex flex-col gap-3 p-4 rounded-[1.5rem] bg-[#EDE8E2] hover:bg-[#E2DAD2] dark:bg-[#252222] dark:hover:bg-[#2A2828] transition-colors text-left group h-40 justify-between">
                    <div className="font-medium text-[#3A3838]/80 dark:text-[#E2DAD2]/80 text-[15px] leading-snug">Analyze a<br/>PDF report</div>
                    <div className="w-10 h-10 rounded-full bg-brand/5 dark:bg-brand/10 border border-brand/10 shadow-sm flex items-center justify-center shrink-0 self-end transition-colors group-hover:bg-brand/10">
                       <FileText size={18} className="text-emerald-500" />
                    </div>
                </button>
                <button onClick={() => setInput("Make a roadmap and workflow for: ")} className="flex flex-col gap-3 p-4 rounded-[1.5rem] bg-[#EDE8E2] hover:bg-[#E2DAD2] dark:bg-[#252222] dark:hover:bg-[#2A2828] transition-colors text-left group h-40 justify-between">
                    <div className="font-medium text-[#3A3838]/80 dark:text-[#E2DAD2]/80 text-[15px] leading-snug">Make a roadmap<br/>& project workflow</div>
                    <div className="w-10 h-10 rounded-full bg-brand/5 dark:bg-brand/10 border border-brand/10 shadow-sm flex items-center justify-center shrink-0 self-end transition-colors group-hover:bg-brand/10">
                       <Code size={18} className="text-brand" />
                    </div>
                </button>
             </div>
          </div>
        ) : (
          <div className="flex-1 overflow-y-auto w-full px-10 py-4 flex flex-col gap-6 custom-scrollbar">
            <div className="flex flex-col gap-6 max-w-4xl w-full mx-auto pb-4">
              {messages.map((msg) => (
                <motion.div 
                  key={msg.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex w-full ${msg.role === 'user' ? 'justify-end' : 'justify-start ml-2 lg:ml-12'} mb-4`}
                >
                  {msg.role === 'agent' && (
                    <div className="flex max-w-full lg:max-w-[90%] gap-4 w-full">
                      {/* Agent Avatar */}
                      <div className="flex-shrink-0 mt-1 hidden md:block">
                         <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-[#A89080] to-[#3A3838] flex items-center justify-center text-white shadow-sm">
                            <Sparkles size={14} />
                         </div>
                      </div>
                      <div className="flex flex-col gap-1 w-full min-w-0 pr-10">
                        <div className="relative group/bubble pt-1 pb-2 text-[#3A3838] dark:text-[#E2DAD2] w-full prose dark:prose-invert max-w-none prose-p:leading-relaxed prose-pre:bg-[#EDE8E2] dark:prose-pre:bg-[#1A1A1E] prose-pre:border prose-pre:border-[#E2DAD2] dark:prose-pre:border-white/5">
                          <button 
                             onClick={() => handleDeleteMessage(msg.id)}
                             className="absolute top-0 -right-10 z-10 text-[#B8AFA8] hover:text-rose-500 p-1.5 rounded-full opacity-0 group-hover/bubble:opacity-100 transition-all bg-white dark:bg-[#2A2828] border border-[#E2DAD2] dark:border-[#3A3838] shadow-sm"
                          >
                             <X size={12} />
                          </button>
                          <ReactMarkdown 
                              remarkPlugins={[remarkGfm]}
                              components={{
                                  code({ inline, className, children, ...props }: React.HTMLAttributes<HTMLElement> & { inline?: boolean }) {
                                      const match = /language-(\w+)/.exec(className || '');
                                      const language = match ? match[1] : '';
                                      const isBlock = !inline && match;
                                      const codeString = String(children).replace(/\n$/, '');

                                      if (!isBlock) {
                                          return <code className={`${className} bg-black/5 dark:bg-white/10 px-1 py-0.5 rounded text-[13px] font-mono`} {...props}>{children}</code>;
                                      }

                                      return (
                                          <div className="flex flex-col w-full my-4 rounded-xl overflow-hidden border border-[#E2DAD2]/50 dark:border-white/[0.1] bg-white dark:bg-[#1E1C1C]">
                                              <div className="flex items-center justify-between px-4 py-2 bg-[#EDE8E2]/80 dark:bg-[#252222] border-b border-[#E2DAD2]/50 dark:border-white/[0.05]">
                                                  <div className="text-xs font-mono font-medium text-[#B8AFA8] dark:text-[#B8AFA8]">
                                                      {language || 'text'}
                                                  </div>
                                                  <div className="flex items-center gap-1">
                                                      <button onClick={() => { navigator.clipboard.writeText(codeString); setCopiedId(codeString); setTimeout(() => setCopiedId(null), 2000); }} className="flex items-center gap-1.5 px-2 py-1 text-xs text-[#B8AFA8] hover:text-[#3A3838] dark:text-[#B8AFA8] dark:hover:text-[#E2DAD2] transition-colors rounded hover:bg-black/5 dark:hover:bg-white/5">
                                                          {copiedId === codeString ? <CheckCircle2 size={13} className="text-emerald-500" /> : <Copy size={13} />} Copy
                                                      </button>
                                                      <button onClick={() => handleDownload(codeString, language)} className="flex items-center gap-1.5 px-2 py-1 text-xs text-[#B8AFA8] hover:text-[#3A3838] dark:text-[#B8AFA8] dark:hover:text-[#E2DAD2] transition-colors rounded hover:bg-black/5 dark:hover:bg-white/5">
                                                          <Download size={13} /> Download
                                                      </button>
                                                      {(language === 'html' || language === 'xml' || language === 'javascript') && (
                                                          <>
                                                              <div className="w-px h-3 bg-[#E2DAD2] dark:bg-[#3A3838] mx-1" />
                                                              <button onClick={() => handleRun(codeString)} className="flex items-center gap-1.5 px-2 py-1 text-xs text-brand hover:text-brand-hover hover:bg-brand/10 transition-colors rounded bg-brand/5 shadow-sm">
                                                                  <Play size={13} fill="currentColor" /> Run
                                                              </button>
                                                          </>
                                                      )}
                                                  </div>
                                              </div>
                                              <div className="p-4 overflow-x-auto text-[13px] font-mono leading-relaxed bg-[#F5F0EB] dark:bg-[#1A1818] text-[#3A3838] dark:text-[#E2DAD2]/80">
                                                  <code {...props}>{children}</code>
                                              </div>
                                          </div>
                                      );
                                  }
                              }}
                          >
                              {msg.content}
                          </ReactMarkdown>
                        </div>
                        <div className="flex items-center gap-2 text-[11px] text-[#B8AFA8] font-medium">
                            <button onClick={() => { navigator.clipboard.writeText(msg.content); setCopiedId(msg.id); setTimeout(() => setCopiedId(null), 2000); }} className="flex items-center gap-1 hover:text-[#3A3838]/80 dark:hover:text-[#E2DAD2] transition-colors">
                               {copiedId === msg.id ? <CheckCircle2 size={13} className="text-emerald-500" /> : <Copy size={13} />}
                               {copiedId === msg.id ? 'Copied' : 'Copy'}
                            </button>
                            <span className="px-1.5 text-[#B8AFA8]/60 dark:text-[#3A3838]">•</span>
                            <span className="bg-[#EDE8E2] dark:bg-white/5 px-1.5 py-0.5 rounded text-[#B8AFA8]">
                               {localStorage.getItem('openzess_provider') || 'GLM'}
                            </span>
                        </div>
                      </div>
                    </div>
                  )}

                  {msg.role === 'user' && (
                      <div className="flex items-start gap-3 max-w-[85%] lg:max-w-[65%] ml-auto">
                         <div className="flex flex-col items-end gap-1 w-full">
                           <div className="px-5 py-3.5 rounded-[1.5rem] bg-[#EDE8E2] dark:bg-[#252222] text-[#3A3838] dark:text-[#E2DAD2] whitespace-pre-wrap text-[15px] leading-relaxed w-full inline-block">
                              {msg.content}
                           </div>
                         </div>
                      </div>
                  )}
                </motion.div>
              ))}
              {isLoading && !pendingCalls && (
                <div className="flex max-w-full lg:max-w-[90%] gap-4 w-full">
                   <div className="flex-shrink-0 mt-1 hidden md:block">
                      <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-[#A89080] to-[#3A3838] flex items-center justify-center text-white shadow-sm">
                         <Sparkles size={14} className="animate-spin" style={{ animationDuration: '3s' }} />
                      </div>
                   </div>
                   <div className="flex flex-col gap-1 w-full min-w-0 pr-10">
                      <div className="relative group/bubble pt-1 pb-2 text-[#3A3838] dark:text-[#E2DAD2] w-full prose dark:prose-invert max-w-none">
                         <motion.div animate={{ opacity: [0.3, 1, 0.3] }} transition={{ repeat: Infinity, duration: 1.5, ease: "easeInOut" }} className="w-24 h-4 bg-gradient-to-r from-[#A89080]/20 to-[#B8AFA8]/20 rounded-[4px] my-2"></motion.div>
                      </div>
                   </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          </div>
        )}

        <div className="px-4 md:px-10 pb-6 md:pb-8 flex flex-col items-center justify-center sticky bottom-0 bg-gradient-to-t from-[#F5F0EB] via-[#F5F0EB] dark:from-[#1A1818] dark:via-[#1A1818] to-transparent pt-6 shrink-0">
          
          {autoApprove && !pendingCalls && (
            <motion.div 
              initial={{ opacity: 0, y: 6 }} 
              animate={{ opacity: 1, y: 0 }} 
              className="w-full max-w-4xl mb-2.5 px-4 py-2 rounded-2xl bg-emerald-500/10 dark:bg-emerald-950/40 border border-emerald-500/25 dark:border-emerald-500/30 flex items-center justify-between text-xs text-emerald-900 dark:text-emerald-300 backdrop-blur-sm shadow-sm"
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <ShieldCheck size={16} className="text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span className="leading-snug">
                  <strong className="font-semibold text-emerald-800 dark:text-emerald-200">Auto-approve is enabled.</strong> Permission prompts will be approved automatically. Sandbox escalation prompts are always excluded.
                </span>
              </div>
              <button 
                onClick={toggleAutoApprove}
                className="text-[11px] font-medium text-emerald-700 dark:text-emerald-400 hover:text-emerald-900 dark:hover:text-emerald-200 underline ml-3 shrink-0 cursor-pointer transition-colors"
              >
                Disable
              </button>
            </motion.div>
          )}

          {pendingCalls ? (
              <motion.div initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className={`w-full max-w-4xl ${isEscalation ? 'bg-amber-50 dark:bg-amber-950/25 border-amber-300 dark:border-amber-700/60' : 'bg-rose-50 dark:bg-rose-950/20 border-rose-200 dark:border-rose-900/50'} border rounded-2xl flex flex-col p-5 shadow-xl z-20`}>
                 <div className={`font-semibold mb-2 flex items-center gap-2 ${isEscalation ? 'text-amber-800 dark:text-amber-400' : 'text-rose-800 dark:text-rose-400'}`}>
                    {isEscalation ? <ShieldAlert size={20} className="text-amber-600 dark:text-amber-400" /> : <ShieldAlert size={20} />}
                    {isEscalation ? (
                      <span>
                        Sandbox Escalation: Permission prompt cannot be auto-approved.
                      </span>
                    ) : (
                      <span>
                        Agent requires your permission to execute {pendingCalls.length} sensitive local command(s).
                      </span>
                    )}
                 </div>

                 {isEscalation && (
                   <div className="text-xs text-amber-800 dark:text-amber-300 mb-3 bg-amber-100/60 dark:bg-amber-900/30 border border-amber-200 dark:border-amber-800/40 rounded-xl p-3 flex flex-col gap-1">
                     <div>
                       <span className="font-semibold">Security Gate:</span> {escalationReason || 'Elevated privileges, destructive commands, or protected system resources detected.'}
                     </div>
                     <div className="text-[11px] text-amber-700/90 dark:text-amber-400/80">
                       Auto-approve is enabled, but sandbox escalation prompts are always excluded.
                     </div>
                   </div>
                 )}
                 
                 <div className="flex flex-col gap-2 mb-5 max-h-[160px] overflow-y-auto custom-scrollbar">
                    {pendingCalls.map((c, i) => (
                       <div key={i} className="bg-white/60 dark:bg-[#1E1C1C]/40 p-3 rounded-xl text-xs font-mono border border-rose-100 dark:border-rose-900/40 text-[#3A3838] dark:text-[#E2DAD2]/80">
                          <span className={`font-bold mr-2 ${isEscalation ? 'text-amber-600 dark:text-amber-400' : 'text-rose-600 dark:text-rose-400'}`}>{c.name}</span>
                          <span className="text-[#3A3838]/80 dark:text-[#B8AFA8]">{JSON.stringify(c.args)}</span>
                       </div>
                    ))}
                 </div>

                 <div className="flex gap-3">
                    <button onClick={() => handleApproval(true)} disabled={isLoading} className={`flex-1 ${isEscalation ? 'bg-amber-600 hover:bg-amber-700 shadow-amber-600/20' : 'bg-brand hover:bg-brand-hover shadow-brand/20'} text-white py-3 rounded-xl font-medium transition-colors shadow-lg`}>
                       Safe to Approve
                    </button>
                    <button onClick={() => handleApproval(false)} disabled={isLoading} className="flex-1 bg-rose-100 hover:bg-rose-200 dark:bg-rose-900/40 dark:hover:bg-rose-900/60 text-rose-700 dark:text-rose-400 py-3 rounded-xl font-medium transition-colors border border-rose-200 dark:border-rose-900 shadow-sm">
                       Reject Operation
                    </button>
                 </div>
              </motion.div>
          ) : (
            <div className="w-full max-w-4xl bg-[#EDE8E2] dark:bg-[#252222] border border-transparent rounded-[2rem] flex items-end p-2 md:p-3 transition-all focus-within:bg-[#F5F0EB] dark:focus-within:bg-[#2A2828] focus-within:shadow-[0_4px_25px_rgba(0,0,0,0.05)] dark:focus-within:shadow-[0_4px_25px_rgba(0,0,0,0.3)] focus-within:border-[#E2DAD2] dark:focus-within:border-[#3A3838] relative z-20">
              <div ref={plusMenuRef} className="relative flex gap-1.5 mb-[3px] shrink-0 pl-1 mr-2">
                  <input 
                      type="file" 
                      ref={fileInputRef} 
                      onChange={handleFileUpload} 
                      className="hidden" 
                      multiple 
                  />
                  <button 
                    onClick={() => setIsPlusMenuOpen(!isPlusMenuOpen)}
                    disabled={isLoading}
                    title="Add features"
                    className={`w-10 h-10 rounded-full flex items-center justify-center transition-all ${isPlusMenuOpen ? 'bg-[#E2DAD2] dark:bg-[#2A2828] text-[#3A3838] dark:text-[#E2DAD2]' : 'bg-transparent text-[#B8AFA8] hover:bg-[#E2DAD2]/60 dark:hover:bg-white/10 dark:text-[#B8AFA8] dark:hover:text-[#E2DAD2]'}`}
                  >
                    <Plus size={20} className={`transition-transform duration-300 ${isPlusMenuOpen ? 'rotate-45' : 'rotate-0'}`} />
                  </button>

                  <AnimatePresence>
                     {isPlusMenuOpen && (
                       <motion.div
                          initial={{ opacity: 0, y: 10, scale: 0.95 }}
                          animate={{ opacity: 1, y: 0, scale: 1 }}
                          exit={{ opacity: 0, y: 10, scale: 0.95 }}
                          className="absolute bottom-12 left-0 w-48 bg-[#EDE8E2] dark:bg-[#252222] rounded-2xl shadow-xl border border-[#E2DAD2] dark:border-[#3A3838]/50 py-2 z-50 overflow-hidden"
                       >
                          <button 
                             onClick={() => { fileInputRef.current?.click(); setIsPlusMenuOpen(false); }}
                             className="w-full px-4 py-2.5 flex items-center gap-3 hover:bg-[#E2DAD2]/60 dark:hover:bg-white/5 text-[#3A3838] dark:text-[#E2DAD2] text-[14px] font-medium transition-colors"
                          >
                             <Paperclip size={18} className="text-[#B8AFA8] dark:text-[#B8AFA8]" />
                             <span>Upload files</span>
                          </button>
                          
                          <button 
                             onClick={() => setIsPlusMenuOpen(false)}
                             className="w-full px-4 py-2.5 flex items-center gap-3 hover:bg-[#E2DAD2]/60 dark:hover:bg-white/5 text-[#3A3838] dark:text-[#E2DAD2] text-[14px] font-medium transition-colors"
                          >
                             <Image size={18} className="text-[#B8AFA8] dark:text-[#B8AFA8]" />
                             <span>Photos</span>
                          </button>
                          
                          <button 
                             onClick={() => {
                                setInput(prev => prev + '\n```\n// Paste your code here\n```\n');
                                setIsPlusMenuOpen(false);
                             }}
                             className="w-full px-4 py-2.5 flex items-center gap-3 hover:bg-[#E2DAD2]/60 dark:hover:bg-white/5 text-[#3A3838] dark:text-[#E2DAD2] text-[14px] font-medium transition-colors"
                          >
                             <Code size={18} className="text-[#B8AFA8] dark:text-[#B8AFA8]" />
                             <span>Import code</span>
                          </button>
                       </motion.div>
                     )}
                  </AnimatePresence>
              </div>
              <textarea
                className="flex-1 bg-transparent border-none text-[#3A3838] dark:text-[#E2DAD2] text-[15px] resize-none py-3 min-h-[48px] max-h-[200px] focus:outline-none placeholder:text-[#B8AFA8] dark:placeholder:text-[#B8AFA8] leading-relaxed font-sans"
                placeholder={`Ask ${PERSONAS[currentPersonaKey]?.name || "Developer"}...`}
                value={input}
                onChange={(e) => {
                  setInput(e.target.value);
                  e.target.style.height = 'auto';
                  e.target.style.height = Math.min(e.target.scrollHeight, 200) + 'px';
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                disabled={isLoading}
                rows={1}
              />
              <div className="flex gap-1.5 mb-[3px] shrink-0 pr-1 ml-2">
                  <button 
                    onClick={handleToolToggle}
                    disabled={isLoading}
                    title={useTools ? "Tools: Enabled" : "Tools: Disabled"}
                    className={`p-2.5 rounded-full transition-colors ${useTools ? 'text-brand bg-brand/10 dark:text-brand dark:bg-brand/20' : 'text-[#B8AFA8] hover:bg-[#E2DAD2]/60 dark:hover:bg-white/10 dark:text-[#B8AFA8] dark:hover:text-[#E2DAD2]'}`}
                  >
                    <Terminal size={18} />
                  </button>
                  <button 
                    onClick={toggleAutoApprove}
                    disabled={isLoading}
                    title={autoApprove 
                      ? "Auto-approve is enabled. Permission prompts will be approved automatically. Sandbox escalation prompts are always excluded."
                      : "Auto-approve is disabled. All sensitive commands will prompt for permission."}
                    className={`p-2.5 rounded-full transition-all relative flex items-center justify-center ${autoApprove ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400' : 'text-[#B8AFA8] hover:bg-[#E2DAD2]/60 dark:hover:bg-white/10 dark:text-[#B8AFA8] dark:hover:text-[#E2DAD2]'}`}
                  >
                    <div className="relative inline-flex items-center justify-center">
                      <ShieldCheck size={18} className={autoApprove ? "text-emerald-600 dark:text-emerald-300" : "text-current"} />
                      {autoApprove && (
                        <span className="absolute -bottom-1 -right-1 w-2.5 h-2.5 bg-emerald-500 rounded-full border-2 border-white dark:border-[#252222] shadow-[0_0_6px_rgba(16,185,129,0.9)] animate-pulse" />
                      )}
                    </div>
                  </button>
                  <button 
                    onClick={toggleListen}
                    disabled={isLoading}
                    title="Speak Command"
                    className={`p-2.5 rounded-full transition-colors ${isListening ? 'bg-rose-500/20 text-rose-500 animate-pulse' : 'text-[#B8AFA8] hover:bg-[#E2DAD2]/60 dark:hover:bg-white/10 dark:text-[#B8AFA8] dark:hover:text-[#E2DAD2]'}`}
                  >
                    <Mic size={18} />
                  </button>
                  <button 
                    className="bg-[#3A3838] hover:bg-[#1E1C1C] dark:bg-[#E2DAD2] dark:hover:bg-white text-white dark:text-[#1E1C1C] rounded-full w-10 h-10 flex items-center justify-center transition-all disabled:opacity-30 disabled:cursor-not-allowed shrink-0 ml-1 active:scale-95 shadow-sm"
                    onClick={() => handleSend()} 
                    disabled={!input.trim() || isLoading}
                  >
                    <Send size={16} className="translate-y-[1px] translate-x-[1px]" />
                  </button>
              </div>
            </div>
          )}

        </div>
      </div>
      
      {/* Live Artifact Panel */}
      <AnimatePresence>
      {activeArtifact && (
         <motion.div 
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: "50%", opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            className="h-full bg-white dark:bg-[#1E1C1C] flex flex-col shrink-0 overflow-hidden relative shadow-2xl z-40 border-l border-[#E2DAD2] dark:border-[#3A3838]"
         >
            <div className="p-4 border-b border-[#E2DAD2] dark:border-[#3A3838] bg-[#EDE8E2] dark:bg-[#1E1C1C]/40 flex justify-between items-center shrink-0">
               <div className="font-semibold text-[#3A3838] dark:text-[#E2DAD2] flex items-center gap-2.5 text-sm tracking-wide">
                  <MonitorPlay size={16} className="text-emerald-500" /> 
                  Active UI Environment
               </div>
               <button onClick={() => setActiveArtifact(null)} className="text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2] hover:bg-white dark:hover:bg-[#2A2828] p-1.5 rounded-lg transition-colors border border-transparent hover:border-[#E2DAD2] dark:hover:border-[#3A3838]">
                 <X size={16} />
               </button>
            </div>
            <div className="flex-1 w-full h-full bg-white relative">
               <iframe 
                  srcDoc={`
                    <!DOCTYPE html>
                    <html>
                    <head>
                       <meta charset="utf-8">
                       <meta name="viewport" content="width=device-width, initial-scale=1">
                    </head>
                    <body>
                       ${activeArtifact}
                    </body>
                    </html>
                  `}
                  className="w-full h-full border-none bg-white absolute inset-0"
                  sandbox="allow-scripts allow-modals allow-forms allow-popups allow-same-origin"
                  title="Live Preview"
               />
            </div>
         </motion.div>
      )}
      </AnimatePresence>

      {/* Dynamic Logs Sidebar for Chat (hidden if Artifact is open) */}
      {!activeArtifact && showLogs && (
         <div className={`w-[320px] lg:w-[400px] flex flex-col bg-[#161922] border-l border-emerald-500/10 shadow-[-10px_0_30px_rgba(0,0,0,0.5)] shrink-0 h-full hidden xl:flex transition-all duration-300 z-40 ${zenMode ? 'rounded-r-3xl' : ''}`}>
            <div className="p-5 border-b border-white/5 flex items-center justify-between shadow-sm bg-[#121614]/80">
              <div className="font-semibold flex items-center gap-2 text-sm text-emerald-400 tracking-wide">
                <Brain size={16} /> Advanced Tool Telemetry
              </div>
              <button onClick={() => setShowLogs(false)} className="text-[#B8AFA8] hover:text-white">
                 <X size={16} />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-4 font-mono text-xs flex flex-col gap-3 custom-scrollbar">
              {terminalLogs.length === 0 ? (
                 <div className="text-[#3A3838]/80 italic text-center mt-10">No tool telemetry recorded yet...</div>
              ) : (
                 terminalLogs.map((log, i) => (
                   <motion.div 
                     initial={{ opacity: 0, x: 10 }}
                     animate={{ opacity: 1, x: 0 }}
                     key={i} 
                     className="bg-[#0E1117] p-3 rounded-lg border border-white/5 flex flex-col gap-1.5"
                   >
                     <div className="text-emerald-500 font-semibold truncate hover:text-clip hover:whitespace-normal transition-all" title={JSON.stringify(log.args)}>$&gt; {log.tool}(...)</div>
                     <div className="text-emerald-300/80 leading-relaxed max-h-[150px] overflow-y-auto custom-scrollbar whitespace-pre-wrap">
                       {log.output}
                     </div>
                   </motion.div>
                 ))
              )}
              <div ref={terminalEndRef} />
            </div>
          </div>
      )}
    </div>
  );
}
