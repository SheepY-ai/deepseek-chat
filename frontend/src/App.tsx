import { useState } from 'react'
import { getToken, setToken, clearToken } from './api/client'
import AuthPage from './auth/AuthPage'
import ChatPage from './chat/ChatPage'

export default function App() {
  const [token, setTokenState] = useState<string | null>(getToken())

  const handleLogin = (accessToken: string) => {
    setToken(accessToken)
    setTokenState(accessToken)
  }

  const handleLogout = () => {
    clearToken()
    setTokenState(null)
  }

  return token ? (
    <ChatPage onLogout={handleLogout} />
  ) : (
    <AuthPage onLogin={handleLogin} />
  )
}
