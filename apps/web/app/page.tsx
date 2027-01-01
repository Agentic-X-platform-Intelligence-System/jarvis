'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { BrandMark, Icon } from '../components/Icons';
import { ProjectMap } from '../components/ProjectMap';
import { ShotInspector } from '../components/ShotInspector';
import { AssetPreview } from '../components/AssetPreview';
import { request, post, providerLabel, type Project, type Workspace, type CatalogEntry, type StudioNode } from '../lib/studio';

type View = 'map' | 'film' | 'check' | 'activity';
const navigation: { id: View; label: string }[] = [
  { id: 'map', label: 'Project map' }, { id: 'film', label: 'Storyboard' },
  { id: 'check', label: 'Approvals' }, { id: 'activity', label: 'Activity' },
];

export default function Studio() {
  const [token, setToken] = useState('');
  const [tokenInput, setTokenInput] = useState('');
  const [projects, setProjects] = useState<Project[]>([]);
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [catalog, setCatalog] = useState<CatalogEntry[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [view, setView] = useState<View>('map');
  const [modal, setModal] = useState<'project' | 'scene' | 'shot' | 'agent' | null>(null);
  const [agentToken, setAgentToken] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);

  const loadWorkspace = useCallback(async (key: string, id: string, reset = false) => {
    const data = await request<Workspace>(key, '/projects/' + id);
    setWorkspace(data);
    if (reset) setSelected(data.nodes.find(n => n.kind === 'shot')?.id ?? data.nodes[0]?.id ?? id);
    setProjects(current => current.map(p => p.id === id ? data.project : p));
  }, []);

  const connect = useCallback(async (key: string) => {
    const [list, models] = await Promise.all([
      request<Project[]>(key, '/projects'), request<CatalogEntry[]>(key, '/catalog'),
    ]);
    setProjects(list); setCatalog(models);
    if (list[0]) await loadWorkspace(key, list[0].id, true);
    else setWorkspace(null);
    setToken(key); sessionStorage.setItem('axis-studio-token', key);
  }, [loadWorkspace]);

  useEffect(() => {
    const saved = sessionStorage.getItem('axis-studio-token');
    if (saved) connect(saved).catch(() => sessionStorage.removeItem('axis-studio-token')).finally(() => setReady(true));
    else setReady(true);
  }, [connect]);

  async function run(action: () => Promise<void>, message = '') {
    setBusy(true); setError(''); setNotice('');
    try { await action(); if (message) setNotice(message); }
    catch (e) { setError(e instanceof Error ? e.message : 'Something went wrong'); }
    finally { setBusy(false); }
  }
  const pid = workspace?.project.id;
  const refresh = async () => { if (pid) await loadWorkspace(token, pid); };
  const node = workspace?.nodes.find(n => n.id === selected);
  const pending = workspace?.proposals.filter(p => p.status === 'pending') ?? [];
  async function switchProject(id: string) {
    await loadWorkspace(token, id, true); setView('map');
  }
  async function addProject(title: string) {
    const project = await post<Project>(token, '/projects', { title });
    setProjects(p => [project, ...p]); await switchProject(project.id); setModal(null);
  }
  async function seed() {
    const project = await post<Project>(token, '/demo', {});
    setProjects(p => [project, ...p]); await switchProject(project.id);
  }
  async function addNode(form: FormData) {
    if (!pid || (modal !== 'scene' && modal !== 'shot')) return;
    const kind = modal;
    const added = await post<StudioNode>(token, '/projects/' + pid + '/nodes', {
      kind, title: form.get('title'), content: form.get('content'),
      parent_id: kind === 'scene' ? pid : form.get('parent'),
      x: kind === 'scene' ? 250 : 530,
      y: (workspace?.nodes.filter(n => n.kind === kind).length ?? 0) * 145,
    });
    await refresh(); setSelected(added.id); setModal(null); setView('map');
  }
  async function propose(title: string, content: string, rationale: string) {
    if (!pid || !node || !workspace) return;
    await post(token, '/projects/' + pid + '/proposals', {
      node_id: node.id, title, content, rationale, base_version: workspace.project.version,
    });
    await refresh();
  }
  async function generate(provider: string, model: string, duration: number, prompt: string, source: string) {
    if (!pid || !node) return;
    await post(token, '/projects/' + pid + '/generations', {
      node_id: node.id, provider, model, duration, prompt, source_asset_id: source,
    });
    await refresh();
  }
  async function upload(file: File) {
    if (!pid || !node) return;
    await request(token, '/projects/' + pid + '/nodes/' + node.id + '/assets?name=' + encodeURIComponent(file.name), {
      method: 'POST', body: file, headers: { 'Content-Type': file.type },
    });
    await refresh();
  }
  function disconnect() {
    sessionStorage.removeItem('axis-studio-token'); setToken(''); setTokenInput('');
    setProjects([]); setWorkspace(null); setError(''); setNotice('');
  }
  if (!ready) return <div className="connection-screen">Opening workspace…</div>;
  if (!token) return <main className="connection-screen">
    <div className="connect-card">
      <div className="connect-brand"><BrandMark/><span>AXIS STUDIO</span></div>
      <div className="eyebrow">Local creative workspace</div>
      <h1>Connect to your studio</h1>
      <p>Start the local API, then enter the founder token from <code>.axis-studio/founder-token</code>.</p>
      <form onSubmit={e => { e.preventDefault(); void run(() => connect(tokenInput.trim())); }}>
        <label>Founder token<input type="password" value={tokenInput} onChange={e => setTokenInput(e.target.value)} required autoComplete="off"/></label>
        <button className="button primary" disabled={busy}>Connect workspace <Icon name="arrow" size={16}/></button>
      </form>
      {error && <p role="alert" className="error-text">{error}</p>}
    </div>
  </main>;

  return <div className="studio-shell">
    <aside className="sidebar">
      <div className="brand"><BrandMark/><div><strong>AXIS</strong><span>STUDIO</span></div></div>
      <div className="side-label">Workspace</div>
      <nav aria-label="Workspace navigation">{navigation.map(item =>
        <button key={item.id} className={'nav-item ' + (view === item.id ? 'active' : '')} onClick={() => setView(item.id)}>
          <Icon name={item.id}/><span>{item.label}</span>
          {item.id === 'check' && pending.length > 0 && <b className="count">{pending.length}</b>}
        </button>)}</nav>
      <div className="sidebar-bottom">
        <div className="local-badge"><span className="status-dot"/>Local workspace</div>
        <button className="disconnect" onClick={disconnect}>Disconnect session</button>
      </div>
    </aside>
    <main className="main-content">
      <header className="topbar">
        <div className="breadcrumb">Workspace <span>/</span> <strong>{navigation.find(n => n.id === view)?.label}</strong></div>
        <div className="top-actions">
          {projects.length > 0 && <select aria-label="Select project" value={pid ?? ''} onChange={e => void run(() => switchProject(e.target.value))}>
            {projects.map(p => <option key={p.id} value={p.id}>{p.title}</option>)}
          </select>}
          {workspace && <button className="button subtle" disabled={busy} onClick={() => void run(refresh, 'Workspace refreshed')}>Refresh</button>}
          <button className="button subtle" onClick={() => setModal('project')}><Icon name="plus" size={16}/> New project</button>
        </div>
      </header>
      <div className="content-wrap">
        {error && <div role="alert" className="message error-text">{error}<button onClick={() => setError('')}>Dismiss</button></div>}
        {notice && <div role="status" className="message">{notice}<button onClick={() => setNotice('')}>Dismiss</button></div>}
        {!workspace ? <section className="empty-state">
          <div className="eyebrow">Creative workspace</div><h1>Start your first project</h1>
          <p>Create a project or explore the offline observatory pilot.</p>
          <button className="button primary" disabled={busy} onClick={() => void run(seed, 'Pilot project created')}>Open demo pilot</button>
        </section> : <>
          <section className={'project-hero ' + (workspace.project.title === 'The Last Observatory' ? 'observatory' : '')}>
            <div className="hero-content">
              <div className="eyebrow accent"><span className="tiny-line"/> Creative project</div>
              <h1>{workspace.project.title}</h1>
              <p>Develop your story, connect shots and review creative decisions.</p>
              <div className="hero-stats">
                <span><Icon name="layers" size={15}/> {workspace.nodes.filter(n => n.kind === 'scene').length} scenes</span>
                <span><Icon name="film" size={15}/> {workspace.nodes.filter(n => n.kind === 'shot').length} shots</span>
                <span><Icon name="lock" size={15}/> Context v{workspace.project.version}</span>
              </div>
            </div>
          </section>
          {view === 'map' && <section className="workspace-section">
            <div className="section-heading"><div><div className="eyebrow">Creative structure</div><h2>Project map</h2></div>
              <div className="section-actions">
                <button className="button subtle" onClick={() => setModal('scene')}><Icon name="plus" size={15}/> Scene</button>
                <button className="button subtle" disabled={!workspace.nodes.some(n => n.kind === 'scene')} onClick={() => setModal('shot')}><Icon name="plus" size={15}/> Shot</button>
              </div>
            </div>
            <div className="workspace-grid">
              <div className="map-panel">
                <div className="map-toolbar"><span><Icon name="map" size={15}/> Story graph</span><small>Drag to arrange</small></div>
                <div className="map-canvas"><ProjectMap key={pid} workspace={workspace} selected={selected} onSelect={setSelected}
                  onLayout={(id, x, y) => void run(async () => {
                    await request(token, '/projects/' + pid + '/layout', { method: 'PATCH', body: JSON.stringify([{ id, x, y }]) });
                    await refresh();
                  })}
                  onRelink={(id, parent_id) => {
                    if (window.confirm('Update the parent of this node?')) void run(async () => {
                      await request(token, '/projects/' + pid + '/nodes/' + id + '/parent', { method: 'PATCH', body: JSON.stringify({ parent_id }) });
                      await refresh();
                    }, 'Node relationship updated');
                  }}/></div>
                <div className="map-legend"><span><i className="legend project"/> Project</span><span><i className="legend scene"/> Scene</span><span><i className="legend shot"/> Shot</span></div>
              </div>
              {node ? <ShotInspector key={node.id + ':' + workspace.project.version} node={node} workspace={workspace} token={token} catalog={catalog}
                onPropose={(a,b,c) => void run(() => propose(a,b,c), 'Proposal submitted for review')}
                onGenerate={(a,b,c,d,e) => void run(() => generate(a,b,c,d,e), 'Offline preview created')}
                onUpload={file => void run(() => upload(file), 'Asset imported')}/>
                : <aside className="inspector"><div className="panel-heading"><span className="eyebrow">Inspector</span></div><p className="inspector-empty">Select a scene or shot to inspect its creative brief.</p></aside>}
            </div>
          </section>}
          {view === 'film' && <section className="workspace-section">
            <div className="section-heading"><div><div className="eyebrow">Shot library</div><h2>Storyboard</h2></div>
              <button className="button subtle" disabled={!workspace.nodes.some(n => n.kind === 'scene')} onClick={() => setModal('shot')}><Icon name="plus" size={15}/> Shot</button>
            </div>
            <div className="shot-grid">{workspace.nodes.filter(n => n.kind === 'shot').map((n, i) => {
              const asset = workspace.assets.filter(a => a.node_id === n.id).at(-1);
              return <button className="shot-card" key={n.id} onClick={() => { setSelected(n.id); setView('map'); }}>
                {asset ? <AssetPreview token={token} asset={asset}/> : <div className="asset-placeholder"><Icon name="film" size={28}/></div>}
                <div><span className="eyebrow">Shot {String(i + 1).padStart(2, '0')}</span><h3>{n.title}</h3><p>{n.content}</p></div>
              </button>;
            })}</div>
            {!workspace.nodes.some(n => n.kind === 'shot') && <p className="empty-note">Add a scene and shot from the project map to start your storyboard.</p>}
          </section>}
          {view === 'check' && <section className="workspace-section">
            <div className="section-heading"><div><div className="eyebrow">Human review</div><h2>Approval inbox</h2></div></div>
            {workspace.proposals.length === 0 && <p className="empty-note">No proposals yet. Submit a revision from the inspector or through an authorized agent.</p>}
            <div className="review-list">{workspace.proposals.map(p => {
              const current = workspace.nodes.find(n => n.id === p.node_id);
              const stale = p.base_version !== workspace.project.version;
              return <article className="review-card" key={p.id}>
                <div className="review-head"><span className={'type-chip ' + p.status}>{p.status}</span><small>{p.actor} · v{p.base_version}</small></div>
                <h3>{p.title}</h3><p>{p.rationale}</p>
                <div className="comparison"><div><span className="eyebrow">Current</span><strong>{current?.title}</strong><p>{current?.content}</p></div>
                  <div><span className="eyebrow">Proposed</span><strong>{p.title}</strong><p>{p.content}</p></div></div>
                {p.status === 'pending' && <div className="review-actions">
                  {stale && <span className="error-text">Context changed. Reject and resubmit.</span>}
                  {[true, false].map(approve => <button key={String(approve)} disabled={busy || (approve && stale)}
                    className={'button ' + (approve ? 'primary' : 'subtle')} onClick={() => void run(async () => {
                      await post(token, '/proposals/' + p.id + '/review', { approve }); await refresh();
                    }, approve ? 'Proposal approved' : 'Proposal rejected')}>{approve ? 'Approve' : 'Reject'}</button>)}
                </div>}
              </article>;
            })}</div>
          </section>}
          {view === 'activity' && <section className="workspace-section">
            <div className="section-heading"><div><div className="eyebrow">Project memory</div><h2>Activity history</h2></div>
              <button className="button subtle" onClick={() => { setAgentToken(''); setModal('agent'); }}><Icon name="lock" size={15}/> Agent access</button>
            </div>
            <div className="event-list">{[...workspace.events].reverse().map(event => <div className="event" key={event.id}>
              <span className="event-icon"><Icon name="activity" size={17}/></span><div><strong>{event.action}</strong>
                <p>{event.actor} · {event.detail}</p></div><small>v{event.version} · {new Date(event.created_at).toLocaleString()}</small>
            </div>)}</div>
          </section>}
        </>}
        <footer className="workspace-footer"><span><span className="status-dot"/> Offline generation mode</span><span>AXIS Studio · Local MVP</span></footer>
      </div>
    </main>
    {modal && <div className="modal-backdrop" onMouseDown={e => { if (e.target === e.currentTarget) setModal(null); }}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={'Create ' + modal}>
        <div className="modal-head"><h2>{modal === 'agent' ? 'Agent access' : 'New ' + modal}</h2>
          <button className="button subtle" onClick={() => setModal(null)}>Close</button></div>
        {modal === 'agent' ? <>
          <p>Grant a project-scoped token for context retrieval and proposals. The token is shown once.</p>
          {agentToken ? <textarea readOnly value={agentToken} rows={3}/> : <form onSubmit={e => {
            e.preventDefault(); const form = new FormData(e.currentTarget);
            void run(async () => {
              const result = await post<{ token: string }>(token, '/projects/' + pid + '/agent-tokens', { actor: form.get('actor') });
              setAgentToken(result.token); await refresh();
            });
          }}><label>Agent name<input name="actor" defaultValue="Codex" required maxLength={100}/></label>
            <button className="button primary" disabled={busy}>Issue token</button></form>}
          <button className="button subtle" disabled={busy} onClick={() => {
            if (window.confirm('Revoke all agent tokens for this project?')) void run(async () => {
              await request(token, '/projects/' + pid + '/agent-tokens', { method: 'DELETE' }); setAgentToken(''); await refresh();
            }, 'Agent access revoked');
          }}>Revoke all project tokens</button>
        </> : <form onSubmit={(e: FormEvent<HTMLFormElement>) => {
          e.preventDefault(); const form = new FormData(e.currentTarget);
          void run(() => modal === 'project' ? addProject(String(form.get('title'))) : addNode(form), 'Created successfully');
        }}>
          <label>Title<input name="title" required maxLength={160} autoFocus/></label>
          {modal !== 'project' && <label>Creative brief<textarea name="content" rows={4} maxLength={12000}/></label>}
          {modal === 'shot' && <label>Parent scene<select name="parent" defaultValue={node?.kind === 'scene' ? node.id : node?.parent_id}>
            {workspace?.nodes.filter(n => n.kind === 'scene').map(n => <option key={n.id} value={n.id}>{n.title}</option>)}
          </select></label>}
          <button className="button primary" disabled={busy}>Create {modal}</button>
        </form>}
      </div>
    </div>}
  </div>;
}
