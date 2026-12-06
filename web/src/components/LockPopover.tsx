import { useState } from 'react'
import { api, unwrap } from '../api'
import { lockLabel } from '../logic'
import { Hint } from './Hint'
import type { components } from '../schema'

type Line = components['schemas']['LineOut']
type Scene = components['schemas']['PageOut']['scene']
type Draft = { self: string; target: string; scope: 'present' | 'flashback'; from: 'all' | 'here' }

interface Props {
  sid: string
  line: Line
  scene: Scene
  pageId: string // a lock "from this page on" starts a new stage of the relationship here
  pageIndex: number // 0-based
  translated: number // pages the new lock replays
  onLocked(): void
  busy: boolean // a job is running: the server would refuse
}

export function LockPopover({ sid, line, scene, pageId, pageIndex, translated, onLocked, busy }: Props) {
  const id = 'lock-' + line.bubble_id
  const [draft, setDraft] = useState<Draft | null>(null) // null: untouched since it opened
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  if (!line.speaker || !line.addressee) return null
  const d: Draft = draft ?? { self: line.pair?.[0] ?? '', target: line.pair?.[1] ?? '', scope: scene === 'flashback' ? 'flashback' : 'present', from: 'all' }
  // reading translates in order, so the translated pages are the first `translated`: a lock from here replays the rest
  const replays = d.from === 'here' ? Math.max(0, translated - pageIndex) : translated
  const filled = !!d.self.trim() && !!d.target.trim() // `required` lets whitespace through
  const set = (patch: Partial<Draft>) => setDraft({ ...d, ...patch })
  const submit = async (form: HTMLFormElement) => {
    if (!filled || busy || sending) return
    setError(null)
    setSending(true)
    try {
      await unwrap(api.POST('/api/series/{sid}/locks', {
        params: { path: { sid } },
        body: { speaker: line.speaker!, addressee: line.addressee!, self_term: d.self.trim(), target_term: d.target.trim(), scope: d.scope, from_page: d.from === 'here' ? pageId : null },
      }))
      form.closest<HTMLElement>('[popover]')?.hidePopover()
      onLocked()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }
  return (
    <>
      <button className="btn-quiet" aria-haspopup="dialog" popoverTarget={id} popoverTargetAction="toggle">Khoá cặp…</button>
      <div
        id={id}
        className="lock"
        popover="auto"
        role="dialog"
        aria-label="Khoá cặp xưng hô"
        onToggle={(e) => {
          if (e.newState === 'open') e.currentTarget.querySelector('input')?.focus() // popovers ignore React's autoFocus
          else {
            setDraft(null)
            setError(null)
          }
        }}
      >
        <form onSubmit={(e) => { e.preventDefault(); submit(e.currentTarget) }}>
          <div className="row-h">
            <p className="pair">{line.speaker_name} → {line.addressee_name}</p>
            <Hint k="lock" />
          </div>
          <label className="field">Tự xưng<input type="text" required value={d.self} onChange={(e) => set({ self: e.target.value })} /></label>
          <label className="field">Gọi người nghe<input type="text" required value={d.target} onChange={(e) => set({ target: e.target.value })} /></label>
          <fieldset>
            <legend>Áp dụng cho</legend>
            {([['present', 'Hiện tại'], ['flashback', 'Hồi tưởng']] as const).map(([v, label]) => (
              <label key={v} className="check"><input type="radio" name={id + '-scope'} checked={d.scope === v} onChange={() => set({ scope: v })} />{label}</label>
            ))}
          </fieldset>
          <fieldset>
            <legend>Từ trang</legend>
            <label className="check"><input type="radio" name={id + '-from'} checked={d.from === 'all'} onChange={() => set({ from: 'all' })} />Cả bộ</label>
            <label className="check"><input type="radio" name={id + '-from'} checked={d.from === 'here'} onChange={() => set({ from: 'here' })} />Từ trang {pageIndex + 1} trở đi</label>
          </fieldset>
          {d.from === 'here' && <p className="empty">Quan hệ đổi từ trang này, ví dụ bạn bè thành người yêu. Các trang trước giữ cặp cũ.</p>}
          {error && <p className="err" role="alert">{error}</p>}
          <div className="actions">
            <button type="button" className="btn-quiet" popoverTarget={id} popoverTargetAction="hide">Huỷ</button>
            <button className="btn-primary" disabled={!filled || busy || sending} title={busy ? 'Đang có một tác vụ chạy' : undefined}>{sending ? 'Đang khoá…' : lockLabel(replays)}</button>
          </div>
        </form>
      </div>
    </>
  )
}
