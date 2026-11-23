import { BookOpen, Settings } from 'lucide-react'
import { api, unwrap, useApi } from '../api'
import type { components } from '../schema'

type SeriesOut = components['schemas']['SeriesOut']

const NO_SPEAKERS = 'Chưa có nhãn người nói: chỉ chạy phát hiện'

export function Sidebar({ series, seriesId, onSelect, open }: { series: { data?: SeriesOut[]; error?: string }; seriesId: string | null; onSelect: (id: string) => void; open: boolean }) {
  const status = useApi(() => unwrap(api.GET('/api/status')), [])
  const groups = new Map<string, NonNullable<typeof series.data>>()
  for (const it of series.data ?? []) groups.set(it.group, [...(groups.get(it.group) ?? []), it])
  const s = status.data
  return (
    <nav className={'sidebar' + (open ? ' open' : '')} aria-label="Bộ truyện">
      <div className="name">Manga Ja → Vi</div>
      <div className="list">
        {series.error && <p className="note">Không tải được danh sách: {series.error}</p>}
        {[...groups].map(([group, items]) => (
          <section key={group}>
            <h2>{group}</h2>
            {items.map((it) => (
              <button
                key={it.id}
                className={'row' + (it.translatable ? '' : ' dim')}
                aria-current={it.id === seriesId}
                title={it.translatable ? undefined : NO_SPEAKERS}
                onClick={() => onSelect(it.id)}
              >
                <BookOpen size={15} strokeWidth={1.6} aria-hidden />
                <span className="t">{it.title}</span>
                <span className="n num" aria-label={`${it.pages} trang`}>{it.pages}</span>
              </button>
            ))}
          </section>
        ))}
      </div>
      <div className="foot">
        <span className={'dot' + (!s || s.model_error ? ' bad' : '')} aria-hidden />
        <span className="st" title={s?.model_error ?? undefined}>
          {s ? `${s.settings.model === 'live' ? 'Remote API' : 'Local'} · ${s.settings.cache ? 'có cache' : 'không cache'}` : status.error ? 'Mất kết nối' : 'Đang tải'}
        </span>
        <button className="icon-btn" aria-label="Mở cài đặt" title="Cài đặt">
          <Settings size={16} strokeWidth={1.6} aria-hidden />
        </button>
      </div>
    </nav>
  )
}
