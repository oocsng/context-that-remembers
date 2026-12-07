import { useState } from 'react'
import { Hint } from './Hint'
import { LedgerGraph } from './LedgerGraph'
import { api, unwrap } from '../api'
import { UNTRANSLATED, sourceLabel, speakerSourceLabel, unlockLabel, withReplay } from '../logic'
import type { components } from '../schema'

type Page = components['schemas']['PageOut']
type Edge = components['schemas']['EdgeOut']
type Lock = components['schemas']['LockOut']
type Proposal = components['schemas']['ProposalOut']
type Stage = components['schemas']['StageOut']
type Source = Parameters<typeof sourceLabel>[0]
// the generated schema types these as free-form dicts
type Speaker = { bubble_id: string; speaker_name: string | null; addressee_name: string | null; source: string; confidence: number | null; yakuwarigo: string[] }
type Gutter = { ring_dark_ratio: number; gutter_dark_ratio: number; black_gutter_flag: boolean; time_cues: string[]; flashback_flag: boolean }
type Score = { kind: 'enter' | 'exit'; score: number; signals: [string, number][]; fired: boolean }
type Entity = { id: string; name: string; provisional: boolean }

const TIERS = ['Tier 1', 'Tier 2', 'Tier 3', 'Tier 4']
const scopeLabel = (s: string) => (s === 'flashback' ? 'Hồi tưởng' : 'Hiện tại')
const onOff = (b: boolean) => (b ? 'bật' : 'tắt')

const SourceChip = ({ s }: { s: string }) => <span className={'chip src-' + s}>{sourceLabel(s as Source)}</span>

