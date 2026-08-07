import axios from 'axios'

export type ApiError = {
  status: number
  code: string
  message: string
  field?: string | null
  details?: unknown
}

type ErrorResponseBody = {
  error?: {
    code?: unknown
    message?: unknown
    field?: unknown
    details?: unknown
  }
}

const DEFAULT_ERROR: ApiError = {
  status: 0,
  code: 'UNKNOWN_ERROR',
  message: 'Something went wrong.',
  field: null,
  details: null,
}

export function normalizeApiError(error: unknown): ApiError {
  if (!axios.isAxiosError(error)) {
    return DEFAULT_ERROR
  }

  if (error.code === 'ECONNABORTED') {
    return {
      status: 0,
      code: 'REQUEST_TIMEOUT',
      message: 'The request timed out. Please try again.',
      field: null,
      details: null,
    }
  }

  if (!error.response) {
    return {
      status: 0,
      code: 'NETWORK_ERROR',
      message: 'Unable to connect to the server. Please try again.',
      field: null,
      details: null,
    }
  }

  const data = error.response.data as ErrorResponseBody
  const apiError = data?.error

  if (!apiError || typeof apiError !== 'object') {
    return {
      status: error.response.status,
      code: 'HTTP_ERROR',
      message: 'The server returned an unexpected error.',
      field: null,
      details: data,
    }
  }

  return {
    status: error.response.status,
    code: typeof apiError.code === 'string' ? apiError.code : 'HTTP_ERROR',
    message:
      typeof apiError.message === 'string'
        ? apiError.message
        : 'The server returned an unexpected error.',
    field: typeof apiError.field === 'string' ? apiError.field : null,
    details: apiError.details ?? null,
  }
}

export function getApiErrorMessage(error: unknown): string {
  return normalizeApiError(error).message
}
