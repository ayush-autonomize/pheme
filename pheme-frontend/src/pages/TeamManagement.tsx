import React from 'react'
import { Typography, Table, Button, Tag, Space, Avatar } from 'antd'
import { PlusOutlined, UserOutlined } from '@ant-design/icons'

const { Title } = Typography

const TeamManagement: React.FC = () => {
  const columns = [
    {
      title: 'Member',
      dataIndex: 'name',
      key: 'name',
      render: (name: string) => (
        <Space>
          <Avatar icon={<UserOutlined />} />
          {name}
        </Space>
      ),
    },
    {
      title: 'Email',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: 'Role',
      dataIndex: 'role',
      key: 'role',
      render: (role: string) => (
        <Tag color={role === 'admin' ? 'red' : role === 'support_agent' ? 'blue' : 'green'}>
          {role.replace('_', ' ').toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'active' ? 'green' : 'default'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Timezone',
      dataIndex: 'timezone',
      key: 'timezone',
    },
    {
      title: 'Actions',
      key: 'actions',
      render: () => (
        <Space>
          <Button size="small">Edit</Button>
          <Button size="small" danger>
            Deactivate
          </Button>
        </Space>
      ),
    },
  ]

  const sampleData = [
    {
      key: '1',
      name: 'John Doe',
      email: 'john.doe@autonomize.ai',
      role: 'admin',
      status: 'active',
      timezone: 'UTC-8',
    },
    {
      key: '2',
      name: 'Jane Smith',
      email: 'jane.smith@autonomize.ai',
      role: 'support_agent',
      status: 'active',
      timezone: 'UTC-5',
    },
    {
      key: '3',
      name: 'Bob Johnson',
      email: 'bob.johnson@autonomize.ai',
      role: 'support_agent',
      status: 'active',
      timezone: 'UTC+1',
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={2}>Team Management</Title>
        <Button type="primary" icon={<PlusOutlined />}>
          Add Team Member
        </Button>
      </div>
      
      <Table
        columns={columns}
        dataSource={sampleData}
        pagination={{ pageSize: 20 }}
      />
    </div>
  )
}

export default TeamManagement