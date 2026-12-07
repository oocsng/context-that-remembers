import { TriangleAlert } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { LockPopover } from './LockPopover'
import { SpeakerPopover } from './SpeakerPopover'
import { UNTRANSLATED, inReadingOrder, pairLabel, sourceLabel, who } from '../logic'
import type { components } from '../schema'

type Page = components['schemas']['PageOut']
type Line = components['schemas']['LineOut']

const NO_LEDGER = 'Đang xem lần chạy không có sổ xưng hô: cùng mô hình thật, nhưng mỗi câu được dịch khi không biết ai nói với ai, hiện tại hay hồi tưởng, và không có ngữ cảnh các trang trước.'

const Chip = ({ l }: { l: Line }) => {
  const kind = l.needs_review ? 'neutral' : l.source
  return kind && <span className={'chip src-' + kind}>{sourceLabel(kind)}</span>
}

interface Props {
  page?: Page
  hues: Map<string, number> // bubble id to hue (lineHues)
  error?: string
  ledgerOn: boolean
  selected: string | null
  group?: string[] // the lines of the selected balloon, all shown as selected
  sid: string | null
  translated: number // pages in the series that a new lock replays
  people?: components['schemas']['PersonOut'][] // who the reader can pick in "Ai nói?"
  onSelect(id: string): void
  onLocked(): void
  busy: boolean
}

export function Inspector({ page, hues, error, ledgerOn, selected, group = [], sid, translated, people = [], onSelect, onLocked, busy }: Props) {
  const sel = useRef<HTMLLIElement>(null)
  useEffect(() => {
    sel.current?.scrollIntoView({ block: 'nearest' })
  }, [selected, page])
  const lines = page?.lines
  // lines that arrive on the page already open (it was just translated) enter with a stagger; stepping pages does not
  const [seen, setSeen] = useState({ id: page?.page_id, has: !!lines })
  const [fresh, setFresh] = useState(false)
  if (seen.id !== page?.page_id || seen.has !== !!lines) {
    setSeen({ id: page?.page_id, has: !!lines })
    setFresh(seen.id === page?.page_id && !seen.has && !!lines)
  }
  const sub = !page ? '' : lines
    ? `${lines.length} bóng · ${lines.filter((l) => l.pair).length} có cặp · ${lines.filter((l) => l.needs_review).length} cần xem lại`
    : `${page.bubbles.length} bóng`
  return (
    <aside className="inspector" aria-label="Lời thoại">
      <div className="head">
        <h2>Lời thoại</h2>
        <span className="sub num">{sub}</span>
      </div>
      <div className="pg" key={page?.page_id}>
      {!page && <p className="empty">{error ? `Không tải được trang: ${error}` : 'Chưa có trang nào được mở.'}</p>}
      {page && !lines && <p className="note">{UNTRANSLATED}</p>}
      {lines && !ledgerOn && <p className="note">{NO_LEDGER}</p>}
      {page && (
        <ul className={'lines' + (fresh ? ' fresh' : '')} role="listbox" aria-multiselectable tabIndex={0} aria-label="Lời thoại" aria-activedescendant={selected ? 'line-' + selected : undefined}>
          {lines
            ? lines.map((l, i) => {
                const on = l.bubble_id === selected || group.includes(l.bubble_id)
                const vi = ledgerOn ? l.vi : l.vi_base
                const hue = hues.get(l.bubble_id)
                const pair = pairLabel(l)
                return (
                  <li key={l.bubble_id} id={'line-' + l.bubble_id} ref={l.bubble_id === selected ? sel : undefined} role="option" aria-selected={on} className={'line' + (hue === undefined ? '' : ' hue')} style={{ '--i': Math.min(i, 8), ...(hue === undefined ? {} : { '--h': `var(--h${hue})` }) } as React.CSSProperties} onClick={() => onSelect(l.bubble_id)}>
                    <span className="n num">{l.n}</span>
                    <div className="body">
                      <div className="who"><span>{who(l)}</span>{l.speaker_unsure && <span className="chip unsure" title="App chưa chắc ai nói câu này">?</span>}{pair && <span className="pair">{pair}</span>}<Chip l={l} /></div>
                      <p className={'vi' + (l.missing ? ' missing' : '')}>{l.missing ? 'Mô hình không trả về câu này' : vi}</p>
                      <p className="ja" lang="ja">{l.ja}</p>
                      {on && (
                        <div className="more">
                          {ledgerOn && page?.compared && l.vi_base !== l.vi && <p className="base">Không có sổ: {l.vi_base}</p>}
                          {l.warnings.map((w) => (
                            <p key={w} className="warn"><TriangleAlert size={13} strokeWidth={1.6} aria-hidden />{w}</p>
                          ))}
                          {sid && <SpeakerPopover sid={sid} line={l} pageId={page.page_id} pageIndex={page.index} people={people} translated={translated} onChanged={onLocked} busy={busy} />}
                          {sid && <LockPopover sid={sid} line={l} scene={page.scene} pageId={page.page_id} pageIndex={page.index} translated={translated} onLocked={onLocked} busy={busy} />}
                        </div>
                      )}
                    </div>
                  </li>
                )
              })
            : inReadingOrder(page).map((b) => (
                <li key={b.id} id={'line-' + b.id} ref={b.id === selected ? sel : undefined} role="option" aria-selected={b.id === selected || group.includes(b.id)} className="line" onClick={() => onSelect(b.id)}>
                  <span className="n num">{b.n}</span>
                  <div className="body"><p className="ja" lang="ja">{b.ja}</p></div>
                </li>
              ))}
        </ul>
      )}
      {page?.prefetched && <p className="foot-note">Đã nạp trước thứ tự đọc và người nói cho trang {page.prefetched}.</p>}
      </div>
    </aside>
  )
}
