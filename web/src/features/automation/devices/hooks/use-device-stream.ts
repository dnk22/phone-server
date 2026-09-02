import { useCallback, useEffect, useRef, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import { automationDeviceApi } from '../api/device-api'
import { DeviceStreamClient } from '../lib/device-stream-client'
import { StreamCanvasRenderer } from '../lib/stream-canvas-renderer'
import {
  type NavigationAction,
  type StreamClientSnapshot,
  type StreamProfile,
  type StreamSession,
  type TouchAction,
} from '../types/stream.types'

const INITIAL_SNAPSHOT: StreamClientSnapshot = {
  state: 'idle',
  metadata: null,
  frameCount: 0,
  error: null,
}

type UseDeviceStreamOptions = {
  deviceId: string
  profile: StreamProfile
  enabled: boolean
}

export function useDeviceStream({
  deviceId,
  profile,
  enabled,
}: UseDeviceStreamOptions) {
  const [snapshot, setSnapshot] = useState(INITIAL_SNAPSHOT)
  const [session, setSession] = useState<StreamSession | null>(null)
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
    if (activeSession) {
      try {
        await stopStream(activeSession)
      } catch {
        // Gateway idle cleanup may have already removed the session.
      }
    }
  }, [stopStream])

  const stop = useCallback(async () => {
    generationRef.current += 1
    await releaseCurrent()
    setSnapshot(INITIAL_SNAPSHOT)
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

    setSnapshot({ ...INITIAL_SNAPSHOT, state: 'connecting' })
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
      })
      clientRef.current = client
      client.connect()
    } catch (error) {
      if (generation !== generationRef.current) return
      setSnapshot({
        ...INITIAL_SNAPSHOT,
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
  const setCanvasElement = useCallback(
    (targetId: string, canvas: HTMLCanvasElement | null) => {
      canvasRendererRef.current ??= new StreamCanvasRenderer()
      canvasRendererRef.current.attach(targetId, canvas)
    },
    []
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
    setCanvasElement,
  }
}

export type DeviceStreamController = ReturnType<typeof useDeviceStream>
