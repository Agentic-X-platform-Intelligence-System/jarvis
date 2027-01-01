'use client';

import { useEffect, useState } from 'react';
import { assetBlob, type Asset } from '../lib/studio';

export function AssetPreview({ token, asset }: { token: string; asset: Asset }) {
  const [url, setUrl] = useState('');
  const [error, setError] = useState(false);
  useEffect(() => {
    let active = true;
    let objectUrl = '';
    assetBlob(token, asset.id).then(blob => {
      if (!active) return;
      objectUrl = URL.createObjectURL(blob);
      setUrl(objectUrl);
    }).catch(() => { if (active) setError(true); });
    return () => { active = false; if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [token, asset.id]);
  if (error) return <div className="asset-placeholder">Preview unavailable</div>;
  if (!url) return <div className="asset-placeholder">Loading preview…</div>;
  return asset.mime.startsWith('video/')
    ? <video className="asset-preview" src={url} controls />
    : <img className="asset-preview" src={url} alt={asset.name} />;
}
