import { useState } from 'react'
import { api, unwrap } from '../api'
import { withReplay } from '../logic'
import type { components } from '../schema'

type Line = components['schemas']['LineOut']
type Person = components['schemas']['PersonOut']
type Draft = { speaker: string; addressee: string }

interface Props {
  sid: string
  line: Line
  pageId: string
  pageIndex: number // 0-based
  people: Person[]
  translated: number // pages translated so far: this page and the later ones are asked again
  onChanged(): void
  busy: boolean
}

/** "Ai nói?": the reader says who speaks to whom when the app is not sure. Like a pair lock, it beats every guess. */
export function SpeakerPopover({ sid, line, pageId, pageIndex, people, translated, onChanged, busy }: Props) {
  const id = 'who-' + line.bubble_id
  const [draft, setDraft] = useState<Draft | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  if (!line.speaker_unsure && !line.speaker_confirmed) return null
  const byName = new Map(people.map((p) => [p.name, p.id]))
  const nameOf = (pid: string | null | undefined) => people.find((p) => p.id === pid)?.name ?? pid ?? ''
  const d: Draft = draft ?? { speaker: nameOf(line.speaker), addressee: nameOf(line.addressee) }
  const toId = (name: string) => byName.get(name.trim()) ?? name.trim() // a new name becomes a new person
  const replays = Math.max(0, translated - pageIndex)
  const run = async (call: () => Promise<unknown>, form: HTMLElement) => {
    if (busy || sending) return
    setError(null)
    setSending(true)
    try {
      await call()
      form.closest<HTMLElement>('[popover]')?.hidePopover()
      onChanged()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }
  const save = (form: HTMLFormElement) => run(() => unwrap(api.POST('/api/series/{sid}/speakers', {
    params: { path: { sid } },
    body: { page_id: pageId, bubble_id: line.bubble_id, speaker: toId(d.speaker) || null, addressee: toId(d.addressee) || null },
  })), form)
  const undo = (el: HTMLElement) => run(() => unwrap(api.POST('/api/series/{sid}/speakers/remove', {
    params: { path: { sid } }, body: { page_id: pageId, bubble_id: line.bubble_id },
  })), el)
  return (
    <>
      <button className={line.speaker_unsure ? 'btn-quiet ask' : 'btn-quiet'} aria-haspopup="dialog" popoverTarget={id} popoverTargetAction="toggle">
        {line.speaker_unsure ? 'Ai nói?' : 'Sửa người nói…'}
      </button>
      <div id={id} className="lock" popover="auto" role="dialog" aria-label="Ai nói, nói với ai"
        onToggle={(e) => {
          if (e.newState === 'open') e.currentTarget.querySelector('input')?.focus()
          else { setDraft(null); setError(null) }
        }}>
        <form onSubmit={(e) => { e.preventDefault(); save(e.currentTarget) }}>
          <p className="pair">{line.speaker_unsure ? 'App chưa chắc ai nói câu này.' : 'Bạn đã xác nhận người nói.'}</p>
          <datalist id={id + '-people'}>{people.map((p) => <option key={p.id} value={p.name} />)}</datalist>
          <label className="field">Người nói<input type="text" list={id + '-people'} value={d.speaker} onChange={(e) => setDraft({ ...d, speaker: e.target.value })} /></label>
          <label className="field">Nói với<input type="text" list={id + '-people'} value={d.addressee} placeholder="để trống nếu không nói với ai" onChange={(e) => setDraft({ ...d, addressee: e.target.value })} /></label>
          <p className="empty">Tên mới thành một nhân vật mới. Các trang trước giữ nguyên.</p>
          {error && <p className="err" role="alert">{error}</p>}
          <div className="actions">
            {line.speaker_confirmed && <button type="button" className="btn-quiet" disabled={busy || sending} onClick={(e) => undo(e.currentTarget)}>Bỏ xác nhận</button>}
            <button type="button" className="btn-quiet" popoverTarget={id} popoverTargetAction="hide">Huỷ</button>
            <button className="btn-primary" disabled={!d.speaker.trim() || busy || sending}>{sending ? 'Đang lưu…' : withReplay('Xác nhận', replays)}</button>
          </div>
        </form>
      </div>
    </>
  )
}
