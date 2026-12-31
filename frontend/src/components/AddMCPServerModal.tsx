import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Server, Terminal } from 'lucide-react';
import { useToast } from '../contexts/ToastContext';

export interface AddMCPServerPayload {
  id: string;
  name: string;
  command: string;
  args: string[];
  transport: string;
  url: string;
  env?: Record<string, string>;
  headers?: Record<string, string>;
}

interface AddMCPServerModalProps {
  isOpen: boolean;
  onClose: () => void;
  onAdd: (serverData: AddMCPServerPayload) => Promise<void>;
}

export default function AddMCPServerModal({ isOpen, onClose, onAdd }: AddMCPServerModalProps) {
  const { showToast } = useToast();
  const [name, setName] = useState('');
  const [command, setCommand] = useState('npx');
  const [argsStr, setArgsStr] = useState('-y @modelcontextprotocol/server-postgres postgresql://localhost/mydb');
  const [transport, setTransport] = useState('stdio');
  const [url, setUrl] = useState('');
  const [envStr, setEnvStr] = useState('');
  const [headersStr, setHeadersStr] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // "KEY=value" per line → object (env); "Key: value" per line → object (headers)
  const parseKeyValue = (str: string, sep: string): Record<string, string> | undefined => {
    const out: Record<string, string> = {};
    str.split('\n').forEach(line => {
      const t = line.trim();
      if (!t) return;
      const idx = t.indexOf(sep);
      if (idx <= 0) return;
      const k = t.slice(0, idx).trim();
      const v = t.slice(idx + sep.length).trim();
      if (k) out[k] = v;
    });
    return Object.keys(out).length ? out : undefined;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || (transport === 'stdio' && !command)) {
      showToast(transport === 'stdio' ? 'Name and Command are required' : 'Name is required', 'error');
      return;
    }
    if (transport !== 'stdio' && !url) {
      showToast('Server URL is required for remote transports', 'error');
      return;
    }
    
    setIsSubmitting(true);
    try {
      const id = name.toLowerCase().replace(/[^a-z0-9]/g, '-');
      // Simple arg splitting handling quotes roughly
      const argsArray = argsStr.match(/(?:[^\s"]+|"[^"]*")+/g) || [];
      const cleanArgs = argsArray.map(a => a.replace(/^"|"$/g, ''));
      
      await onAdd({
        id,
        name,
        command: transport === 'stdio' ? command : '',
        args: cleanArgs,
        transport,
        url: transport === 'stdio' ? '' : url,
        env: parseKeyValue(envStr, '='),
        headers: parseKeyValue(headersStr, ':')
      });
      
      showToast(`${name} server configuration added successfully!`, 'success');
      onClose();
      // reset forms
      setName('');
      setCommand('npx');
      setArgsStr('');
      setTransport('stdio');
      setUrl('');
      setEnvStr('');
      setHeadersStr('');
    } catch {
      showToast('Failed to add custom server', 'error');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="add-mcp-modal-title"
          className="fixed inset-0 z-[60] flex items-center justify-center p-4"
        >
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
            onClick={onClose}
          />
          <motion.div
            initial={{ y: 20, opacity: 0, scale: 0.95 }}
            animate={{ y: 0, opacity: 1, scale: 1 }}
            exit={{ y: 20, opacity: 0, scale: 0.95 }}
            className="relative w-full max-w-lg bg-white dark:bg-[#1E1C1C] border border-[#E2DAD2] dark:border-border rounded-2xl shadow-2xl p-6"
          >
            <div className="flex items-center justify-between mb-6">
              <h2 id="add-mcp-modal-title" className="text-xl font-semibold flex items-center gap-2 text-[#3A3838] dark:text-[#E2DAD2]">
                <Server size={20} className="text-brand" /> Add Custom Protocol
              </h2>
              <button 
                type="button"
                aria-label="Close add server dialog"
                onClick={onClose}
                className="text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2] transition-colors"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="flex flex-col gap-4">
              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">Server Alias (Name)</label>
                <input
                  type="text"
                  placeholder="e.g. My Local Database"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 focus:outline-none focus:border-brand transition-colors"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">Transport</label>
                <select
                  value={transport}
                  onChange={e => setTransport(e.target.value)}
                  className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 focus:outline-none focus:border-brand transition-colors"
                >
                  <option value="stdio">stdio — local process (npx, python, docker)</option>
                  <option value="sse">SSE — remote server endpoint</option>
                  <option value="streamable_http">Streamable HTTP — remote server endpoint</option>
                </select>
              </div>

              {transport === 'stdio' && (
              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">Command</label>
                <input
                  type="text"
                  placeholder="e.g. npx, python, docker"
                  value={command}
                  onChange={e => setCommand(e.target.value)}
                  className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 focus:outline-none focus:border-brand transition-colors"
                />
              </div>
              )}

              {transport === 'stdio' && (
              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">Arguments (Space separated)</label>
                <div className="relative">
                  <Terminal size={16} className="absolute left-3 top-3.5 text-[#B8AFA8]" />
                  <input
                    type="text"
                    placeholder="-y @modelcontextprotocol/server-postgres"
                    value={argsStr}
                    onChange={e => setArgsStr(e.target.value)}
                    className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 pl-10 focus:outline-none focus:border-brand transition-colors font-mono text-sm"
                  />
                </div>
              </div>
              )}

              {transport !== 'stdio' && (
              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">Server URL</label>
                <input
                  type="text"
                  placeholder="https://example.com/mcp"
                  value={url}
                  onChange={e => setUrl(e.target.value)}
                  className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 focus:outline-none focus:border-brand transition-colors font-mono text-sm"
                />
              </div>
              )}

              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">Env Variables (optional — KEY=value per line)</label>
                <textarea
                  placeholder={'API_KEY=xyz123\nDEBUG=1'}
                  value={envStr}
                  onChange={e => setEnvStr(e.target.value)}
                  rows={2}
                  className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 focus:outline-none focus:border-brand transition-colors font-mono text-sm resize-none"
                />
              </div>

              {transport !== 'stdio' && (
              <div>
                <label className="block text-sm font-medium mb-1.5 text-[#3A3838] dark:text-[#E2DAD2]">HTTP Headers (optional — Key: value per line)</label>
                <textarea
                  placeholder={'Authorization: Bearer xyz123\nX-Api-Key: abc'}
                  value={headersStr}
                  onChange={e => setHeadersStr(e.target.value)}
                  rows={2}
                  className="w-full bg-[#EDE8E2] dark:bg-surface border border-[#E2DAD2] dark:border-border rounded-xl p-3 focus:outline-none focus:border-brand transition-colors font-mono text-sm resize-none"
                />
              </div>
              )}

              <div className="mt-4 flex gap-3">
                <button
                  type="button"
                  onClick={onClose}
                  className="flex-1 py-3 bg-[#EDE8E2] dark:bg-[#2A2828] hover:bg-[#E2DAD2] dark:hover:bg-[#3A3838] text-[#3A3838] dark:text-[#E2DAD2] rounded-xl font-medium transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="flex-1 py-3 bg-brand hover:bg-brand-hover text-white rounded-xl font-medium transition-colors shadow-lg shadow-brand/20 disabled:opacity-50"
                >
                  {isSubmitting ? 'Connecting...' : 'Connect Server'}
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
