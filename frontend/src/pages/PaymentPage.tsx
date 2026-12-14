import { useEffect, useRef, useState } from 'react'
import { api, ApiError, type Payment, type Student, type TuitionFee, type User } from '../api'
import { date, vnd } from '../format'
import OtpStep from '../components/OtpStep'
import Receipt from '../components/Receipt'
import Terms from '../components/Terms'

type Lookup =
  | { state: 'idle' }
  | { state: 'loading' }
  | { state: 'found'; student: Student; fee: TuitionFee | null }
  | { state: 'error'; message: string }

const MSSV_RE = /^[0-9A-Za-z]{8}$/

type Props = {
  user: User
  onBalanceChange: () => Promise<void>
  onShowHistory: () => void
}

export default function PaymentPage({ user, onBalanceChange, onShowHistory }: Props) {
  const [studentId, setStudentId] = useState('')
  const [lookup, setLookup] = useState<Lookup>({ state: 'idle' })
  const [agreed, setAgreed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [pending, setPending] = useState<Payment | null>(null)
  const [result, setResult] = useState<Payment | null>(null)
  const [reload, setReload] = useState(0)
  const seq = useRef(0)

  // Mở lại trang khi đang có giao dịch chờ OTP thì đưa người dùng về bước nhập OTP.
  useEffect(() => {
    api
      .history()
      .then((list) => {
        const open = list.find((p) => p.status === 'PENDING_OTP')
        if (open) setPending(open)
      })
      .catch(() => {})
  }, [])

  // Tự tra cứu khi MSSV đủ 8 ký tự, chờ 350 ms sau lần gõ cuối. Tra cứu lại cùng MSSV
  // (do reload) thì cập nhật âm thầm, không nháy trạng thái "Đang tra cứu".
  const lastSid = useRef('')
  useEffect(() => {
    const sid = studentId.trim().toUpperCase()
    if (!sid) {
      setLookup({ state: 'idle' })
      return
    }
    if (!MSSV_RE.test(sid)) {
      setLookup(
        sid.length < 8
          ? { state: 'idle' }
          : { state: 'error', message: 'MSSV gồm đúng 8 ký tự chữ và số' },
      )
      return
    }
    const refresh = sid === lastSid.current
    lastSid.current = sid
    const id = ++seq.current
    if (!refresh) setLookup({ state: 'loading' })
    const timer = setTimeout(
      () => {
        api
          .lookup(sid)
          .then((r) => id === seq.current && setLookup({ state: 'found', ...r }))
          .catch(
            (e) =>
              id === seq.current &&
              setLookup({ state: 'error', message: e instanceof ApiError ? e.message : 'Lỗi tra cứu' }),
          )
      },
      refresh ? 0 : 350,
    )
    return () => clearTimeout(timer)
  }, [studentId, reload])

  // Khoản học phí đang bị giao dịch khác giữ chỗ: hỏi lại mỗi 5 giây, người kia huỷ hoặc
  // hết hạn thì nút xác nhận tự bật lại và thông báo lỗi cũ được xoá.
  const errorCode = useRef('')
  useEffect(() => {
    if (lookup.state !== 'found') return
    if (lookup.fee?.in_progress) {
      const t = setTimeout(() => setReload((n) => n + 1), 5000)
      return () => clearTimeout(t)
    }
    if (errorCode.current === 'TUITION_IN_PROGRESS') {
      errorCode.current = ''
      setError('')
    }
  }, [lookup])

  const fee = lookup.state === 'found' ? lookup.fee : null
  const amount = fee?.status === 'UNPAID' ? fee.amount : 0

  let blocker = ''
  if (lookup.state !== 'found') blocker = 'Nhập MSSV để tra cứu học phí'
  else if (!fee || fee.status === 'PAID') blocker = 'Sinh viên này không còn khoản học phí cần thanh toán'
  else if (fee.in_progress) blocker = 'Khoản học phí đang được thanh toán trong giao dịch khác'
  else if (user.balance < fee.amount) blocker = 'Số dư khả dụng không đủ để thanh toán'
  else if (!agreed) blocker = 'Bạn cần đồng ý với điều khoản sử dụng'

  async function submit() {
    if (blocker || lookup.state !== 'found') return
    setBusy(true)
    setError('')
    try {
      setPending(await api.createPayment(lookup.student.student_id))
    } catch (e) {
      if (e instanceof ApiError && e.code === 'PAYMENT_IN_PROGRESS') {
        const open = (await api.history()).find((p) => p.status === 'PENDING_OTP')
        if (open) {
          setPending(open)
          return
        }
      }
      errorCode.current = e instanceof ApiError ? e.code : ''
      setError(e instanceof ApiError ? e.message : 'Không tạo được giao dịch')
      // Trạng thái học phí hoặc số dư có thể đã đổi: tải lại cho khớp.
      setReload((n) => n + 1)
      onBalanceChange()
    } finally {
      setBusy(false)
    }
  }

  function finish(p: Payment) {
    setPending(null)
    setResult(p)
    onBalanceChange()
  }

  function restart() {
    setResult(null)
    setStudentId('')
    setAgreed(false)
    setError('')
  }

  if (result) return <Receipt payment={result} onNew={restart} onShowHistory={onShowHistory} />
  if (pending) return <OtpStep payment={pending} onFinished={finish} />

  return (
    <div className="pay-grid">
      <section className="card">
        <h2 className="section-title">
          <span className="step">a</span> Người nộp tiền
        </h2>
        <div className="readonly-grid">
          <ReadOnly label="Họ và tên" value={user.full_name} />
          <ReadOnly label="Số điện thoại" value={user.phone} />
          <ReadOnly label="Email" value={user.email} wide />
        </div>
        <p className="hint">Thông tin lấy từ tài khoản đang đăng nhập và không chỉnh sửa được.</p>
      </section>

      <section className="card">
        <h2 className="section-title">
          <span className="step">b</span> Thông tin học phí
        </h2>
        <label className="field">
          <span>Mã số sinh viên (MSSV)</span>
          <input
            value={studentId}
            onChange={(e) => setStudentId(e.target.value.toUpperCase())}
            placeholder="VD: 521H0123"
            maxLength={10}
            autoComplete="off"
            spellCheck={false}
          />
        </label>
        {lookup.state === 'loading' && <p className="hint">Đang tra cứu…</p>}
        {lookup.state === 'error' && <p className="alert bad">{lookup.message}</p>}
        {lookup.state === 'found' && (
          <div className="student">
            <ReadOnly label="Họ và tên sinh viên" value={lookup.student.full_name} />
            <ReadOnly
              label="Khoa · Lớp"
              value={`${lookup.student.faculty} · ${lookup.student.class_name}`}
            />
            {fee ? (
              <>
                <ReadOnly label="Học kỳ" value={fee.semester} />
                <ReadOnly label="Hạn nộp" value={date(fee.due_date)} />
                <div className="amount-row">
                  <span>Học phí cần thanh toán</span>
                  {fee.status === 'PAID' ? (
                    <span className="badge ok">Đã thanh toán</span>
                  ) : (
                    <strong>{vnd(fee.amount)}</strong>
                  )}
                </div>
                {fee.in_progress && (
                  <p className="alert warn">Khoản này đang được thanh toán trong một giao dịch khác.</p>
                )}
              </>
            ) : (
              <p className="alert muted">Sinh viên chưa có khoản học phí nào.</p>
            )}
          </div>
        )}
        <p className="hint">Chỉ thanh toán toàn bộ khoản học phí, không thanh toán một phần.</p>
      </section>

      <section className="card span-2">
        <h2 className="section-title">
          <span className="step">c</span> Thông tin thanh toán
        </h2>
        <div className="summary">
          <div>
            <span>Số dư khả dụng</span>
            <strong>{vnd(user.balance)}</strong>
          </div>
          <div>
            <span>Số tiền cần thanh toán</span>
            <strong className="accent">{amount ? vnd(amount) : '—'}</strong>
          </div>
          <div>
            <span>Số dư sau giao dịch</span>
            <strong className={amount > user.balance ? 'neg' : ''}>
              {amount ? vnd(user.balance - amount) : '—'}
            </strong>
          </div>
        </div>

        <Terms />
        <label className="check">
          <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
          <span>Tôi đã đọc và đồng ý với các thoả thuận và điều khoản của hệ thống.</span>
        </label>

        {error && (
          <p className="alert bad" role="alert">
            {error}
          </p>
        )}
        <div className="actions">
          {blocker && <span className="hint">{blocker}</span>}
          <button className="btn primary" disabled={Boolean(blocker) || busy} onClick={submit}>
            {busy ? 'Đang tạo giao dịch…' : 'Xác nhận giao dịch'}
          </button>
        </div>
      </section>
    </div>
  )
}

function ReadOnly({ label, value, wide }: { label: string; value: string; wide?: boolean }) {
  return (
    <div className={`readonly${wide ? ' wide' : ''}`}>
      <span>{label}</span>
      <div>{value}</div>
    </div>
  )
}
