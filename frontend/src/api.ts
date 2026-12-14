// Mọi request đi qua API Gateway (/api). Token lưu trong sessionStorage: đóng tab là đăng xuất.

export type User = {
  id: number
  username: string
  full_name: string
  phone: string
  email: string
  account_number: string
  balance: number
}

export type Student = {
  student_id: string
  full_name: string
  faculty: string
  class_name: string
}

export type TuitionFee = {
  id: number
  semester: string
  amount: number
  due_date: string
  status: 'UNPAID' | 'PAID'
  in_progress: boolean
  paid_at: string | null
}

export type PaymentStatus =
  | 'PENDING_OTP'
  | 'PROCESSING'
  | 'SUCCESS'
  | 'FAILED'
  | 'CANCELLED'
  | 'EXPIRED'

export type Payment = {
  id: string
  status: PaymentStatus
  student_id: string
  student_name: string
  semester: string
  amount: number
  failure_reason: string | null
  balance_after: number | null
  created_at: string
  completed_at: string | null
  otp_expires_at: string | null
  otp_attempts_left: number | null
  resends_left: number | null
  otp_sent_to?: string
  otp_sent?: boolean
}

export class ApiError extends Error {
  status: number
  code: string
  data: Record<string, unknown>

  constructor(status: number, code: string, message: string, data: Record<string, unknown>) {
    super(message)
    this.status = status
    this.code = code
    this.data = data
  }
}

const TOKEN_KEY = 'ibanking_token'
let onUnauthorized: () => void = () => {}

export const auth = {
  get token() {
    try {
      return sessionStorage.getItem(TOKEN_KEY)
    } catch {
      return null
    }
  },
  set(token: string | null) {
    try {
      if (token) sessionStorage.setItem(TOKEN_KEY, token)
      else sessionStorage.removeItem(TOKEN_KEY)
    } catch {
      /* trình duyệt chặn storage: chỉ mất tính năng nhớ phiên */
    }
  },
  onUnauthorized(fn: () => void) {
    onUnauthorized = fn
  },
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`

  let resp: Response
  try {
    resp = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Không kết nối được máy chủ', {})
  }

  const data = resp.status === 204 ? null : await resp.json().catch(() => null)
  if (!resp.ok) {
    const err = data?.error ?? {}
    if (resp.status === 401 && path !== '/auth/login') onUnauthorized()
    throw new ApiError(
      resp.status,
      err.code ?? 'UNKNOWN',
      err.message ?? `Lỗi ${resp.status}`,
      err,
    )
  }
  return data as T
}

export const api = {
  login: (username: string, password: string) =>
    request<{ access_token: string; user: Omit<User, 'balance' | 'account_number'> }>(
      'POST',
      '/auth/login',
      { username, password },
    ),
  me: () => request<User>('GET', '/me'),
  lookup: (studentId: string) =>
    request<{ student: Student; fee: TuitionFee | null }>(
      'GET',
      `/tuitions/${encodeURIComponent(studentId)}`,
    ),
  createPayment: (studentId: string) =>
    request<Payment>('POST', '/payments', { student_id: studentId, accept_terms: true }),
  resendOtp: (id: string) => request<Payment>('POST', `/payments/${id}/otp/resend`),
  confirm: (id: string, otp: string) =>
    request<Payment>('POST', `/payments/${id}/confirm`, { otp }),
  cancel: (id: string) => request<Payment>('POST', `/payments/${id}/cancel`),
  payment: (id: string) => request<Payment>('GET', `/payments/${id}`),
  history: () => request<Payment[]>('GET', '/payments'),
}
