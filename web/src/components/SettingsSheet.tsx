import { useEffect, useRef, useState } from 'react'
import { api, forgetRedraws, unwrap } from '../api'
import { applyLabel, usd } from '../logic'
import { ConfirmDialog } from './ConfirmDialog'
import { Hint } from './Hint'
import type { components } from '../schema'

type Status = components['schemas']['StatusOut']
type Settings = components['schemas']['SettingsIO']

const THEMES: [string, string][] = [['system', 'Theo hệ thống'], ['light', 'Sáng'], ['dark', 'Tối']]
const MODELS: [Settings['model'], string][] = [['live', 'Remote API'], ['local', 'Local']]

function useTheme() {
  const [theme, setTheme] = useState(document.documentElement.dataset.theme ?? 'system')
  return [theme, (t: string) => {
    setTheme(t)
    document.documentElement.dataset.theme = t
    try { // index.html reads only light and dark; system is the default
      if (t === 'system') localStorage.removeItem('theme')
      else localStorage.setItem('theme', t)
    } catch { /* storage blocked: the choice lasts until reload */ }
  }] as const
}

interface Props {
  open: boolean
  status?: Status
  sid: string | null
  translated: number // pages of the open series that the change replays
  onClose(): void
  onApplied(): void
  onCleared(): void
  busy: boolean // a job is running: the server would refuse
}

export function SettingsSheet(p: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [draft, setDraft] = useState<Settings | null>(null) // null: nothing changed since it opened
  const [error, setError] = useState<string | null>(null)
  const [theme, setTheme] = useTheme()
  const [sending, setSending] = useState(false)
  const confirmClear = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    if (p.open && !dialog.current?.open) dialog.current?.showModal()
  }, [p.open])

  const cur = draft ?? p.status?.settings
  const set = <K extends keyof Settings>(k: K, v: Settings[K]) => cur && setDraft({ ...cur, [k]: v })
  const changed = !!draft && JSON.stringify(draft) !== JSON.stringify(p.status?.settings)
  // the comparison run alone: the version with the ledger stays, only the pages without it are translated
  const onlyCompare = !!draft && !!p.status && JSON.stringify({ ...draft, compare: p.status.settings.compare }) === JSON.stringify(p.status.settings)
  const label = onlyCompare ? (draft.compare && p.translated ? `Áp dụng · dịch đối chiếu ${p.translated} trang` : 'Áp dụng') : applyLabel(p.translated)
  const apply = async () => {
    if (!cur || p.busy || sending) return
    setError(null)
    setSending(true)
    try {
      await unwrap(api.PUT('/api/settings', { params: { query: { series: p.sid ?? undefined } }, body: cur }))
      dialog.current?.close()
      p.onApplied()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }
  const clear = async () => {
    setError(null)
    try {
      await unwrap(api.POST('/api/cache/clear'))
      forgetRedraws()
      dialog.current?.close()
      p.onCleared()
    } catch (e) {
      setError((e as Error).message)
    }
  }
  const slider = (k: 'theta' | 'k' | 'grace', label: string, min: number, max: number, step: number) => (
    <div className="field">
      <Hint k={k}><label htmlFor={'s-' + k}>{label}</label></Hint>
      <input id={'s-' + k} type="range" min={min} max={max} step={step} value={cur?.[k] ?? min} disabled={!cur} onChange={(e) => set(k, +e.target.value)} />
      <output htmlFor={'s-' + k} className="num">{k === 'theta' ? cur?.theta.toFixed(2) : cur?.[k]}</output>
    </div>
  )

  return (
    <>
    <dialog
      ref={dialog}
      className="sheet"
      aria-labelledby="settings-title"
      onClose={() => {
        setDraft(null)
        setError(null)
        p.onClose()
      }}
    >
      <form onSubmit={(e) => { e.preventDefault(); apply() }}>
        <h2 id="settings-title">Cài đặt</h2>
        {!cur && <p className="err" role="alert">Không tải được cài đặt hiện tại.</p>}
        <fieldset>
          <legend>Mô hình dịch</legend>
          <div className="row-h">
            <div className="seg" role="group" aria-label="Mô hình dịch">
              {MODELS.map(([v, label]) => (
                <button key={v} type="button" aria-pressed={cur?.model === v} disabled={!cur} onClick={() => set('model', v)}>{label}</button>
              ))}
            </div>
            <Hint k="model" />
          </div>
          <label className="check"><input type="checkbox" checked={cur?.cache ?? false} disabled={!cur} onChange={(e) => set('cache', e.target.checked)} />Lưu câu trả lời của mô hình</label>
          <div className="row-h">
            <label className="check"><input type="checkbox" checked={cur?.compare ?? false} disabled={!cur} onChange={(e) => set('compare', e.target.checked)} />Dịch đối chiếu (không sổ) cho chế độ khám phá</label>
            <Hint k="compare" />
          </div>
          {p.status && (
            <p className="spent num">
              Từ lúc mở app: {p.status.model_calls} lượt gọi mô hình{p.status.spent_usd ? ` · ${usd(p.status.spent_usd)}` : ''}
              {p.status.page_cost_usd ? ` · trung bình ${usd(p.status.page_cost_usd)} một trang` : ''}
            </p>
          )}
          {p.status?.model_error && <p className="err">{p.status.model_error}</p>}
        </fieldset>
        <fieldset>
          <legend>Thuật toán</legend>
          {slider('theta', 'θ: ngưỡng tin cậy xưng hô', 0.5, 0.9, 0.05)}
          {slider('k', 'k: kích thước FIFO Tier 4', 4, 40, 1)}
          {slider('grace', 'Số trang làm mượt', 1, 4, 1)}
          <div className="row-h">
            <label className="check"><input type="checkbox" checked={cur?.timeline_gate ?? false} disabled={!cur} onChange={(e) => set('timeline_gate', e.target.checked)} />Cô lập hồi tưởng (timeline gate)</label>
            <Hint k="gate" />
          </div>
        </fieldset>
        <fieldset>
          <legend>Giao diện</legend>
          <div className="seg" role="group" aria-label="Giao diện">
            {THEMES.map(([v, label]) => (
              <button key={v} type="button" aria-pressed={theme === v} onClick={() => setTheme(v)}>{label}</button>
            ))}
          </div>
        </fieldset>
        <fieldset>
          <legend>Bộ nhớ đệm</legend>
          <button type="button" className="btn-quiet" disabled={p.busy} title={p.busy ? 'Đang có một tác vụ chạy' : undefined} onClick={() => confirmClear.current?.showModal()}>Xoá toàn bộ bộ nhớ đệm…</button>
        </fieldset>
        {error && <p className="err" role="alert">{error}</p>}
        <div className="actions">
          <button type="button" className="btn-quiet" onClick={() => dialog.current?.close()}>Huỷ</button>
          <button className="btn-primary" disabled={!changed || p.busy || sending} title={p.busy ? 'Đang có một tác vụ chạy' : undefined}>{sending ? 'Đang áp dụng…' : label}</button>
        </div>
      </form>
    </dialog>
    {/* beside the sheet, not inside it: its close event must not close the sheet */}
    <ConfirmDialog ref={confirmClear} title="Xoá toàn bộ bộ nhớ đệm?" ok="Xoá" danger onOk={clear}>
      Xoá mọi bản dịch đã lưu và mọi trang đã vẽ lại. Mọi bộ truyện trở về chưa dịch; lần dịch sau gọi lại mô hình từ đầu (có thể tốn phí). Khoá xưng hô được giữ. Không hoàn tác được.
    </ConfirmDialog>
    </>
  )
}
