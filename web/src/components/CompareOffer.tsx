import { useState } from 'react'
import { api, unwrap } from '../api'
import { compareLabel, priceOf } from '../logic'
import type { components } from '../schema'
import { Hint } from './Hint'

type Status = components['schemas']['StatusOut']

interface Props {
  sid: string
  status?: Status
  translated: number // pages of the series read so far: the ones the comparison run catches up on
  busy: boolean // a job is running: the server would refuse
  onStarted(): void
}

/** Explore mode compares with a version translated without the ledger. Reading never needs it, so it is
 * translated only when asked here, with its cost on the button (cached pages cost nothing). */
export function CompareOffer({ sid, status, translated, busy, onStarted }: Props) {
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)
  if (!status || status.settings.compare) return null
  const start = async () => {
    setError(null)
    setSending(true)
    try {
      await unwrap(api.PUT('/api/settings', { params: { query: { series: sid } }, body: { ...status.settings, compare: true } }))
      onStarted()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }
  return (
    <div className="offer" role="region" aria-label="Dịch đối chiếu">
      <p>
        So sánh cần thêm một bản dịch <b>không có sổ xưng hô</b> cho mỗi trang. Khi đọc bình thường, bản này không được dịch,
        nên mỗi trang chỉ tốn một lượt gọi.
      </p>
      <div className="row-h">
        <button className="btn-primary" disabled={busy || sending} title={busy ? 'Đang có một tác vụ chạy' : undefined} onClick={start}>
          {sending ? 'Đang bật…' : translated ? compareLabel(translated, priceOf(status)) : 'Bật dịch đối chiếu'}
        </button>
        <Hint k="compare" />
      </div>
      {error && <p className="err" role="alert">{error}</p>}
    </div>
  )
}
