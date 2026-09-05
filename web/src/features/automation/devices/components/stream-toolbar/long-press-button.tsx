import { useEffect, useRef } from 'react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { LONG_PRESS_THRESHOLD_MS } from '../../constants/stream-toolbar.constants'
import { type LongPressButtonProps } from '../../types/stream-toolbar.types'

export function LongPressButton({
  label,
  disabled,
  className,
  children,
  onPress,
  onLongPress,
}: LongPressButtonProps) {
  const timerRef = useRef<number | null>(null)
  const longPressTriggeredRef = useRef(false)
  const pointerHandledRef = useRef(false)

  const clearTimer = () => {
    if (timerRef.current !== null) window.clearTimeout(timerRef.current)
    timerRef.current = null
  }

  useEffect(
    () => () => {
      if (timerRef.current !== null) window.clearTimeout(timerRef.current)
    },
    []
  )

  return (
    <Button
      type='button'
      size='icon'
      variant='ghost'
      disabled={disabled}
      title={label}
      className={cn('size-10 rounded-none text-neutral-200', className)}
      onContextMenu={(event) => event.preventDefault()}
      onPointerDown={(event) => {
        event.stopPropagation()
        pointerHandledRef.current = true
        longPressTriggeredRef.current = false
        event.currentTarget.setPointerCapture(event.pointerId)
        timerRef.current = window.setTimeout(() => {
          longPressTriggeredRef.current = true
          onLongPress()
        }, LONG_PRESS_THRESHOLD_MS)
      }}
      onPointerUp={(event) => {
        event.stopPropagation()
        clearTimer()
        if (!longPressTriggeredRef.current) onPress()
      }}
      onPointerCancel={(event) => {
        event.stopPropagation()
        clearTimer()
      }}
      onClick={(event) => {
        event.stopPropagation()
        if (pointerHandledRef.current) {
          pointerHandledRef.current = false
          return
        }
        onPress()
      }}
    >
      {children}
      <span className='sr-only'>{label}</span>
    </Button>
  )
}
