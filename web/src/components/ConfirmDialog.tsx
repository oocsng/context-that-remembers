import { useId, type ReactNode, type Ref } from 'react'

interface Props {
  ref: Ref<HTMLDialogElement> // the caller opens it with showModal()
  title: string
  ok: string
  danger?: boolean
  children: ReactNode
  onOk(): void
}

export function ConfirmDialog({ ref, title, ok, danger, children, onOk }: Props) {
  const id = useId()
  return (
    <dialog
      ref={ref}
      className="confirm"
      aria-labelledby={id}
      onClose={(e) => {
        const yes = e.currentTarget.returnValue === 'ok'
        e.currentTarget.returnValue = '' // Esc sets no value; do not let the last choice leak into it
        if (yes) onOk()
      }}
    >
      <h2 id={id}>{title}</h2>
      <p>{children}</p>
      {/* the safe button comes first, so the modal opens focused on it */}
      <form method="dialog">
        <button className="btn-quiet" value="cancel">Huỷ</button>
        <button className={'btn-primary' + (danger ? ' danger' : '')} value="ok">{ok}</button>
      </form>
    </dialog>
  )
}
