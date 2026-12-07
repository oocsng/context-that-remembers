import { Plus, X } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { answerProposal, api, forget, unwrap } from '../api'
import { canFixAddress, dragBox, lockCostLabel, pairLabel, redoPageLabel, skippedCount, skippedReason, who, withReplay, type Price } from '../logic'
import { balloonOutline, inOutline, type Point } from '../outline'
import type { components } from '../schema'
import { LockForm } from './LockPopover'

type Page = components['schemas']['PageOut']
type Found = components['schemas']['FoundOut']
type Box = components['schemas']['BoxIn']
type Pt = { x: number; y: number }

interface Props {
  sid: string | null
  page?: Page
  on: boolean // the read view: the tools have nothing to do in the other views
  selected: string | null
  explore: boolean // the inspector shows the selected line; the reader's line card stays away
  busy: boolean // a job runs: the server refuses edits and locks
  translated: number // pages a lock replays
  price: Price
  proposals: components['schemas']['ProposalOut'][] // already limited to the pages reached
  onSelect(id: string | null): void
  onChanged(): void // the page's lines changed: load it again
  onLocked(): void // a lock started a replay
  onRedoPage(): void
}

interface State {
  at: string // the page these belong to: turning the page starts over
  showSkipped: boolean
  focus: string | null // a skipped word the reader is looking at
  picking: boolean // dragging a box around missed text
  drawn: Box | null
  reading: boolean
  found: (Found & { draft: string }) | null // read, waiting for the reader to check the text
  fixing: string | null // the line whose address form is open in the line card
  sending: boolean
  done: string | null // what the last edit did
  error: string | null
}

const fresh = (at: string): State => ({ at, showSkipped: false, focus: null, picking: false, drawn: null, reading: false, found: null, fixing: null, sending: false, done: null, error: null })

const outlines = new Map<string, Point[] | null>() // per page and box: stepping back is instant
let pixels: { src: string; data: Promise<ImageData> } | undefined // the page being read, decoded once

async function pagePixels(src: string) {
  const img = new Image()
  img.src = src
  await img.decode()
  const canvas = document.createElement('canvas')
  canvas.width = img.naturalWidth
  canvas.height = img.naturalHeight
  const ctx = canvas.getContext('2d', { willReadFrequently: true })!
  ctx.drawImage(img, 0, 0)
  return ctx.getImageData(0, 0, canvas.width, canvas.height)
}

/** The balloon edge of a text box. null: there is no balloon; undefined: still looking. */
function useOutline(src: string, box?: { x: number; y: number; w: number; h: number }): Point[] | null | undefined {
  const key = box ? `${src}|${box.x},${box.y},${box.w},${box.h}` : ''
  const [, found] = useState('')
  useEffect(() => {
    if (!box || outlines.has(key)) return
    let live = true
    if (pixels?.src !== src) pixels = { src, data: pagePixels(src) }
    pixels.data.then(
      (data) => {
        if (!live) return
        outlines.set(key, balloonOutline(data, box))
        found(key)
      },
      () => {
        pixels = undefined // the next line on this page tries again
        outlines.set(key, null) // no image: the box stays
        if (live) found(key)
      },
    )
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])
  return box ? outlines.get(key) : null
}

/**
 * What a reader can fix without the explore mode: words the page left untranslated (shown on request, translated on
 * request), text the detector missed (drag a box: the local OCR reads it, the reader checks it), and the address
 * terms of a line (tap it: who speaks to whom, the pair, "Sửa xưng hô"). Nothing here calls the model: translating
 * the page again is offered with its cost. `overlay` goes over the page in image pixels; `dock` floats on the stage.
 */
