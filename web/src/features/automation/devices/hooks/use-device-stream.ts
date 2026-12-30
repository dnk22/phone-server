import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import {
  type ControlStateMessage,
  type StreamAudioStateMessage,
} from '@shared/screen-stream'
import { toast } from 'sonner'
import { automationDeviceApi } from '../api/device-api'
import { INITIAL_STREAM_SNAPSHOT } from '../constants/stream.constants'
import { DeviceStreamClient } from '../lib/device-stream-client'
import { StreamCanvasRenderer } from '../lib/stream-canvas-renderer'
import { type UseDeviceStreamOptions } from '../types/stream-internal.types'
import {
  type DeviceStreamController,
  type NavigationAction,
  type StreamSession,
  type TouchAction,
} from '../types/stream.types'

export function useDeviceStream({
  deviceId,
  profile,
  enabled,
  viewerOnly = false,
}: UseDeviceStreamOptions): DeviceStreamController {
  const [snapshot, setSnapshot] = useState(INITIAL_STREAM_SNAPSHOT)
  const [session, setSession] = useState<StreamSession | null>(null)
  const [audioState, setAudioState] = useState<Extract<
    ControlStateMessage,
    { type: 'control.audio.state' }
  > | null>(null)
  const [brightnessState, setBrightnessState] = useState<Extract<
    ControlStateMessage,
    { type: 'control.brightness.state' }
  > | null>(null)
  const [audioForwardingState, setAudioForwardingState] =
    useState<StreamAudioStateMessage | null>(null)
  const sessionRef = useRef<StreamSession | null>(null)
  const clientRef = useRef<DeviceStreamClient | null>(null)
  const canvasRendererRef = useRef<StreamCanvasRenderer | null>(null)
  const generationRef = useRef(0)

  const { mutateAsync: createStream, isPending: isStarting } = useMutation({
    mutationFn: () => automationDeviceApi.createStream(deviceId, profile),
  })
  const { mutateAsync: stopStream, isPending: isStopping } = useMutation({
    mutationFn: (activeSession: StreamSession) =>
      automationDeviceApi.stopStream(deviceId, activeSession.session_id),
  })

  const releaseCurrent = useCallback(async () => {
    clientRef.current?.close()
    clientRef.current = null
    canvasRendererRef.current?.clearFrame()
    const activeSession = sessionRef.current
    sessionRef.current = null
    setSession(null)
    setAudioState(null)
    setBrightnessState(null)
    setAudioForwardingState(null)
    if (activeSession && !viewerOnly) {
      try {
        await stopStream(activeSession)
      } catch {
        // Gateway idle cleanup may have already removed the session.
      }
    }
  }, [stopStream, viewerOnly])

  const stop = useCallback(async () => {
    generationRef.current += 1
    await releaseCurrent()
    setSnapshot(INITIAL_STREAM_SNAPSHOT)
  }, [releaseCurrent])

  const dispose = useCallback(() => {
    generationRef.current += 1
    clientRef.current?.close()
    clientRef.current = null
    canvasRendererRef.current?.clearFrame()
    sessionRef.current = null
  }, [])

  const start = useCallback(async () => {
    const generation = generationRef.current + 1
    generationRef.current = generation
    await releaseCurrent()
    if (generation !== generationRef.current) return

    setSnapshot({ ...INITIAL_STREAM_SNAPSHOT, state: 'connecting' })
    try {
      const nextSession = await createStream()
      if (generation !== generationRef.current) {
        // An unobserved session is reclaimed by the Gateway idle timeout.
        return
      }

      sessionRef.current = nextSession
      setSession(nextSession)
      const client = new DeviceStreamClient({
        session: nextSession,
        onSnapshot: setSnapshot,
        onFrame: (frame) => {
          canvasRendererRef.current ??= new StreamCanvasRenderer()
          canvasRendererRef.current.draw(frame)
        },
        onControlState: (message) => {
          if (message.type === 'control.audio.state') setAudioState(message)
          else if (message.type === 'control.brightness.state')
            setBrightnessState(message)
          else toast.error(message.message)
        },
        onAudioForwardingState: setAudioForwardingState,
        onAudioPlaybackError: (message) => toast.error(message),
      })
      clientRef.current = client
      client.connect()
    } catch (error) {
      if (generation !== generationRef.current) return
      setSnapshot({
        ...INITIAL_STREAM_SNAPSHOT,
        state: 'unavailable',
        error: getApiErrorMessage(error),
      })
    }
  }, [createStream, releaseCurrent])

  useEffect(() => {
    const lifecycleTimer = window.setTimeout(() => {
      if (enabled) void start()
      else void stop()
    })
    return () => {
      window.clearTimeout(lifecycleTimer)
      dispose()
    }
  }, [dispose, enabled, start, stop])

  const sendTouch = useCallback(
    (action: TouchAction, pointerId: number, x: number, y: number) =>
      clientRef.current?.sendTouch(action, pointerId, x, y),
    []
  )
  const sendScroll = useCallback(
    (x: number, y: number, deltaX: number, deltaY: number) =>
      clientRef.current?.sendScroll(x, y, deltaX, deltaY),
    []
  )
  const sendNavigation = useCallback(
    (action: NavigationAction) => clientRef.current?.sendNavigation(action),
    []
  )
  const requestAudioState = useCallback(
    () => clientRef.current?.requestAudioState(),
    []
  )
  const updateAudioState = useCallback(
    (value: { levelPercent?: number; muted?: boolean }) =>
      clientRef.current?.setAudioState(value),
    []
  )
  const toggleAudioMute = useCallback(
    () => clientRef.current?.toggleAudioMute(),
    []
  )
  const requestAudioForwardingState = useCallback(
    () => clientRef.current?.requestAudioForwardingState(),
    []
  )
  const toggleAudioForwarding = useCallback(async () => {
    await clientRef.current?.toggleAudioForwarding()
  }, [])
  const requestBrightnessState = useCallback(
    () => clientRef.current?.requestBrightnessState(),
    []
  )
  const updateBrightnessState = useCallback(
    (levelPercent: number) =>
      clientRef.current?.setBrightnessState(levelPercent),
    []
  )
  const pressPower = useCallback(
    (action: 'press' | 'long_press') => clientRef.current?.pressPower(action),
    []
  )
  const setCanvasElement = useCallback(
    (targetId: string, canvas: HTMLCanvasElement | null) => {
      canvasRendererRef.current ??= new StreamCanvasRenderer()
      canvasRendererRef.current.attach(targetId, canvas)
    },
    []
  )
  const realtimeControls = useMemo(
    () => ({
      ready: snapshot.state === 'live',
      canControl: session?.viewer.can_control ?? false,
      audioState,
      audioForwardingState,
      brightnessState,
      requestAudioState,
      toggleAudioMute,
      setAudioState: updateAudioState,
      requestAudioForwardingState,
      toggleAudioForwarding,
      requestBrightnessState,
      setBrightnessState: updateBrightnessState,
      pressPower,
    }),
    [
      audioState,
      audioForwardingState,
      brightnessState,
      pressPower,
      requestAudioState,
      requestAudioForwardingState,
      requestBrightnessState,
      session?.viewer.can_control,
      snapshot.state,
      toggleAudioMute,
      toggleAudioForwarding,
      updateAudioState,
      updateBrightnessState,
    ]
  )

  return {
    snapshot,
    session,
    canControl: session?.viewer.can_control ?? false,
    isStarting,
    isStopping,
    retry: start,
    stop,
    sendTouch,
    sendScroll,
    sendNavigation,
    realtimeControls,
    setCanvasElement,
  }
}