function Table({ head, children }: { head: string[]; children: React.ReactNode }) {
  return (
    <div className="tbl-wrap">
      <table className="tbl">
        <thead><tr>{head.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}

const EdgeTable = ({ edges, empty }: { edges: Edge[]; empty: string }) =>
  edges.length ? (
    <Table head={['Người nói', 'Người nghe', 'Tự xưng', 'Gọi người nghe', 'Nguồn', 'Phạm vi']}>
      {edges.map((e, i) => (
        <tr key={i}>
          <td>{e.speaker_name}</td><td>{e.addressee_name}</td><td>{e.self_term ?? '—'}</td><td>{e.target_term ?? '—'}</td>
          <td><SourceChip s={e.source} /></td><td>{scopeLabel(e.flashback ? 'flashback' : 'present')}</td>
        </tr>
      ))}
    </Table>
  ) : <p className="empty">{empty}</p>

interface Props {
  page: Page
  sid: string
  locks: Lock[]
  proposals: Proposal[] // "did this relationship change?": cues on several pages, nothing applied yet
  translated: number // pages a removed lock replays
  onChanged(): void
  busy: boolean // a job is running: the server would refuse
}

const pairText = (p: readonly string[] | null | undefined) => (p && p.length === 2 ? `${p[0]} – ${p[1]}` : '—')
const stageSource = (s: string) => (s === 'reader' ? 'khoá của người đọc' : 'bảng nhân vật')

export function ContextView({ page, sid, locks, proposals, translated, onChanged, busy }: Props) {
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  const t = page.tiers
  if (!t) return <p className="msg">{UNTRANSLATED}</p>
  const speakers = t.speakers as unknown as Speaker[]
  const gutter = t.gutter as Gutter | null
  const score = t.score as Score | null
  const entities = t.entities as unknown as Entity[]
  const n = new Map(page.bubbles.map((b) => [b.id, b.n]))
  const send = async (call: () => Promise<unknown>) => {
    setError(null)
    setSending(true)
    try {
      await call()
      onChanged()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }
  const scopeOf = (s: string) => s as 'present' | 'flashback'
  const unlock = (l: Lock) => send(() => unwrap(api.POST('/api/series/{sid}/locks/remove', {
    params: { path: { sid } }, body: { speaker: l.speaker, addressee: l.addressee, scope: scopeOf(l.scope), from_page: l.from_page ?? null },
  })))
  // "yes": a reader lock of the suggested pair from the question's first page; the pages before keep theirs
  const accept = (q: Proposal) => send(() => unwrap(api.POST('/api/series/{sid}/locks', {
    params: { path: { sid } },
    body: { speaker: q.speaker, addressee: q.addressee, self_term: q.pair[0], target_term: q.pair[1], scope: scopeOf(q.scope), from_page: q.from_page },
  })))
  const dismiss = (q: Proposal) => send(() => unwrap(api.POST('/api/series/{sid}/proposals/dismiss', {
    params: { path: { sid } }, body: { speaker: q.speaker, addressee: q.addressee, scope: scopeOf(q.scope), pair: q.pair },
  })))
  const stages = (t.stages ?? []) as Stage[]
  return (
    <div className="pane ctx">
      <nav aria-label="Các tầng">
        {/* buttons, not #hash links: those rewrite the address bar */}
        {TIERS.map((label, i) => <button key={label} onClick={() => document.getElementById('tier-' + (i + 1))?.scrollIntoView()}>{label}</button>)}
      </nav>

      <section id="tier-1" aria-labelledby="h-tier-1">
        <h2 id="h-tier-1">Tier 1 · Thứ tự đọc</h2>
        <p className="num">{t.order.map((i) => page.bubbles[i].id.split('-').pop()).join(' → ')}</p>
        <p>τ = <b className="num">{(t.tau >= 0 ? '+' : '') + t.tau.toFixed(3)}</b> so với thứ tự người gán (đánh giá ngoại tuyến).</p>
      </section>

      <section id="tier-2" aria-labelledby="h-tier-2">
        <h2 id="h-tier-2">Tier 2 · Người nói và người nghe</h2>
        <Table head={['Bóng', 'Người nói', 'Người nghe', 'Nguồn', 'Độ tin cậy', 'Yakuwarigo']}>
          {speakers.map((s) => (
            <tr key={s.bubble_id}>
              <td className="num">{n.get(s.bubble_id)}</td><td>{s.speaker_name ?? '—'}</td><td>{s.addressee_name ?? '—'}</td>
              <td>{speakerSourceLabel(s.source)}</td><td className="num">{typeof s.confidence === 'number' ? s.confidence.toFixed(2) : '—'}</td>
              <td>{s.yakuwarigo.join(', ') || '—'}</td>
            </tr>
          ))}
        </Table>
      </section>

      <section id="tier-3" aria-labelledby="h-tier-3">
        <h2 id="h-tier-3">Tier 3 · Sổ xưng hô và hồi tưởng</h2>
        <LedgerGraph edges={t.active} />
        <p className="legend">
          Mỗi mũi tên A → B là một chiều xưng hô (A tự xưng – A gọi B); chiều ngược lại là mũi tên riêng, không tự suy ra. Nét đứt là cạnh của hồi tưởng.
          {(['locked', 'ledger', 'inferred', 'neutral'] as const).map((s) => <SourceChip key={s} s={s} />)}
        </p>
        <h3>Sổ đang dùng</h3>
        <EdgeTable edges={t.active} empty="Sổ xưng hô đang dùng trống." />
        <h3>Sổ thời hiện tại đã đóng băng</h3>
        <EdgeTable edges={t.frozen} empty="Không có sổ đóng băng: hiện không trong hồi tưởng." />
        {gutter && (
          <>
            <div className="row-h"><h3>Bộ dò viền trang</h3><Hint k="gutter" /></div>
            <dl className="kv num">
              <dt>A, viền tối</dt><dd>{gutter.ring_dark_ratio.toFixed(2)}</dd>
              <dt>C, rãnh giữa</dt><dd>{gutter.gutter_dark_ratio.toFixed(2)}</dd>
              <dt>Cờ đen</dt><dd>{onOff(gutter.black_gutter_flag)}</dd>
              <dt>Cue thời gian</dt><dd>{gutter.time_cues.join(', ') || 'không'}</dd>
              <dt>Cờ hồi tưởng</dt><dd>{onOff(gutter.flashback_flag)}</dd>
              <dt>Ngăn xếp ngữ cảnh</dt><dd>{t.stack_depth}</dd>
            </dl>
          </>
        )}
        {score && (
          <>
            <h3>Điểm hồi tưởng ({score.kind === 'enter' ? 'vào' : 'ra'})</h3>
            <p className="num">{score.score} · {score.fired ? 'đạt ngưỡng' : 'chưa đạt ngưỡng'}</p>
            {score.signals.length > 0 && <ul className="plain num">{score.signals.map(([k, v]) => <li key={k}>{k}: {v}</li>)}</ul>}
          </>
        )}
        {proposals.length > 0 && (
          <div className="proposals" role="region" aria-labelledby="h-proposals">
            <h3 id="h-proposals">Quan hệ có thể đã đổi</h3>
            <p className="empty">Lời thoại ở nhiều trang, hoặc mô hình dịch thấy quan hệ vừa đổi, gợi ý một cặp khác với sổ. Chưa áp dụng gì: bạn xác nhận thì cặp mới dùng từ trang đó, các trang trước giữ cặp cũ.</p>
            <ul className="plain">
              {proposals.map((q) => (
                <li key={[q.speaker, q.addressee, q.scope, ...q.pair].join('|')}>
                  <b>{q.speaker_name} → {q.addressee_name}</b>: đang <b>{pairText(q.current)}</b>, từ trang {q.from_number} lời thoại gợi ý <b>{pairText(q.pair)}</b>{q.relation ? ` (${q.relation})` : ''}
                  <span className="empty"> · bằng chứng: {q.evidence.join(', ')}</span>
                  <div className="actions">
                    <button className="btn-primary" disabled={busy || sending} onClick={() => accept(q)}>{withReplay(`Áp dụng từ trang ${q.from_number}`, Math.max(0, translated - q.from_number + 1))}</button>
                    <button className="btn-quiet" disabled={busy || sending} onClick={() => dismiss(q)}>Không đổi</button>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}
        <h3>Khoá của người đọc</h3>
        {locks.length ? (
          <Table head={['Người nói', 'Người nghe', 'Tự xưng', 'Gọi người nghe', 'Phạm vi', 'Từ trang', '']}>
            {locks.map((l) => {
              const label = unlockLabel(Math.max(0, translated - (l.from_number ?? 1) + 1)) // pages before the lock's start are not asked again
              return (
              <tr key={[l.speaker, l.addressee, l.scope, l.from_page ?? ''].join('|')}>
                <td>{l.speaker_name}</td><td>{l.addressee_name}</td><td>{l.self_term}</td><td>{l.target_term}</td><td>{scopeLabel(l.scope)}</td>
                <td className="num">{l.from_number ?? 'cả bộ'}</td>
                <td><button className="btn-quiet" disabled={busy || sending} onClick={() => unlock(l)} aria-label={`${label}: ${l.speaker_name} → ${l.addressee_name}, ${scopeLabel(l.scope)}`}>{label}</button></td>
              </tr>
              )
            })}
          </Table>
        ) : <p className="empty">Chưa khoá cặp nào.</p>}
        {error && <p className="err" role="alert">{error}</p>}
        {stages.length > 0 && (
          <>
            <h3>Quan hệ theo trang</h3>
            <Table head={['Từ trang', 'Người nói', 'Người nghe', 'Cặp', 'Quan hệ', 'Nguồn', 'Ở trang này']}>
              {stages.map((s, i) => (
                <tr key={i}>
                  <td className="num">{s.from_number}</td><td>{s.speaker_name}</td><td>{s.addressee_name}</td><td>{pairText(s.pair)}</td>
                  <td>{s.relation ?? '—'}</td><td>{stageSource(s.source)}</td><td>{s.started ? 'đang dùng' : 'chưa tới'}</td>
                </tr>
              ))}
            </Table>
          </>
        )}
        <h3>Nhân vật trong sổ</h3>
        <ul className="plain ents">{entities.map((e) => <li key={e.id}>{e.name}{e.provisional && '*'}</li>)}</ul>
        <p className="legend">* tạm thời: nhân vật lạ, chưa đủ bằng chứng.</p>
        {t.events.length > 0 && (
          <>
            <h3>Sự kiện của trang này</h3>
            <ul className="plain">{t.events.map((ev) => <li key={ev}>{ev}</li>)}</ul>
          </>
        )}
      </section>

      <section id="tier-4" aria-labelledby="h-tier-4">
        <h2 id="h-tier-4">Tier 4 · Bộ đệm, tóm tắt, gói ngữ cảnh</h2>
        <p className="num">k = <b>{t.k}</b> · trong bộ đệm: <b>{t.fill}</b> đơn vị</p>
        <h3>Tóm tắt dài hạn</h3>
        <p>{t.summary || 'Chưa có: bộ đệm chưa từng đầy.'}</p>
        <h3>Gói ngữ cảnh đưa vào lời nhắc dịch</h3>
        <pre className="prompt">{t.prompt}</pre>
      </section>
    </div>
  )
}
