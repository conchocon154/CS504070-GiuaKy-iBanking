import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api, ApiError, type Payment } from '../api'
import { shortId, vnd } from '../format'

const TERMINAL = ['SUCCESS', 'FAILED', 'CANCELLED', 'EXPIRED']

function secondsLeft(iso: string | null) {
  if (!iso) return 0
  return Math.max(0, Math.round((new Date(iso).getTime() - Date.now()) / 1000))
}

export default function OtpStep({
  payment: initial,
  onFinished,
}: {
  payment: Payment
  onFinished: (p: Payment) => void
}) {
  const [payment, setPayment] = useState(initial)
  const [otp, setOtp] = useState('')
  const [left, setLeft] = useState(() => secondsLeft(initial.otp_expires_at))
  const [error, setError] = useState('')
  const [info, setInfo] = useState(
    initial.otp_sent === false ? '' : `Mã OTP đã được gửi tới ${initial.otp_sent_to ?? 'email của bạn'}.`,
  )
  const [busy, setBusy] = useState<'' | 'confirm' | 'resend' | 'cancel'>('')
  const inputRef = useRef<HTMLInputElement>(null)

  // Ô OTP bị khoá trong lúc chờ phản hồi; mở lại thì đặt con trỏ vào để nhập tiếp.
  useEffect(() => {
    if (!busy) inputRef.current?.focus()
  }, [busy])

  useEffect(() => {
    setLeft(secondsLeft(payment.otp_expires_at))
    const t = setInterval(() => setLeft(secondsLeft(payment.otp_expires_at)), 1000)
    return () => clearInterval(t)
  }, [payment.otp_expires_at])

  useEffect(() => {
    if (initial.otp_sent === false) setError('Không gửi được email OTP. Hãy bấm "Gửi lại mã".')
  }, [initial.otp_sent])

  // Sau khi OTP hợp lệ mà saga chưa xong (PROCESSING) thì hỏi lại trạng thái mỗi 2 giây.
  async function waitForResult(p: Payment) {
    let cur = p
    while (!TERMINAL.includes(cur.status)) {
      await new Promise((r) => setTimeout(r, 2000))
      cur = await api.payment(cur.id)
    }
    onFinished(cur)
  }

  async function confirm(e: FormEvent) {
    e.preventDefault()
    setBusy('confirm')
    setError('')
    try {
      await waitForResult(await api.confirm(payment.id, otp))
    } catch (err) {
      if (!(err instanceof ApiError)) {
        setError('Không kết nối được máy chủ')
      } else if (err.code === 'OTP_INVALID') {
        setError(`Mã OTP không đúng. Còn ${err.data.attempts_left} lần thử.`)
        setPayment((p) => ({ ...p, otp_attempts_left: Number(err.data.attempts_left) }))
        setOtp('')
      } else if (['OTP_EXPIRED', 'OTP_ATTEMPTS_EXCEEDED', 'PAYMENT_NOT_PENDING'].includes(err.code)) {
        onFinished(await api.payment(payment.id))
        return
      } else {
        setError(err.message)
      }
    } finally {
      setBusy('')
    }
  }

  async function resend() {
    setBusy('resend')
    setError('')
    setInfo('')
    try {
      const p = await api.resendOtp(payment.id)
      setPayment(p)
      setOtp('')
      if (p.otp_sent) setInfo(`Đã gửi mã mới tới ${p.otp_sent_to}. Mã cũ không còn dùng được.`)
      else setError('Không gửi được email OTP, vui lòng thử lại.')
    } catch (err) {
      if (err instanceof ApiError && err.code === 'PAYMENT_NOT_PENDING') {
        onFinished(await api.payment(payment.id))
        return
      }
      setError(err instanceof ApiError ? err.message : 'Không gửi lại được mã')
    } finally {
      setBusy('')
    }
  }

  async function cancel() {
    setBusy('cancel')
    try {
      onFinished(await api.cancel(payment.id))
    } catch {
      onFinished(await api.payment(payment.id))
    } finally {
      setBusy('')
    }
  }

  const expired = left === 0
  const mm = String(Math.floor(left / 60)).padStart(2, '0')
  const ss = String(left % 60).padStart(2, '0')

  return (
    <div className="otp-wrap">
      <form className="card otp-card" onSubmit={confirm}>
        <h2>Xác thực giao dịch</h2>
        <dl className="kv">
          <dt>Mã giao dịch</dt>
          <dd>{shortId(payment.id)}</dd>
          <dt>Sinh viên</dt>
          <dd>
            {payment.student_name} · {payment.student_id}
          </dd>
          <dt>Học kỳ</dt>
          <dd>{payment.semester}</dd>
          <dt>Số tiền</dt>
          <dd className="accent">{vnd(payment.amount)}</dd>
        </dl>

        {info && <p className="alert info">{info}</p>}

        <label className="field">
          <span>Nhập mã OTP 6 số</span>
          <input
            ref={inputRef}
            className="otp-input"
            inputMode="numeric"
            autoComplete="one-time-code"
            autoFocus
            maxLength={6}
            value={otp}
            disabled={expired || Boolean(busy)}
            onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
            aria-describedby="otp-timer"
          />
        </label>

        <div className="otp-meta" id="otp-timer">
          {expired ? (
            <span className="neg">Mã OTP đã hết hạn</span>
          ) : (
            <span>
              Hết hạn sau <strong className={left <= 30 ? 'neg' : ''}>{mm}:{ss}</strong>
            </span>
          )}
          {payment.otp_attempts_left != null && !expired && (
            <span>Còn {payment.otp_attempts_left} lần nhập</span>
          )}
        </div>

        {error && (
          <p className="alert bad" role="alert">
            {error}
          </p>
        )}

        {expired ? (
          <button type="button" className="btn primary block" onClick={() => api.payment(payment.id).then(onFinished)}>
            Kết thúc giao dịch
          </button>
        ) : (
          <button className="btn primary block" disabled={otp.length !== 6 || Boolean(busy)}>
            {busy === 'confirm' ? 'Đang xử lý giao dịch…' : 'Xác nhận thanh toán'}
          </button>
        )}

        <div className="otp-links">
          <button
            type="button"
            className="btn ghost small"
            onClick={resend}
            disabled={expired || Boolean(busy) || payment.resends_left === 0}
          >
            {busy === 'resend' ? 'Đang gửi…' : `Gửi lại mã${payment.resends_left != null ? ` (${payment.resends_left})` : ''}`}
          </button>
          <button type="button" className="btn ghost small danger" onClick={cancel} disabled={Boolean(busy)}>
            Huỷ giao dịch
          </button>
        </div>
      </form>
    </div>
  )
}
