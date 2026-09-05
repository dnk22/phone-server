import { type VerticalControlSliderProps } from '../../types/stream-toolbar.types'

export function VerticalControlSlider({
  label,
  value,
  onChange,
  onCommit,
  onInteract,
}: VerticalControlSliderProps) {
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
      <span className='text-[11px] font-medium text-neutral-200'>{value}%</span>
      <input
        type='range'
        min={0}
        max={100}
        step={1}
        value={value}
        aria-label={label}
        className='h-32 w-7 cursor-pointer accent-emerald-400 [direction:rtl] [writing-mode:vertical-lr]'
        onChange={(event) => onChange(Number(event.currentTarget.value))}
        onPointerUp={(event) => onCommit(Number(event.currentTarget.value))}
        onKeyUp={(event) => onCommit(Number(event.currentTarget.value))}
      />
      <span className='max-w-16 text-center text-[10px] text-neutral-400'>
        {label}
      </span>
    </div>
  )
}
