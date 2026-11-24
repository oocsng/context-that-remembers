import { useId } from 'react'
import { ledgerLayout } from '../logic'
import type { components } from '../schema'

const W = 640
const H = 480
const SOURCES = ['locked', 'ledger', 'inferred', 'neutral']

/** Directed ledger graph. The tables next to it carry the same edges as text. */
export function LedgerGraph({ edges }: { edges: components['schemas']['EdgeOut'][] }) {
  const title = useId()
  if (!edges.length) return <p className="empty">Sổ xưng hô trống</p>
  const { nodes, curves } = ledgerLayout(edges, W, H)
  return (
    <svg className="graph" viewBox={`0 0 ${W} ${H}`} role="img" aria-labelledby={title}>
      <title id={title}>Đồ thị sổ xưng hô: {nodes.length} nhân vật, {curves.length} mũi tên. Các bảng bên dưới có cùng nội dung.</title>
      <defs>
        {SOURCES.map((s) => (
          <marker key={s} id={'arrow-' + s} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M0 0L10 5L0 10z" className={'src-' + s} />
          </marker>
        ))}
      </defs>
      {curves.map(({ edge: e, d, label }, i) => (
        <g key={i} className={'edge src-' + e.source}>
          <title>{`${e.speaker_name} → ${e.addressee_name}: ${e.self_term ?? '?'} – ${e.target_term ?? '?'}`}</title>
          <path d={d} markerEnd={`url(#arrow-${e.source})`} strokeDasharray={e.flashback ? '5 4' : undefined} />
          <text x={label.x} y={label.y} textAnchor="middle" dominantBaseline="central">{e.self_term ?? '?'} – {e.target_term ?? '?'}</text>
        </g>
      ))}
      {nodes.map((n) => {
        const ux = (n.x - W / 2) / (0.34 * Math.min(W, H)) // -1..1 across the circle
        const uy = (n.y - H / 2) / (0.34 * Math.min(W, H))
        return (
          <g key={n.name} className="node">
            <circle cx={n.x} cy={n.y} r={5} />
            <text x={n.x + ux * 12} y={n.y + uy * 12} textAnchor={ux > 0.3 ? 'start' : ux < -0.3 ? 'end' : 'middle'} dominantBaseline="central">{n.name}</text>
          </g>
        )
      })}
    </svg>
  )
}
