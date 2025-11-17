import React from 'react'
import { useAppSelector } from '../hooks/redux'
import { Spin, Layout } from 'antd'

const { Content } = Layout

interface AuthGuardProps {
  children: React.ReactNode
}

const AuthGuard: React.FC<AuthGuardProps> = ({ children }) => {
  const { isAuthenticated, loading } = useAppSelector((state) => state.auth)

  if (loading) {
    return (
      <Layout style={{ height: '100vh' }}>
        <Content style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin size="large" />
        </Content>
      </Layout>
    )
  }

  if (!isAuthenticated) {
    return null // This will be handled by App.tsx redirecting to Login
  }

  return <>{children}</>
}

export default AuthGuard