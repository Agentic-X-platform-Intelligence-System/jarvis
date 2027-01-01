const paths: Record<string, React.ReactNode> = {
  map: <><rect x="3" y="3" width="6" height="6" rx="1.5"/><rect x="15" y="15" width="6" height="6" rx="1.5"/><path d="M6 9v9h9M9 6h9v9"/></>,
  film: <><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4m-4 6h4m10-6h4m-4 6h4"/></>,
  check: <><path d="M9 12l2 2 5-6"/><circle cx="12" cy="12" r="9"/></>,
  activity: <path d="M2 12h5l3-8 4 16 3-8h5"/>,
  plus: <path d="M12 5v14M5 12h14"/>,
  chevron: <path d="m7 10 5 5 5-5"/>,
  spark: <><path d="m12 2 2.3 7.7L22 12l-7.7 2.3L12 22l-2.3-7.7L2 12l7.7-2.3z"/></>,
  layers: <><path d="m12 3 9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/></>,
  lock: <><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></>,
  upload: <><path d="M12 16V4m-5 5 5-5 5 5M4 16v4h16v-4"/></>,
  arrow: <path d="M4 12h16m-6-6 6 6-6 6"/>,
};
export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}
export function BrandMark() {
  return <svg width="36" height="36" viewBox="0 0 40 40" fill="none" aria-hidden="true">
    <path d="M20 3 37 35H3L20 3Z" stroke="currentColor" strokeWidth="2.3" strokeLinejoin="round"/>
    <path d="m20 12 10 19H10l10-19Z" fill="currentColor" opacity=".25"/>
    <path d="M11 30 20 13l9 17M15 25h10" stroke="currentColor" strokeWidth="2.2" strokeLinejoin="round"/>
  </svg>;
}
