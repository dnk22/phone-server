import { useCallback, useEffect, useRef, useState } from 'react'
import {
  CONTROL_UPDATE_INTERVAL_MS,
  FULLSCREEN_EXIT_HIDE_DELAY_MS,
  SLIDER_AUTO_HIDE_DELAY_MS,
} from '../constants/stream-toolbar.constants'
import { type StreamToolbarControl } from '../types/stream-toolbar.types'
import {
  type DeviceRealtimeControls,
  type PowerAction,
} from '../types/stream.types'

export function useStreamToolbar(
  surfaceRef: React.RefObject<HTMLDivElement | null>,
  controls: DeviceRealtimeControls
) {
  const [activeControl, setActiveControl] = useState<StreamToolbarControl>(null)
  const [fallbackFullscreen, setFallbackFullscreen] = useState(false)
  const [browserFullscreen, setBrowserFullscreen] = useState(false)
  const [exitControlVisible, setExitControlVisible] = useState(false)
  const audioThrottle = useRef(createThrottleState())
  const brightnessThrottle = useRef(createThrottleState())
  const exitTimerRef = useRef<number | null>(null)
  const controlTimerRef = useRef<number | null>(null)
  const isFullscreen = browserFullscreen || fallbackFullscreen
  const audioLevel = controls.audioState?.level_percent ?? 0
  const brightnessLevel = controls.brightnessState?.level_percent ?? 0

  const clearExitTimer = useCallback(() => {
    if (exitTimerRef.current !== null) window.clearTimeout(exitTimerRef.current)
    exitTimerRef.current = null
  }, [])

  const clearControlTimer = useCallback(() => {
    if (controlTimerRef.current !== null)
      window.clearTimeout(controlTimerRef.current)
    controlTimerRef.current = null
  }, [])

  const closeControl = useCallback(() => {
    clearControlTimer()
    setActiveControl(null)
  }, [clearControlTimer])

  const keepControlOpen = useCallback(() => {
    clearControlTimer()
    controlTimerRef.current = window.setTimeout(
      () => setActiveControl(null),
      SLIDER_AUTO_HIDE_DELAY_MS
    )
  }, [clearControlTimer])

  const showExitControl = useCallback(() => {
    clearExitTimer()
    setExitControlVisible(true)
    exitTimerRef.current = window.setTimeout(
      () => setExitControlVisible(false),
      FULLSCREEN_EXIT_HIDE_DELAY_MS
    )
  }, [clearExitTimer])

  const revealExitControl = useCallback(() => {
    if (isFullscreen) showExitControl()
  }, [isFullscreen, showExitControl])

  useEffect(() => {
    const handleFullscreenChange = () => {
      const active = document.fullscreenElement === surfaceRef.current
      setBrowserFullscreen(active)
      if (active) showExitControl()
      else if (!fallbackFullscreen) {
        clearExitTimer()
        setExitControlVisible(false)
      }
    }
    document.addEventListener('fullscreenchange', handleFullscreenChange)
    return () =>
      document.removeEventListener('fullscreenchange', handleFullscreenChange)
  }, [clearExitTimer, fallbackFullscreen, showExitControl, surfaceRef])

  useEffect(
    () => () => {
      clearThrottle(audioThrottle.current)
      clearThrottle(brightnessThrottle.current)
      clearExitTimer()
      clearControlTimer()
    },
    [clearControlTimer, clearExitTimer]
  )

  useEffect(() => {
    const closeOnOutsidePointer = () => closeControl()
    document.addEventListener('pointerdown', closeOnOutsidePointer)
    return () =>
      document.removeEventListener('pointerdown', closeOnOutsidePointer)
  }, [closeControl])

  useEffect(() => {
    if (!fallbackFullscreen) return
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = previousOverflow
    }
  }, [fallbackFullscreen])

  const enterFullscreen = useCallback(async () => {
    const surface = surfaceRef.current
    if (!surface) return
    closeControl()
    try {
      if (surface.requestFullscreen) await surface.requestFullscreen()
      else {
        setFallbackFullscreen(true)
        showExitControl()
      }
    } catch {
      setFallbackFullscreen(true)
      showExitControl()
    }
  }, [closeControl, showExitControl, surfaceRef])

  const exitFullscreen = useCallback(async () => {
    if (document.fullscreenElement) await document.exitFullscreen()
    setFallbackFullscreen(false)
    clearExitTimer()
    setExitControlVisible(false)
  }, [clearExitTimer])

  const openAudio = useCallback(() => {
    setActiveControl('audio')
    keepControlOpen()
    controls.requestAudioState()
  }, [controls, keepControlOpen])

  const toggleAudio = useCallback(() => {
    closeControl()
    controls.toggleAudioMute()
  }, [closeControl, controls])

  const openBrightness = useCallback(() => {
    setActiveControl((current) =>
      current === 'brightness' ? null : 'brightness'
    )
    keepControlOpen()
    controls.requestBrightnessState()
  }, [controls, keepControlOpen])

  const changeAudio = useCallback(
    (value: number) => {
      keepControlOpen()
      scheduleThrottled(audioThrottle.current, value, (levelPercent) =>
        controls.setAudioState({ levelPercent })
      )
    },
    [controls, keepControlOpen]
  )

  const commitAudio = useCallback(
    (value: number) => {
      keepControlOpen()
      flushThrottle(audioThrottle.current, value, (levelPercent) =>
        controls.setAudioState({ levelPercent })
      )
    },
    [controls, keepControlOpen]
  )

  const changeBrightness = useCallback(
    (value: number) => {
      keepControlOpen()
      scheduleThrottled(
        brightnessThrottle.current,
        value,
        controls.setBrightnessState
      )
    },
    [controls, keepControlOpen]
  )

  const commitBrightness = useCallback(
    (value: number) => {
      keepControlOpen()
      flushThrottle(
        brightnessThrottle.current,
        value,
        controls.setBrightnessState
      )
    },
    [controls, keepControlOpen]
  )

  const pressPower = useCallback(
    (action: PowerAction) => {
      closeControl()
      controls.pressPower(action)
    },
    [closeControl, controls]
  )

  return {
    activeControl,
    audioLevel,
    brightnessLevel,
    isFullscreen,
    fallbackFullscreen,
    exitControlVisible,
    enterFullscreen,
    exitFullscreen,
    revealExitControl,
    closeControl,
    keepControlOpen,
    openAudio,
    toggleAudio,
    openBrightness,
    changeAudio,
    commitAudio,
    changeBrightness,
    commitBrightness,
    pressPower,
  }
}

