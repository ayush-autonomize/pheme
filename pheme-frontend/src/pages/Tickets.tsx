import React from 'react'
import { Typography, Button, Table, Space, Tag } from 'antd'
import { PlusOutlined } from '@ant-design/icons'

const { Title } = Typography

const Tickets: React.FC = () => {
  const columns = [
    {
      title: 'Ticket #',
      dataIndex: 'ticketNumber',
      key: 'ticketNumber',
    },
    {
      title: 'Title',
      dataIndex: 'title',
      key: 'title',
    },
    {
      title: 'Priority',
      dataIndex: 'priority',
      key: 'priority',
      render: (priority: string) => (
        <Tag color={priority === 'P0' ? 'red' : priority === 'P1' ? 'orange' : 'blue'}>
          {priority}
        </Tag>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'open' ? 'blue' : status === 'in_progress' ? 'orange' : 'green'}>
          {status.replace('_', ' ').toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Assignee',
      dataIndex: 'assignee',
      key: 'assignee',
    },
    {
      title: 'Created',
      dataIndex: 'createdAt',
      key: 'createdAt',
    },
  ]

  const sampleData = [
    {
      key: '1',
      ticketNumber: 'PHM-001',
      title: 'Database connection issues',
      priority: 'P0',
      status: 'open',
      assignee: 'John Doe',
      createdAt: '2024-01-15 10:30',
    },
    {
      key: '2',
      ticketNumber: 'PHM-002',
      title: 'API rate limiting configuration',
      priority: 'P1',
      status: 'in_progress',
      assignee: 'Jane Smith',
      createdAt: '2024-01-15 09:15',
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={2}>Support Tickets</Title>
        <Button type="primary" icon={<PlusOutlined />}>
          Create Ticket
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

export default Tickets