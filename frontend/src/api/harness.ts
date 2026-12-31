import axios from 'axios';

const API_BASE = 'http://localhost:8000';

export interface PluginDiagnostics {
  loaded_plugins: string[];
  tool_count: number;
  tools: Record<string, string>;
  errors: Record<string, string>;
}

export interface HarnessStatusResponse {
  plugins: PluginDiagnostics;
  modules: string[];
}

export interface ToolManifestEntry {
  name: string;
  description: string;
  source: string;
  required: string[];
}

export interface HarnessManifestResponse {
  count: number;
  tools: ToolManifestEntry[];
}

export async function fetchHarnessStatus(): Promise<HarnessStatusResponse> {
  const res = await axios.get<HarnessStatusResponse>(`${API_BASE}/api/harness/status`);
  return res.data;
}

export async function fetchHarnessManifest(): Promise<HarnessManifestResponse> {
  const res = await axios.get<HarnessManifestResponse>(`${API_BASE}/api/harness/manifest`);
  return res.data;
}

export async function fetchPluginDiagnostics(): Promise<PluginDiagnostics> {
  const res = await axios.get<PluginDiagnostics>(`${API_BASE}/api/plugins/diagnostics`);
  return res.data;
}
