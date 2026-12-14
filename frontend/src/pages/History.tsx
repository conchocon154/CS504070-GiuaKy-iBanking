import { useEffect, useState } from 'react'
import { api, ApiError, type Payment } from '../api'
import { dateTime, shortId, STATUS_LABEL, STATUS_TONE, vnd } from '../format'

export default function History() {
  const [items, setItems] = useState<Payment[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .history()
      .then(setItems)
      .catch((e) => setError(e instanceof ApiError ? e.message : 'Không tải được lịch sử'))
  }, [])

  if (error) return <p className="alert bad">{error}</p>
  if (!items) return <p className="hint">Đang tải…</p>

  return (
    <section className="card">
      <h2 className="section-title">Lịch sử giao dịch</h2>
      {items.length === 0 ? (
        <p className="hint">Chưa có giao dịch nào.</p>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Thời gian</th>
                <th>Mã GD</th>
                <th>MSSV</th>
                <th>Sinh viên</th>
                <th>Học kỳ</th>
                <th className="num">Số tiền</th>
                <th>Trạng thái</th>
                <th className="num">Số dư sau GD</th>
              </tr>
            </thead>
            <tbody>
              {items.map((p) => (
                <tr key={p.id}>
                  <td>{dateTime(p.created_at)}</td>
                  <td className="mono">{shortId(p.id)}</td>
                  <td className="mono">{p.student_id}</td>
                  <td>{p.student_name}</td>
                  <td>{p.semester}</td>
                  <td className="num">{vnd(p.amount)}</td>
                  <td>
                    <span className={`badge ${STATUS_TONE[p.status]}`} title={p.failure_reason ?? ''}>
                      {STATUS_LABEL[p.status]}
                    </span>
                  </td>
                  <td className="num">{p.balance_after != null ? vnd(p.balance_after) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
