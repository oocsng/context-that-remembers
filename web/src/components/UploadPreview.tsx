import { useLayoutEffect, useRef } from 'react'

/** A chosen file shown straight from the browser, while the server is still reading the upload. */
export function UploadPreview({ file, label }: { file: File; label: string }) {
  const img = useRef<HTMLImageElement>(null)
  useLayoutEffect(() => { // before paint, so there is never a frame without the image
    const url = URL.createObjectURL(file)
    img.current!.src = url
    return () => URL.revokeObjectURL(url)
  }, [file])
  return (
    <div className="stage">
      <img ref={img} alt={label} />
    </div>
  )
}
