import { api, unwrap, useApi } from '../api'
import { gainLabel, ratePct, signed, type Rate } from '../logic'
import type { components } from '../schema'
import { Hint } from './Hint'
import { PageStrip } from './PageStrip'

interface AddressRow { label: string; with: Rate | null; without: Rate | null }
interface Address { rows_scored: number; metrics: AddressRow[] }
interface Flashback { f1: number; precision: number; recall: number; tp: number; fp: number; fn: number; tau_mean: number | null; tau_naive: number | null; p50_ms: number; p95_ms: number }

const pct = (x: number) => `${(x * 100).toFixed(0)}%`

function Heads({ items }: { items: { label: string; value: string; sub?: string | null }[] }) {
  return (
    <dl className="heads">
      {items.map((i) => (
        <div key={i.label}>
          <dt>{i.label}</dt>
          <dd className="big num">{i.value}</dd>
          {i.sub && <dd className="sub">{i.sub}</dd>}
        </div>
      ))}
    </dl>
  )
}

/** Bars are drawn for the eye; the table below carries the same numbers for everyone else. */
function Bars({ rows }: { rows: AddressRow[] }) {
  const bar = (r: Rate | null, cls: string) => {
    const w = r ? `${(r.accuracy * 100).toFixed(1)}%` : '0%'
    return (
      <div className={'b ' + cls} style={{ '--w': w } as React.CSSProperties}>
        <i aria-hidden />
        <span className="num">{r ? w : '—'}</span>
      </div>
    )
  }
  return (
    <figure className="bars" aria-hidden>
      <figcaption>
        <span className="key on">Có sổ</span>
        <span className="key off">Không sổ</span>
        <span>% đúng</span>
      </figcaption>
      {rows.map((m) => (
        <div key={m.label} className="brow">
          <p>{m.label}</p>
          {bar(m.with, 'on')}
          {bar(m.without, 'off')}
        </div>
      ))}
    </figure>
  )
}

