import { useEffect, useRef, useState } from 'react'
import { unwrap, uploadForm } from '../api'
import type { JobOut } from '../useJob'

interface Props {
  open: boolean
  onClose(): void
  onStarted(sid: string, files: File[]): void
}

export function UploadDialog(p: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    if (p.open && !dialog.current?.open) dialog.current?.showModal()
  }, [p.open])

  const send = async (form: HTMLFormElement) => {
    const { title, files } = form.elements as unknown as { title: HTMLInputElement; files: HTMLInputElement }
    setError(null)
    setBusy(true)
    try {
      // plain fetch: openapi-fetch types a multipart body as JSON
      const chosen = [...files.files!] // closing the dialog resets the form
      const r = await fetch('/api/uploads', { method: 'POST', body: uploadForm(title.value, chosen) })
      const body = await r.json().catch(() => null)
      const job = await unwrap<JobOut>(Promise.resolve(r.ok ? { data: body, response: r } : { error: body, response: r }))
      dialog.current?.close()
      p.onStarted(job.series_id, chosen)
    } catch (e) {
      setError((e as Error).message) // the dialog stays open, so the chosen files stay
    } finally {
      setBusy(false)
    }
  }

  return (
    <dialog
      ref={dialog}
      className="sheet"
      aria-labelledby="upload-title"
      onCancel={(e) => busy && e.preventDefault()} // the answer, good or bad, needs somewhere to land
      onClose={(e) => {
        e.currentTarget.querySelector('form')?.reset()
        setError(null)
        p.onClose()
      }}
    >
      <form onSubmit={(e) => { e.preventDefault(); send(e.currentTarget) }}>
        <h2 id="upload-title">Tải trang lên</h2>
        <div className="field stack">
          <label htmlFor="u-title">Tên bộ truyện</label>
          <input id="u-title" name="title" type="text" autoComplete="off" />
        </div>
        <div className="field stack">
          <label htmlFor="u-files">Ảnh các trang</label>
          <input id="u-files" name="files" type="file" multiple required accept="image/png,image/jpeg,image/webp" aria-describedby="u-limits" />
          <p id="u-limits" className="limits">Tối đa 40 trang, mỗi ảnh 20 MB, định dạng PNG, JPEG hoặc WebP.</p>
        </div>
        {error && <p className="err" role="alert">{error}</p>}
        <div className="actions">
          <button type="button" className="btn-quiet" disabled={busy} onClick={() => dialog.current?.close()}>Huỷ</button>
          <button className="btn-primary" disabled={busy}>{busy ? 'Đang gửi…' : 'Tải lên'}</button>
        </div>
      </form>
    </dialog>
  )
}
