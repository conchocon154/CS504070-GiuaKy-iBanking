import { useState, type FormEvent } from 'react'
import { api, auth, ApiError } from '../api'

export default function Login({ onLoggedIn }: { onLoggedIn: () => Promise<void> }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const res = await api.login(username.trim(), password)
      auth.set(res.access_token)
      await onLoggedIn()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Đăng nhập thất bại')
      auth.set(null)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login">
      <section className="login-hero">
        <div className="brand light">
          <img src="/favicon.svg" alt="" width={32} height={32} />
          <span>iBanking</span>
        </div>
        <h1>Thanh toán học phí TDTU</h1>
        <p>
          Đóng toàn bộ học phí cho bạn hoặc cho sinh viên khác bằng số dư tài khoản. Mỗi giao
          dịch được xác thực bằng mã OTP gửi qua email.
        </p>
        <ul>
          <li>Tra cứu học phí theo MSSV</li>
          <li>Xác thực OTP, hiệu lực 5 phút</li>
          <li>Email xác nhận sau khi thanh toán</li>
        </ul>
      </section>

      <section className="login-panel">
        <form className="card login-card" onSubmit={submit}>
          <h2>Đăng nhập</h2>
          <label className="field">
            <span>Tên đăng nhập</span>
            <input
              autoFocus
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Mật khẩu</span>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {error && (
            <p className="alert bad" role="alert">
              {error}
            </p>
          )}
          <button className="btn primary block" disabled={busy || !username || !password}>
            {busy ? 'Đang đăng nhập…' : 'Đăng nhập'}
          </button>
          <p className="hint">
            Tài khoản mẫu: <code>nguyenvana</code>, <code>lethib</code>,{' '}
            <code>tranc</code>. Mật khẩu <code>Demo@123</code>.
          </p>
        </form>
      </section>
    </div>
  )
}