type ThrottleState = {
  lastSentAt: number
  timer: number | null
  pendingValue: number | null
}

function createThrottleState(): ThrottleState {
  return { lastSentAt: 0, timer: null, pendingValue: null }
}

function scheduleThrottled(
  state: ThrottleState,
  value: number,
  send: (value: number) => void
) {
  state.pendingValue = value
  const elapsed = performance.now() - state.lastSentAt
  if (elapsed >= CONTROL_UPDATE_INTERVAL_MS) {
    sendPending(state, send)
  } else if (state.timer === null) {
    state.timer = window.setTimeout(
      () => sendPending(state, send),
      CONTROL_UPDATE_INTERVAL_MS - elapsed
    )
  }
}

function flushThrottle(
  state: ThrottleState,
  value: number,
  send: (value: number) => void
) {
  clearThrottle(state)
  state.lastSentAt = performance.now()
  send(value)
}

function sendPending(state: ThrottleState, send: (value: number) => void) {
  if (state.pendingValue === null) return
  const value = state.pendingValue
  state.pendingValue = null
  if (state.timer !== null) window.clearTimeout(state.timer)
  state.timer = null
  state.lastSentAt = performance.now()
  send(value)
}

function clearThrottle(state: ThrottleState) {
  if (state.timer !== null) window.clearTimeout(state.timer)
  state.timer = null
  state.pendingValue = null
}
