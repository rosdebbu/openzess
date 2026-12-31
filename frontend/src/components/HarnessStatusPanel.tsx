import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, CheckCircle2, Layers, RefreshCw, Wrench } from 'lucide-react';
import {
  fetchHarnessManifest,
  fetchHarnessStatus,
  type HarnessManifestResponse,
  type HarnessStatusResponse,
} from '../api/harness';
import ToolManifestList from './ToolManifestList';

export default function HarnessStatusPanel() {
  const [status, setStatus] = useState<HarnessStatusResponse | null>(null);
  const [manifest, setManifest] = useState<HarnessManifestResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statusData, manifestData] = await Promise.all([
        fetchHarnessStatus(),
        fetchHarnessManifest(),
      ]);
      setStatus(statusData);
      setManifest(manifestData);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load harness status.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    Promise.all([fetchHarnessStatus(), fetchHarnessManifest()])
      .then(([statusData, manifestData]) => {
        if (!active) return;
        setStatus(statusData);
        setManifest(manifestData);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : 'Failed to load harness status.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const pluginErrorCount = status ? Object.keys(status.plugins.errors).length : 0;

  return (
    <div className="rounded-2xl border border-[#E2DAD2] dark:border-[#3A3838] bg-white/80 dark:bg-[#1E1C1C] p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Activity size={18} className="text-brand" />
          <h2 className="text-base font-semibold text-[#3A3838] dark:text-[#E2DAD2]">
            Harness Runtime Status
          </h2>
        </div>
        <button
          type="button"
          aria-label="Refresh harness status"
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] px-3 py-1.5 text-xs font-medium text-[#3A3838] dark:text-[#E2DAD2] hover:bg-[#EDE8E2] dark:hover:bg-[#2A2828] disabled:opacity-50"
        >
          <RefreshCw size={12} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-500">
          <AlertTriangle size={14} />
          <span>{error}</span>
        </div>
      )}

      {status && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4">
          <div className="rounded-xl bg-[#EDE8E2]/60 dark:bg-[#2A2828]/60 p-3">
            <div className="flex items-center gap-1.5 text-xs text-[#B8AFA8] mb-1">
              <Layers size={12} /> Active Modules
            </div>
            <div className="text-xl font-bold text-[#3A3838] dark:text-[#E2DAD2]">
              {status.modules.length}
            </div>
          </div>
          <div className="rounded-xl bg-[#EDE8E2]/60 dark:bg-[#2A2828]/60 p-3">
            <div className="flex items-center gap-1.5 text-xs text-[#B8AFA8] mb-1">
              <Wrench size={12} /> Plugin Tools
            </div>
            <div className="text-xl font-bold text-[#3A3838] dark:text-[#E2DAD2]">
              {manifest?.count ?? status.plugins.tool_count}
            </div>
          </div>
          <div className="rounded-xl bg-[#EDE8E2]/60 dark:bg-[#2A2828]/60 p-3">
            <div className="flex items-center gap-1.5 text-xs text-[#B8AFA8] mb-1">
              {pluginErrorCount === 0 ? (
                <CheckCircle2 size={12} className="text-emerald-500" />
              ) : (
                <AlertTriangle size={12} className="text-amber-500" />
              )}
              Load Errors
            </div>
            <div className="text-xl font-bold text-[#3A3838] dark:text-[#E2DAD2]">
              {pluginErrorCount}
            </div>
          </div>
        </div>
      )}

      {status && status.modules.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-4">
          {status.modules.map((mod) => (
            <span
              key={mod}
              className="rounded-md border border-[#E2DAD2] dark:border-[#3A3838] bg-[#EDE8E2]/50 dark:bg-[#2A2828] px-2 py-0.5 font-mono text-[11px] text-[#3A3838]/80 dark:text-[#E2DAD2]/80"
            >
              {mod}
            </span>
          ))}
        </div>
      )}

      <div className="border-t border-[#E2DAD2] dark:border-[#3A3838] pt-4">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-[#B8AFA8] mb-2">
          Dynamic Tool Manifest
        </h3>
        <ToolManifestList />
      </div>
    </div>
  );
}
