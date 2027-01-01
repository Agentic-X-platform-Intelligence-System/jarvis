export type Project = { id: string; title: string; version: number; created_at: string };
export type StudioNode = {
  id: string; project_id: string; kind: 'scene' | 'shot'; parent_id: string;
  title: string; content: string; x: number; y: number;
};
export type Proposal = {
  id: string; node_id: string; title: string; content: string; rationale: string;
  actor: string; base_version: number; status: string; created_at: string; evidence_refs: string;
};
export type StudioEvent = { id: string; action: string; actor: string; version: number; detail: string; created_at: string };
export type Asset = { id: string; node_id: string; mime: string; name: string };
export type Job = { id: string; node_id: string; provider: string; model: string; duration: number; prompt: string; status: string; asset_id: string };
export type CatalogEntry = { provider: string; model: string; durations: number[] };
export type Workspace = {
  project: Project; nodes: StudioNode[]; proposals: Proposal[]; events: StudioEvent[]; assets: Asset[]; jobs: Job[];
};

export async function request<T>(token: string, path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch('/api/studio' + path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options.headers, Authorization: 'Bearer ' + token },
    cache: 'no-store',
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Request failed (' + response.status + ')');
  }
  return response.json() as Promise<T>;
}

export function post<T>(token: string, path: string, body: unknown): Promise<T> {
  return request<T>(token, path, { method: 'POST', body: JSON.stringify(body) });
}

export async function assetBlob(token: string, id: string): Promise<Blob> {
  const response = await fetch('/api/studio/assets/' + id, { headers: { Authorization: 'Bearer ' + token } });
  if (!response.ok) throw new Error('Asset could not be loaded');
  return response.blob();
}

export function providerLabel(provider: string): string {
  return ({ runway: 'Runway', google: 'Google Veo', fal: 'fal gateway' } as Record<string, string>)[provider] ?? provider;
}
