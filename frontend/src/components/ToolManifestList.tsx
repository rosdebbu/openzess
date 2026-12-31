import { useEffect, useState } from 'react';
import { Wrench } from 'lucide-react';
import { fetchHarnessManifest, type ToolManifestEntry } from '../api/harness';

export default function ToolManifestList() {
  const [tools, setTools] = useState<ToolManifestEntry[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchHarnessManifest()
      .then((res) => {
        if (active) setTools(res.tools || []);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load tool manifest.');
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) {
    return <p className="text-xs text-rose-500">{error}</p>;
  }

  if (tools.length === 0) {
    return <p className="text-xs text-[#B8AFA8]">No dynamic plugin tools registered.</p>;
  }

  return (
    <div className="space-y-2">
      {tools.map((tool) => (
        <div
          key={tool.name}
          className="rounded-xl border border-[#E2DAD2] dark:border-[#3A3838] bg-white/60 dark:bg-[#1E1C1C] p-3"
        >
          <div className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-1.5 font-mono text-xs font-semibold text-[#3A3838] dark:text-[#E2DAD2]">
              <Wrench size={12} className="text-brand" />
              {tool.name}
            </span>
            <span className="rounded bg-[#EDE8E2] dark:bg-[#2A2828] px-1.5 py-0.5 font-mono text-[10px] text-[#B8AFA8]">
              {tool.source}
            </span>
          </div>
          {tool.description && (
            <p className="mt-1 text-xs text-[#3A3838]/75 dark:text-[#B8AFA8]">{tool.description}</p>
          )}
        </div>
      ))}
    </div>
  );
}
