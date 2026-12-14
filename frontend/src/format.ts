import type { PaymentStatus } from './api'

const money = new Intl.NumberFormat('vi-VN')

export const vnd = (n: number) => `${money.format(n)} ₫`

export const dateTime = (iso: string) =>
  new Date(iso).toLocaleString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  })

export const date = (iso: string) => new Date(iso).toLocaleDateString('vi-VN')

export const shortId = (id: string) => id.slice(0, 8).toUpperCase()

export const STATUS_LABEL: Record<PaymentStatus, string> = {
  PENDING_OTP: 'Chờ OTP',
  PROCESSING: 'Đang xử lý',
  SUCCESS: 'Thành công',
  FAILED: 'Thất bại',
  CANCELLED: 'Đã huỷ',
  EXPIRED: 'Hết hạn',
}

export const STATUS_TONE: Record<PaymentStatus, string> = {
  PENDING_OTP: 'warn',
  PROCESSING: 'info',
  SUCCESS: 'ok',
  FAILED: 'bad',
  CANCELLED: 'muted',
  EXPIRED: 'muted',
}
