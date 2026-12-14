import { useCallback, useEffect, useState } from 'react'
import { api, auth, type User } from './api'
import { vnd } from './format'
import Login from './pages/Login'
import PaymentPage from './pages/PaymentPage'
import History from './pages/History'

type Tab = 'pay' | 'history'

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [booting, setBooting] = useState(Boolean(auth.token))
  const [tab, setTab] = useState<Tab>('pay')

  const logout = useCallback(() => {
    auth.set(null)
    setUser(null)
    setTab('pay')
  }, [])

  const refreshUser = useCallback(async () => {
    setUser(await api.me())
  }, [])

  useEffect(() => {
    auth.onUnauthorized(logout)
    if (!auth.token) return
    refreshUser()
      .catch(() => logout())
      .finally(() => setBooting(false))
  }, [logout, refreshUser])

  if (booting) return <div className="boot">Đang tải…</div>
  if (!user) return <Login onLoggedIn={refreshUser} />

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <img src="/favicon.svg" alt="" width={28} height={28} />
          <span>iBanking</span>
        </div>
        <nav className="tabs" role="tablist">
          <button role="tab" aria-selected={tab === 'pay'} onClick={() => setTab('pay')}>
            Thanh toán học phí
          </button>
          <button role="tab" aria-selected={tab === 'history'} onClick={() => setTab('history')}>
            Lịch sử giao dịch
          </button>
        </nav>
        <div className="who">
          <div className="who-text">
            <strong>{user.full_name}</strong>
            <span>STK {user.account_number} · {vnd(user.balance)}</span>
          </div>
          <button className="btn ghost small" onClick={logout}>
            Đăng xuất
          </button>
        </div>
      </header>

      <main className="content">
        {tab === 'pay' ? (
          <PaymentPage user={user} onBalanceChange={refreshUser} onShowHistory={() => setTab('history')} />
        ) : (
          <History />
        )}
      </main>
    </div>
  )
}
