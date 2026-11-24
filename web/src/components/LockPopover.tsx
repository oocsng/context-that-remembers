import { useState } from 'react'
import { api, unwrap } from '../api'
import { lockLabel } from '../logic'
import type { components } from '../schema'

type Line = components['schemas']['LineOut']
type Scene = components['schemas']['PageOut']['scene']
type Draft = { self: string; target: string; scope: 'present' | 'flashback' }

interface Props {
  sid: string
  line: Line
  scene: Scene
  translated: number // pages the new lock replays
  onLocked(): void
}

// commandfor / command are not in @types/react yet; spread keeps them out of the excess-property check
const invoke = (target: string, command: string) => ({ commandfor: target, command })

export function LockPopover({ sid, line, scene, translated, onLocked }: Props) {
  const id = 'lock-' + line.bubble_id
  const [draft, setDraft] = useState<Draft | null>(null) // null: untouched since it opened
  const [error, setError] = useState<string | null>(null)
  if (!line.speaker || !line.addressee) return null
  const d: Draft = draft ?? { self: line.pair?.[0] ?? '', target: line.pair?.[1] ?? '', scope: scene === 'flashback' ? 'flashback' : 'present' }
  const filled = !!d.self.trim() && !!d.target.trim() // `required` lets whitespace through
  const set = (patch: Partial<Draft>) => setDraft({ ...d, ...patch })
  const submit = async (form: HTMLFormElement) => {
    if (!filled) return
    setError(null)
    try {
      await unwrap(api.POST('/api/series/{sid}/locks', {
        params: { path: { sid } },
        body: { speaker: line.speaker!, addressee: line.addressee!, self_term: d.self.trim(), target_term: d.target.trim(), scope: d.scope },
      }))
      form.closest<HTMLElement>('[popover]')?.hidePopover()
      onLocked()
    } catch (e) {
      setError((e as Error).message)
    }
  }
  return (
    <>
      <button className="btn-quiet" aria-haspopup="dialog" {...invoke(id, 'toggle-popover')}>Khoá cặp…</button>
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
          <p className="pair">{line.speaker_name} → {line.addressee_name}</p>
          <label className="field">Tự xưng<input type="text" required value={d.self} onChange={(e) => set({ self: e.target.value })} /></label>
          <label className="field">Gọi người nghe<input type="text" required value={d.target} onChange={(e) => set({ target: e.target.value })} /></label>
          <fieldset>
            <legend>Áp dụng cho</legend>
            {([['present', 'Hiện tại'], ['flashback', 'Hồi tưởng']] as const).map(([v, label]) => (
              <label key={v} className="check"><input type="radio" name={id + '-scope'} checked={d.scope === v} onChange={() => set({ scope: v })} />{label}</label>
            ))}
          </fieldset>
          {error && <p className="err" role="alert">{error}</p>}
          <div className="actions">
            <button type="button" className="btn-quiet" {...invoke(id, 'hide-popover')}>Huỷ</button>
            <button className="btn-primary" disabled={!filled}>{lockLabel(translated)}</button>
          </div>
        </form>
      </div>
    </>
  )
}
