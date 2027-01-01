'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ReactFlow, Background, Controls, Handle, Position, applyNodeChanges,
  type Connection, type Edge, type Node, type NodeProps, type OnNodesChange,
} from '@xyflow/react';
import type { Workspace } from '../lib/studio';

type MapData = { label: string; kind: 'project' | 'scene' | 'shot'; subtitle: string };
type MapNode = Node<MapData, 'studio'>;

function StudioMapNode({ data, selected }: NodeProps<MapNode>) {
  return <div className={'map-node ' + data.kind + (selected ? ' selected' : '')}>
    {data.kind !== 'project' && <Handle type="target" position={Position.Left} />}
    <div className="node-eyebrow"><span className="node-dot" />{data.kind}</div>
    <strong>{data.label}</strong>
    <small>{data.subtitle}</small>
    {data.kind !== 'shot' && <Handle type="source" position={Position.Right} />}
  </div>;
}

const nodeTypes = { studio: StudioMapNode };

export function ProjectMap({ workspace, selected, onSelect, onLayout, onRelink }: {
  workspace: Workspace; selected: string | null; onSelect: (id: string) => void;
  onLayout: (id: string, x: number, y: number) => void;
  onRelink: (id: string, parent: string) => void;
}) {
  const mapped = useMemo<MapNode[]>(() => [
    { id: workspace.project.id, type: 'studio', position: { x: 0, y: 140 },
      data: { label: workspace.project.title, kind: 'project', subtitle: 'Creative project' },
      draggable: false, selected: selected === workspace.project.id },
    ...workspace.nodes.map(n => ({
      id: n.id, type: 'studio' as const, position: { x: n.x, y: n.y },
      data: { label: n.title, kind: n.kind, subtitle: n.kind === 'scene' ? 'Scene' : 'Shot plan' },
      selected: selected === n.id,
    })),
  ], [workspace, selected]);
  const [nodes, setNodes] = useState<MapNode[]>(mapped);
  useEffect(() => setNodes(mapped), [mapped]);
  const edges = useMemo<Edge[]>(() => workspace.nodes.map(n => ({
    id: 'edge-' + n.id, source: n.parent_id, target: n.id,
    type: 'smoothstep', style: { stroke: '#697386', strokeWidth: 1.5 },
  })), [workspace.nodes]);
  const onNodesChange: OnNodesChange<MapNode> = useCallback(changes => {
    setNodes(current => applyNodeChanges(changes, current));
  }, []);
  const onConnect = (connection: Connection) => {
    const target = workspace.nodes.find(n => n.id === connection.target);
    const source = workspace.nodes.find(n => n.id === connection.source);
    if (target && ((target.kind === 'scene' && connection.source === workspace.project.id) ||
      (target.kind === 'shot' && source?.kind === 'scene'))) {
      onRelink(target.id, connection.source);
    }
  };
  return <ReactFlow<MapNode> nodes={nodes} edges={edges} nodeTypes={nodeTypes}
    onNodesChange={onNodesChange} onConnect={onConnect} fitView
    fitViewOptions={{ padding: 0.16, maxZoom: 1 }} minZoom={0.25} maxZoom={1.5}
    onNodeClick={(_, node) => onSelect(node.id)}
    onNodeDragStop={(_, node) => {
      if (node.id !== workspace.project.id) onLayout(node.id, node.position.x, node.position.y);
    }}
    deleteKeyCode={null}>
    <Background color="#343b4b" gap={22} size={1} />
    <Controls showInteractive={false} />
  </ReactFlow>;
}
