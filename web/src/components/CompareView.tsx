import { UNTRANSLATED, compareStats } from '../logic'
import type { components } from '../schema'

export function CompareView({ page }: { page: components['schemas']['PageOut'] }) {
  const lines = page.lines
  if (!lines) return <p className="msg">{UNTRANSLATED}</p>
  if (!page.compared) return <p className="msg">Trang này chưa có bản không sổ để so sánh.</p>
  const { n, diff, paired } = compareStats(lines)
  return (
    <div className="pane cmp">
      <div className="counters num">
        <p>Câu khác nhau <b>{diff} / {n}</b></p>
        <p>Bóng có cặp từ sổ <b>{paired} / {n}</b></p>
      </div>
      <div className="tbl-wrap" role="region" tabIndex={0} aria-label="So sánh bản dịch có sổ và không sổ">
        <table className="tbl">
          <thead>
            <tr>
              <th scope="col">#</th>
              <th scope="col">Nhật</th>
              <th scope="col">Có sổ (C1)</th>
              <th scope="col">Không sổ (C0)</th>
              <th scope="col">Cặp chốt</th>
            </tr>
          </thead>
          <tbody>
            {lines.map((l) => {
              const differs = l.vi !== l.vi_base
              return (
                <tr key={l.bubble_id} className={differs ? 'diff' : undefined}>
                  <td className="num">{l.n}{differs && <span className="sr-only"> (khác)</span>}</td>
                  <td className="ja" lang="ja">{l.ja}</td>
                  <td>{l.vi}</td>
                  <td>{l.vi_base}</td>
                  <td>{l.tokens.join(' / ')}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
