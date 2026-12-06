import { useEffect, useRef, useState } from 'react'
import { api, unwrap } from '../api'
import { lockLabel } from '../logic'
import { Hint } from './Hint'
import type { components } from '../schema'

type Line = components['schemas']['LineOut']
type Scene = components['schemas']['PageOut']['scene']
type Draft = { self: string; target: string; scope: 'present' | 'flashback'; from: 'all' | 'here' }

interface FormProps {
  sid: string
  line: Line
  scene: Scene
  pageId: string
  pageIndex: number // 0-based; reading translates in order, so the translated pages are the first `translated`
  translated: number // pages the new lock replays
  busy: boolean // a job is running: the server would refuse
  onLocked(): void
  onCancel(): void
  note?: string | null // under the fields: what the replay may cost
  heading?: boolean // "A → B" with the explore mode's "?"; the reader's card already names them
}

/** The address pair of one speaker to one listener, locked for the present or for flashbacks. Used by the explore
 * mode's popover and by the reader's line card. The first field takes focus when it mounts. */
export function LockForm({ sid, line, scene, pageId, pageIndex, translated, busy, onLocked, onCancel, note, heading = true }: FormProps) {
  const [draft, setDraft] = useState<Draft | null>(null) // null: untouched since it opened
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  const first = useRef<HTMLInputElement>(null)
  useEffect(() => first.current?.focus(), []) // popovers ignore React's autoFocus
  const d: Draft = draft ?? { self: line.pair?.[0] ?? '', target: line.pair?.[1] ?? '', scope: scene === 'flashback' ? 'flashback' : 'present', from: 'all' }
  const replays = d.from === 'here' ? Math.max(0, translated - pageIndex) : translated // a lock from here replays the rest
  const filled = !!d.self.trim() && !!d.target.trim() // `required` lets whitespace through
  const set = (patch: Partial<Draft>) => setDraft({ ...d, ...patch })
  const name = 'lock-' + line.bubble_id
  const submit = async () => {
    if (!filled || busy || sending) return
    setError(null)
    setSending(true)
    try {
      await unwrap(api.POST('/api/series/{sid}/locks', {
        params: { path: { sid } },
        body: { speaker: line.speaker!, addressee: line.addressee!, self_term: d.self.trim(), target_term: d.target.trim(), scope: d.scope, from_page: d.from === 'here' ? pageId : null },
      }))
      setDraft(null)
      onLocked()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }
  return (
    <form className="lock-form" onSubmit={(e) => { e.preventDefault(); submit() }}>
      {heading && (
        <div className="row-h">
          <p className="pair">{line.speaker_name} → {line.addressee_name}</p>
          <Hint k="lock" />
        </div>
      )}
      <label className="field">Tự xưng<input type="text" required value={d.self} ref={first} onChange={(e) => set({ self: e.target.value })} /></label>
      <label className="field">Gọi người nghe<input type="text" required value={d.target} onChange={(e) => set({ target: e.target.value })} /></label>
      <fieldset>
        <legend>Áp dụng cho</legend>
        {([['present', 'Hiện tại'], ['flashback', 'Hồi tưởng']] as const).map(([v, label]) => (
          <label key={v} className="check"><input type="radio" name={name + '-scope'} checked={d.scope === v} onChange={() => set({ scope: v })} />{label}</label>
        ))}
      </fieldset>
      <fieldset>
        <legend>Từ trang</legend>
        <label className="check"><input type="radio" name={name + '-from'} checked={d.from === 'all'} onChange={() => set({ from: 'all' })} />Cả bộ</label>
        <label className="check"><input type="radio" name={name + '-from'} checked={d.from === 'here'} onChange={() => set({ from: 'here' })} />Từ trang {pageIndex + 1} trở đi</label>
      </fieldset>
      {d.from === 'here' && <p className="empty">Quan hệ đổi từ trang này, ví dụ bạn bè thành người yêu. Các trang trước giữ cặp cũ.</p>}
      {note && <p className="cost">{note}</p>}
      {error && <p className="err" role="alert">{error}</p>}
      <div className="actions">
        <button type="button" className="btn-quiet" onClick={() => { setDraft(null); setError(null); onCancel() }}>Huỷ</button>
        <button className="btn-primary" disabled={!filled || busy || sending} title={busy ? 'Đang có một tác vụ chạy' : undefined}>{sending ? 'Đang khoá…' : lockLabel(replays)}</button>
      </div>
    </form>
  )
}

interface Props {
  sid: string
  line: Line
  scene: Scene
  pageId: string
  pageIndex: number // 0-based
  translated: number // pages the new lock replays
  onLocked(): void
  busy: boolean // a job is running: the server would refuse
}

export function LockPopover({ sid, line, scene, pageId, pageIndex, translated, onLocked, busy }: Props) {
  const id = 'lock-' + line.bubble_id
  const [open, setOpen] = useState(false) // the form mounts on open: a fresh draft and focus every time
  if (!line.speaker || !line.addressee) return null
  const hide = () => document.getElementById(id)?.hidePopover()
  return (
    <>
      <button className="btn-quiet" aria-haspopup="dialog" popoverTarget={id} popoverTargetAction="toggle">Khoá cặp…</button>
      <div id={id} className="lock" popover="auto" role="dialog" aria-label="Khoá cặp xưng hô" onToggle={(e) => setOpen(e.newState === 'open')}>
        {open && (
          <LockForm sid={sid} line={line} scene={scene} pageId={pageId} pageIndex={pageIndex} translated={translated} busy={busy} onCancel={hide}
            onLocked={() => {
              hide()
              onLocked()
            }}
          />
        )}
      </div>
    </>
  )
}