export function useReaderTools(p: Props): { group: string[]; overlay: ReactNode; dock: ReactNode } {
  const at = p.sid && p.page ? `${p.sid}/${p.page.page_id}` : ''
  const [st, setSt] = useState<State>(() => fresh(at))
  if (st.at !== at) setSt(fresh(at))
  const s = st.at === at ? st : fresh(at)
  const set = (patch: Partial<State>) => setSt((x) => ({ ...x, ...patch }))
  const svg = useRef<SVGSVGElement>(null)
  const [drag, setDrag] = useState<{ from: Pt; to: Pt } | null>(null) // the box follows the pointer
  const { page, sid } = p
  const sel = p.on && p.selected ? page?.bubbles.find((b) => b.id === p.selected) : undefined
  const outline = useOutline(`/api/series/${sid}/pages/${page?.page_id}/image`, sel)
  // a balloon holding several lines is selected as one: every line inside its outline
  const group = !p.selected ? [] : sel && outline ? page!.bubbles.filter((b) => b.id === sel.id || inOutline(outline, b)).map((b) => b.id) : [p.selected]
  const lines = page?.lines?.filter((l) => group.includes(l.bubble_id)) ?? [] // in reading order
  const lineCard = p.on && !p.explore && lines.length > 0
  const fixing = lines.some((l) => l.bubble_id === s.fixing) ? s.fixing : null // stepping away closes the form
  const editable = p.on && !!page?.editable
  const skipped = editable ? page!.skipped ?? [] : []

  // Escape closes the top card, one at a time
  const open = s.picking || !!s.found || !!s.focus || !!fixing || lineCard
  useEffect(() => {
    if (!open) return
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || document.querySelector('dialog[open], :popover-open')) return
      e.preventDefault()
      if (s.picking || s.found) set({ picking: false, found: null, drawn: null, error: null })
      else if (s.focus) set({ focus: null })
      else if (fixing) set({ fixing: null })
      else p.onSelect(null)
    }
    addEventListener('keydown', esc)
    return () => removeEventListener('keydown', esc)
  })

  if (!sid || !page || !p.on) return { group, overlay: null, dock: null }
  const path = { params: { path: { sid, pid: page.page_id } } }

  const changed = (done: string) => {
    forget(`regions|${sid}/${page.page_id}`) // the lettering asks for the page's regions again
    set({ ...fresh(at), done })
    p.onChanged()
  }
  const failed = (e: unknown) => set({ reading: false, sending: false, error: (e as Error).message })

  const read = async (box: Box) => {
    set({ drawn: box, reading: true, picking: false, error: null, done: null })
    try {
      const found = await unwrap(api.POST('/api/series/{sid}/pages/{pid}/read', { ...path, body: box }))
      set({ reading: false, found: { ...found, draft: found.ja } })
    } catch (e) {
      failed(e)
    }
  }
  const add = async () => {
    if (!s.found) return
    set({ sending: true, error: null })
    const { draft, ja: _ja, ...found } = s.found
    try {
      await unwrap(api.POST('/api/series/{sid}/pages/{pid}/regions', { ...path, body: { ...(found as unknown as Omit<components['schemas']['FoundIn'], 'ja'>), ja: draft } }))
      changed('Đã thêm chữ vào trang.')
    } catch (e) {
      failed(e)
    }
  }
  const include = async (rid: string) => {
    set({ sending: true, error: null })
    try {
      await unwrap(api.POST('/api/series/{sid}/pages/{pid}/regions/{rid}/include', { params: { path: { sid, pid: page.page_id, rid } } }))
      changed('Đã thêm chữ này vào các câu của trang.')
    } catch (e) {
      failed(e)
    }
  }

  const toPage = (e: React.PointerEvent): Pt => {
    const m = svg.current!.getScreenCTM()!.inverse()
    const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(m)
    return { x: q.x, y: q.y }
  }
  const box = drag ? dragBox(drag.from, drag.to, page.width, page.height, 1) : s.drawn
  const overlay = (
    <svg className={'reader-layer' + (s.picking ? ' picking' : '')} ref={svg} viewBox={`0 0 ${page.width} ${page.height}`} aria-hidden>
      {sel && !s.picking && (outline ? <polygon className="sel" points={outline.join(' ')} /> : outline === null && <rect className="sel" x={sel.x} y={sel.y} width={sel.w} height={sel.h} rx={6} />)}
      {(s.showSkipped || s.focus) && !s.picking &&
        skipped.map((k) => (
          <rect key={k.id} className={'skip' + (k.id === s.focus ? ' on' : '')} x={k.x} y={k.y} width={k.w} height={k.h} rx={6} onClick={() => set({ focus: k.id, done: null, error: null })}>
            <title>{k.ja}</title>
          </rect>
        ))}
      {s.picking && (
        <rect
          className="pick"
          width={page.width}
          height={page.height}
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture(e.pointerId)
            const at = toPage(e)
            setDrag({ from: at, to: at })
          }}
          onPointerMove={(e) => {
            if (drag) setDrag({ ...drag, to: toPage(e) })
          }}
          onPointerUp={(e) => {
            const b = drag && dragBox(drag.from, toPage(e), page.width, page.height)
            setDrag(null)
            if (b) read(b) // else a click: keep picking
          }}
        />
      )}
      {box && <rect className="drawn" x={box.x} y={box.y} width={box.w} height={box.h} rx={4} />}
    </svg>
  )

  const focus = skipped.find((k) => k.id === s.focus)
  const ask = p.proposals[0] // one question at a time
  const answer = async (yes: boolean) => {
    set({ sending: true, error: null })
    try {
      await answerProposal(sid, ask, yes)
      set({ sending: false })
      if (yes) p.onLocked() // a replay job started
      else p.onChanged()
    } catch (e) {
      failed(e)
    }
  }
  const close = (label: string, fn: () => void) => (
    <button type="button" className="icon-btn" aria-label={label} title={label} onClick={fn}><X size={14} strokeWidth={1.8} aria-hidden /></button>
  )
  const dock = (
    <div className="dock">
      {s.error && <p className="card err" role="alert">{s.error}</p>}
      {s.picking && (
        <div className="card row-h" role="status">
          <p>Kéo một khung quanh chữ bị sót trên trang.</p>
          <button type="button" className="btn-quiet" onClick={() => set({ picking: false })}>Huỷ</button>
        </div>
      )}
      {s.reading && <p className="card" role="status">Đang đọc chữ trong khung…</p>}
      {s.found && (
        <form className="card found" aria-label="Chữ đọc được" onSubmit={(e) => { e.preventDefault(); add() }}>
          <label className="field">
            Chữ đọc được (sửa nếu đọc sai)
            <textarea lang="ja" rows={2} value={s.found.draft} autoFocus onChange={(e) => set({ found: { ...s.found!, draft: e.target.value } })} />
          </label>
          <div className="actions">
            <button type="button" className="btn-quiet" onClick={() => set({ found: null, drawn: null })}>Huỷ</button>
            <button className="btn-primary" disabled={!s.found.draft.trim() || s.sending || p.busy} title={p.busy ? 'Đang có một tác vụ chạy' : undefined}>{s.sending ? 'Đang thêm…' : 'Thêm vào trang'}</button>
          </div>
        </form>
      )}
      {focus && !s.found && (
        <div className="card" role="dialog" aria-label="Chữ để nguyên">
          <div className="row-h">
            <p className="ja" lang="ja">{focus.ja}</p>
            {close('Đóng', () => set({ focus: null }))}
          </div>
          <p className="note">{skippedReason(focus.role)}</p>
          <div className="actions">
            <button type="button" className="btn-primary" disabled={s.sending || p.busy} title={p.busy ? 'Đang có một tác vụ chạy' : undefined} onClick={() => include(focus.id)}>
              {s.sending ? 'Đang thêm…' : 'Dịch chữ này'}
            </button>
          </div>
        </div>
      )}
      {lineCard && !s.found && !focus && (
        <div className="card line-card" role="dialog" aria-label="Câu đang chọn">
          {lines.map((line, i) => {
            const pair = pairLabel(line)
            return (
              <div className="one" key={line.bubble_id}>
                <div className="row-h">
                  <p className="who">{who(line)}</p>
                  {i === 0 && close('Bỏ chọn câu', () => { set({ fixing: null }); p.onSelect(null) })}
                </div>
                {fixing === line.bubble_id ? (
                  <LockForm sid={sid} line={line} scene={page.scene} pageId={page.page_id} pageIndex={page.index} translated={p.translated} busy={p.busy} heading={false}
                    note={lockCostLabel(p.translated, p.price)}
                    onCancel={() => set({ fixing: null })}
                    onLocked={() => {
                      set({ fixing: null, done: 'Đã khoá cặp xưng hô. Các trang đã đọc đang được dịch lại.' })
                      p.onLocked()
                    }}
                  />
                ) : (
                  <>
                    {pair && <p className="pair">Xưng hô: {pair}</p>}
                    <p className="ja" lang="ja">{line.ja}</p>
                    {canFixAddress(line) ? (
                      <div className="actions">
                        <button type="button" className="btn-quiet" disabled={p.busy} title={p.busy ? 'Đang có một tác vụ chạy' : undefined} onClick={() => set({ fixing: line.bubble_id, done: null })}>Sửa xưng hô</button>
                      </div>
                    ) : (
                      <p className="note">{line.narration ? 'Lời dẫn chuyện không có cặp xưng hô.' : 'Chưa rõ ai nói với ai ở câu này, nên chưa sửa được xưng hô.'}</p>
                    )}
                  </>
                )}
              </div>
            )
          })}
        </div>
      )}
      {!!page.lines && (page.untranslated ?? 0) > 0 && !s.found && (
        <div className="card">
          <p>{page.untranslated} chữ mới trên trang này chưa dịch. Dịch lại trang này thì các trang sau nó cũng cần dịch lại.</p>
          <div className="actions">
            <button type="button" className="btn-primary" disabled={p.busy} onClick={p.onRedoPage}>{redoPageLabel(p.price)}</button>
          </div>
        </div>
      )}
      {ask && !s.picking && !s.found && !focus && !lineCard && (
        <div className="card" role="region" aria-label="Quan hệ có thể đã đổi">
          <p className="who">{ask.speaker_name} → {ask.addressee_name}: quan hệ có thể đã đổi{ask.relation ? ` (${ask.relation})` : ''}</p>
          <p>Từ trang {ask.from_number} đổi sang <b>{ask.pair.join(' – ')}</b>{ask.current ? ` (đang ${ask.current.join(' – ')})` : ''}?</p>
          <div className="actions">
            <button type="button" className="btn-quiet" disabled={s.sending || p.busy} onClick={() => answer(false)}>Không đổi</button>
            <button type="button" className="btn-primary" disabled={s.sending || p.busy} title={p.busy ? 'Đang có một tác vụ chạy' : undefined} onClick={() => answer(true)}>
              {withReplay('Áp dụng', Math.max(0, p.translated - ask.from_number + 1))}
            </button>
          </div>
        </div>
      )}
      {s.done && <p className="card" role="status">{s.done}</p>}
      {editable && !s.picking && !s.found && !s.reading && (
        <div className="tools" role="group" aria-label="Chữ trên trang">
          {skipped.length > 0 && (
            <button type="button" className={'chip-btn' + (s.showSkipped ? ' on' : '')} aria-pressed={s.showSkipped} onClick={() => set({ showSkipped: !s.showSkipped, focus: null, done: null })}>
              {skippedCount(skipped.length)}
            </button>
          )}
          {s.showSkipped && skipped.map((k) => (
            <button key={k.id} type="button" className={'chip-btn ja' + (k.id === s.focus ? ' on' : '')} lang="ja" onClick={() => set({ focus: k.id, done: null, error: null })}>{k.ja}</button>
          ))}
          <button type="button" className="chip-btn" disabled={p.busy} title={p.busy ? 'Đang có một tác vụ chạy' : 'Chữ trên trang không được dịch: kéo một khung quanh nó'} onClick={() => { p.onSelect(null); set({ picking: true, focus: null, done: null, error: null }) }}>
            <Plus size={13} strokeWidth={1.8} aria-hidden />Thêm chữ bị sót
          </button>
        </div>
      )}
    </div>
  )
  return { group, overlay, dock }
}