export function MetricsView({ sid, strip, version }: { sid: string; strip: components['schemas']['StripItem'][] | undefined; version: number }) {
  const q = useApi(
    () => Promise.all([
      unwrap(api.GET('/api/series/{sid}/metrics', { params: { path: { sid } } })),
      unwrap(api.GET('/api/status')),
    ]).then(([metrics, status]) => ({ sid, metrics, status })),
    [sid, version],
  )
  const d = q.data?.sid === sid ? q.data : undefined
  const address = d?.metrics.address as unknown as Address | null | undefined // the schema types both blocks as open dicts
  const fb = d?.metrics.flashback as unknown as Flashback | null | undefined
  const length = d?.metrics.bubble_length
  const { cache_calls: calls, cache_hits: hits } = d?.status ?? {}
  return (
    <div className="pane met">
      <p>
        <b>Minh bạch:</b> chữ, hộp thoại và người nói/người nghe lấy từ annotation đã kiểm tra (không chạy OCR hay mô hình nhận diện);
        bản dịch do mô hình thật tạo ra. Chi tiết: <code>official docs/mvp_finetune_log.md</code>.
      </p>
      {!d && <p className="empty">{q.error ?? 'Đang tải số liệu…'}</p>}
      {d && q.error && <p className="err" role="alert">Không cập nhật được số liệu: {q.error}</p>}
      {d && !d.metrics.pages_done && <p className="empty">Chưa có trang nào được dịch trong phiên này.</p>}
      {d && !!d.metrics.pages_done && (
        <p className="empty">Đã xử lý {d.metrics.pages_done} / {d.metrics.pages_total} trang. Số liệu chỉ có giá trị cho cấu hình vừa chạy.</p>
      )}
      {address && (
        <section aria-labelledby="m-addr">
          <div className="row-h"><h2 id="m-addr">Xưng hô: có sổ và không sổ</h2><Hint k="address" /></div>
          <Heads
            items={[address.metrics[1], address.metrics[0], address.metrics[5]].map((m) => ({
              label: m.label,
              value: m.with ? `${(m.with.accuracy * 100).toFixed(1)}%` : '—',
              sub: gainLabel(m.with, m.without),
            }))}
          />
          <Bars rows={address.metrics} />
          <div className="tbl-wrap">
            <table className="tbl">
              <caption className="sr-only">Sáu chỉ số xưng hô, có sổ và không sổ</caption>
              <thead>
                <tr><th scope="col">Chỉ số</th><th scope="col">Có sổ</th><th scope="col">Không sổ</th></tr>
              </thead>
              <tbody>
                {address.metrics.map((m) => (
                  <tr key={m.label}>
                    <th scope="row">{m.label}</th>
                    <td className="num">{ratePct(m.with)}</td>
                    <td className="num">{ratePct(m.without)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {d && d.metrics.pages_compared < d.metrics.pages_done && (
            <p className="empty">
              {d.metrics.pages_compared
                ? `Cả hai cột tính trên ${d.metrics.pages_compared} trang đã dịch đối chiếu; ${d.metrics.pages_done - d.metrics.pages_compared} trang còn lại chưa có bản không sổ.`
                : 'Cột Không sổ trống: chưa dịch đối chiếu trang nào.'}
            </p>
          )}
          <p className="empty">
            Chấm trên {address.rows_scored} dòng đã kiểm tra thuộc các trang đã dịch. Nhân vật trong dataset/openmantra/characters.json
            do AI soạn từ cốt truyện, chưa độc lập với người gán nhãn (xem README).
          </p>
          <details>
            <summary>Dữ liệu thô</summary>
            <pre className="prompt">{JSON.stringify(address, null, 2)}</pre>
          </details>
        </section>
      )}
      {length && (
        <section aria-labelledby="m-length">
          <h2 id="m-length">Tỷ lệ câu vừa bóng</h2>
          <Heads
            items={([
              ['Có sổ (C1)', length.c1],
              ...(length.c0 ? [['Không sổ (C0)', length.c0]] : []),
            ] as [string, components['schemas']['BubbleLengthScore']][]).map(([label, row]) => ({
              label,
              value: row.fit_rate === null ? '—' : `${(row.fit_rate * 100).toFixed(1)}%`,
              sub: `${row.fit}/${row.checked} vừa bóng · ${row.overflow} tràn · ${row.blank} trống`,
            }))}
          />
          <p className="empty">Ước lượng theo số ký tự và diện tích bóng thoại. Tỷ lệ chỉ tính các câu có bản dịch.</p>
        </section>
      )}
      {fb && (
        <section aria-labelledby="m-fb">
          <div className="row-h"><h2 id="m-fb">Phát hiện hồi tưởng</h2><Hint k="flashback" /></div>
          <Heads
            items={[
              { label: 'Flashback F1', value: pct(fb.f1), sub: `P ${pct(fb.precision)} · R ${pct(fb.recall)}` },
              { label: 'TP / FP / FN', value: `${fb.tp} / ${fb.fp} / ${fb.fn}` },
              { label: 'Kendall τ (Tier 1, trung bình)', value: signed(fb.tau_mean, 3), sub: `baseline naive ${signed(fb.tau_naive, 3)}` },
            ]}
          />
          <h3>Từng trang: hệ thống chấm và nhãn người gán</h3>
          {strip && <PageStrip strip={strip} labels />}
          <p className="empty">
            Latency mỗi trang p50 / p95: {fb.p50_ms.toFixed(0)} / {fb.p95_ms.toFixed(0)} ms (gồm cả thời gian gọi mô hình ở lần đầu; lần lấy từ cache gần như bằng 0).
          </p>
          <p className="empty">
            Bộ Manga109 chưa có người nói và bảng nhân vật, nên phần này đo hồi tưởng, không đo xưng hô. Việc bóng nào là dẫn chuyện lấy từ nhãn người gán, chưa tự phát hiện.
          </p>
          <details>
            <summary>Dữ liệu thô</summary>
            <pre className="prompt">{JSON.stringify(fb, null, 2)}</pre>
          </details>
        </section>
      )}
      {calls != null && hits != null && <p className="empty">{calls} lượt gọi mô hình mới · {hits} lần lấy từ cache</p>}
    </div>
  )
}
