import { useEffect, useRef, useState } from 'react'
import { type VerticalControlSliderProps } from '../../types/stream-toolbar.types'

export function VerticalControlSlider({
  label,
  value,
  onCommit,
  onInteract,
}: VerticalControlSliderProps) {
  const [draftValue, setDraftValue] = useState(value)
  const isInteractingRef = useRef(false)
  const isDirtyRef = useRef(false)

  useEffect(() => {
    if (!isInteractingRef.current) setDraftValue(value)
  }, [value])

  const commit = (nextValue: number) => {
    isInteractingRef.current = false
    if (!isDirtyRef.current) return
    isDirtyRef.current = false
    onInteract()
    onCommit(nextValue)
  }

  return (
    <div
      className='absolute top-1/2 right-12 z-40 flex -translate-y-1/2 flex-col items-center gap-2 border border-neutral-700 bg-neutral-900/95 px-2 py-3 shadow-xl backdrop-blur-sm'
      onPointerDown={(event) => {
        event.stopPropagation()
        onInteract()
      }}
      onPointerMove={(event) => event.stopPropagation()}
      onPointerUp={(event) => event.stopPropagation()}
      onWheel={(event) => event.stopPropagation()}
    >
      <span className='text-[11px] font-medium text-neutral-200'>
        {draftValue}%
      </span>
      <input
        type='range'
        min={0}
        max={100}
        step={1}
        value={draftValue}
        aria-label={label}
        className='h-32 w-7 cursor-pointer accent-emerald-400 [direction:rtl] [writing-mode:vertical-lr]'
        onChange={(event) => {
          isDirtyRef.current = true
          setDraftValue(Number(event.currentTarget.value))
          onInteract()
        }}
        onPointerDown={() => {
          isInteractingRef.current = true
        }}
        onPointerUp={(event) => commit(Number(event.currentTarget.value))}
        onPointerCancel={(event) => commit(Number(event.currentTarget.value))}
        onKeyDown={() => {
          isInteractingRef.current = true
        }}
        onKeyUp={(event) => commit(Number(event.currentTarget.value))}
        onBlur={(event) => commit(Number(event.currentTarget.value))}
      />
      <span className='max-w-16 text-center text-[10px] text-neutral-400'>
        {label}
      </span>
    </div>
  )
}
