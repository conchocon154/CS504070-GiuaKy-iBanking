import type { Payment } from '../api'
import { dateTime, shortId, STATUS_LABEL, vnd } from '../format'

export default function Receipt({
  payment,
  onNew,
  onShowHistory,
}: {
  payment: Payment
  onNew: () => void
  onShowHistory: () => void
}) {
  const ok = payment.status === 'SUCCESS'
  return (
    <div className="otp-wrap">
      <div className="card receipt">
        <div className={`receipt-icon ${ok ? 'ok' : 'bad'}`} aria-hidden>
          {ok ? '✓' : '!'}
        </div>
        <h2>{ok ? 'Thanh toán thành công' : `Giao dịch ${STATUS_LABEL[payment.status].toLowerCase()}`}</h2>
        {ok ? (
          <p className="hint center">Email xác nhận đã được gửi tới hộp thư của bạn.</p>
        ) : (
          <p className="alert bad">{payment.failure_reason ?? 'Giao dịch không thành công'}</p>
        )}
        <dl className="kv">
          <dt>Mã giao dịch</dt>
          <dd>{shortId(payment.id)}</dd>
          {payment.completed_at && (
            <>
              <dt>Thời gian</dt>
              <dd>{dateTime(payment.completed_at)}</dd>
            </>
          )}
          <dt>MSSV</dt>
          <dd>{payment.student_id}</dd>
          <dt>Sinh viên</dt>
          <dd>{payment.student_name}</dd>
          <dt>Học kỳ</dt>
          <dd>{payment.semester}</dd>
          <dt>Số tiền</dt>
          <dd className="accent">{vnd(payment.amount)}</dd>
          {ok && payment.balance_after != null && (
            <>
              <dt>Số dư còn lại</dt>
              <dd>{vnd(payment.balance_after)}</dd>
            </>
          )}
        </dl>
        <div className="otp-links">
          <button className="btn primary" onClick={onNew}>
            Thanh toán khoản khác
          </button>
          <button className="btn ghost" onClick={onShowHistory}>
            Xem lịch sử
          </button>
        </div>
      </div>
    </div>
  )
}
