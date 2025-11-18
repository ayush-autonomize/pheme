import React, { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout, Spin } from 'antd'
import { useAppDispatch, useAppSelector } from './hooks/redux'
import { initializeAuth } from './store/slices/authSlice'

import AuthGuard from './components/AuthGuard'
import AppLayout from './components/Layout/AppLayout'
import Dashboard from './pages/Dashboard'
import Tickets from './pages/Tickets'
import TicketDetail from './pages/TicketDetail'
import OnCallSchedule from './pages/OnCallSchedule'
import TeamManagement from './pages/TeamManagement'
import Analytics from './pages/Analytics'
import Login from './pages/Login'

const { Content } = Layout

function App() {
  const dispatch = useAppDispatch()
  const { isInitialized, isAuthenticated } = useAppSelector((state) => state.auth)

  useEffect(() => {
    console.log('Initializing authentication...')
    dispatch(initializeAuth())
  }, [dispatch])

  if (!isInitialized) {
    return (
      <Layout style={{ height: '100vh' }}>
        <Content style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin size="large" />
        </Content>
      </Layout>
    )
  }

  if (!isAuthenticated) {
    return <Login />
  }

  return (
    <AuthGuard>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/tickets" element={<Tickets />} />
          <Route path="/tickets/:ticketId" element={<TicketDetail />} />
          <Route path="/schedule" element={<OnCallSchedule />} />
          <Route path="/team" element={<TeamManagement />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AppLayout>
    </AuthGuard>
  )
}

export default App