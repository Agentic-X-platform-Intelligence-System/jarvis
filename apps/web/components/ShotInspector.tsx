'use client';

import { useState } from 'react';
import type { CatalogEntry, StudioNode, Workspace } from '../lib/studio';
import { providerLabel } from '../lib/studio';
import { AssetPreview } from './AssetPreview';
import { Icon } from './Icons';

export function ShotInspector({ node, workspace, token, catalog, onPropose, onGenerate, onUpload }: {
  node: StudioNode; workspace: Workspace; token: string; catalog: CatalogEntry[];
  onPropose: (title: string, content: string, rationale: string) => void;
  onGenerate: (provider: string, model: string, duration: number, prompt: string, source: string) => void;
  onUpload: (file: File) => void;
}) {
  const [tab, setTab] = useState<'details' | 'generate'>('details');
  const [title, setTitle] = useState(node.title);
  const [content, setContent] = useState(node.content);
  const [rationale, setRationale] = useState('');
  const [modelIndex, setModelIndex] = useState(0);
  const [duration, setDuration] = useState(catalog[0]?.durations[0] ?? 5);
  const [prompt, setPrompt] = useState(node.content);
  const [sourceId, setSourceId] = useState('');
  const chosen = catalog[modelIndex];
  const sources = workspace.assets.filter(a => ['image/png', 'image/jpeg'].includes(a.mime) && a.name !== 'Simulated preview');
  const source = sourceId || sources[0]?.id || '';
  const assets = workspace.assets.filter(a => a.node_id === node.id);
  const parent = workspace.nodes.find(n => n.id === node.parent_id);
  return <aside className="inspector">
    <div className="panel-heading"><span className="eyebrow">Inspector</span><Icon name="layers" /></div>
    <div className="inspector-title">
      <span className={'type-chip ' + node.kind}>{node.kind}</span>
      <h2>{node.title}</h2>
      <p>{parent?.title ?? workspace.project.title}</p>
    </div>
    {node.kind === 'shot' && assets[assets.length - 1] && <div className="inspector-preview">
      <AssetPreview token={token} asset={assets[assets.length - 1]} />
    </div>}
    {node.kind === 'shot' && <div className="tabs">
      <button className={tab === 'details' ? 'active' : ''} onClick={() => setTab('details')}>Details</button>
      <button className={tab === 'generate' ? 'active' : ''} onClick={() => setTab('generate')}>Generate</button>
    </div>}
    {tab === 'details' ? <form className="inspector-form" onSubmit={e => {
      e.preventDefault(); onPropose(title, content, rationale);
    }}>
      <label>Title<input value={title} onChange={e => setTitle(e.target.value)} required maxLength={160} /></label>
      <label>Creative brief<textarea value={content} onChange={e => setContent(e.target.value)} rows={4} maxLength={12000} /></label>
      <label>Reason for change<input value={rationale} onChange={e => setRationale(e.target.value)}
        placeholder="Explain your revision" required maxLength={4000} /></label>
      <button className="button primary" type="submit">Submit proposal <Icon name="arrow" size={16}/></button>
      <p className="hint"><Icon name="lock" size={14}/> Changes need approval.</p>
    </form> : <form className="inspector-form" onSubmit={e => {
      e.preventDefault(); if (chosen && source) onGenerate(chosen.provider, chosen.model, duration, prompt, source);
    }}>
      <label>Provider / model<select value={modelIndex} onChange={e => {
        const index = Number(e.target.value); setModelIndex(index); setDuration(catalog[index].durations[0]);
      }}>{catalog.map((c, i) => <option key={c.provider + c.model} value={i}>{providerLabel(c.provider)} · {c.model}</option>)}</select></label>
      <label>Duration<select value={duration} onChange={e => setDuration(Number(e.target.value))}>
        {chosen?.durations.map(d => <option key={d} value={d}>{d} seconds</option>)}
      </select></label>
      <label>Reference image<select value={source} onChange={e => setSourceId(e.target.value)} required>
        {!sources.length && <option value="">Import a PNG or JPEG first</option>}
        {sources.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select></label>
      <label>Motion prompt<textarea value={prompt} onChange={e => setPrompt(e.target.value)} required maxLength={4000} rows={3}/></label>
      <button className="button primary" type="submit" disabled={!chosen || !source}><Icon name="spark" size={16}/> Simulate generation</button>
      <p className="hint">Offline preview only. No provider calls or charges.</p>
    </form>}
    {node.kind === 'shot' && <label className="upload-link"><Icon name="upload" size={15}/> Import local asset
      <input type="file" accept="image/png,image/jpeg,image/webp,video/mp4,video/webm" onChange={e => {
        const file = e.target.files?.[0]; if (file) onUpload(file); e.target.value = '';
      }} />
    </label>}
  </aside>;
}
