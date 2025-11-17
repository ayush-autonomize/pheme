import React from 'react'
import { Layout, Card, Button, Typography, Space } from 'antd'
import { LoginOutlined } from '@ant-design/icons'
import { useAppDispatch } from '../hooks/redux'
import { login } from '../store/slices/authSlice'

const { Content } = Layout
const { Title, Text } = Typography

const Login: React.FC = () => {
  const dispatch = useAppDispatch()

  const handleLogin = () => {
    dispatch(login())
  }

  return (
    <Layout style={{ height: '100vh', backgroundColor: '#f0f2f5' }}>
      <Content style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <Card style={{ width: 400, textAlign: 'center' }}>
          <Space direction="vertical" size="large" style={{ width: '100%' }}>
            <div>
              <Title level={2} style={{ marginBottom: 8 }}>
                Pheme
              </Title>
              <Text type="secondary">Platform Engineering Support System</Text>
            </div>
            
            <div>
              <Text>Please sign in to access the support dashboard</Text>
            </div>
            
            <Button
              type="primary"
              size="large"
              icon={<LoginOutlined />}
              onClick={handleLogin}
              style={{ width: '100%' }}
            >
              Sign in with Keycloak
            </Button>
          </Space>
        </Card>
      </Content>
    </Layout>
  )
}

export default Login