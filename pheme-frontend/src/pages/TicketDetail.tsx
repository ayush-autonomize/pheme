import React from 'react'
import { Typography, Card, Tag, Button, Space } from 'antd'
import { ArrowLeftOutlined } from '@ant-design/icons'
import { useNavigate, useParams } from 'react-router-dom'

const { Title, Text } = Typography

const TicketDetail: React.FC = () => {
  const navigate = useNavigate()
  const { ticketId } = useParams()

  return (
    <div>
      <Space style={{ marginBottom: 24 }}>
        <Button 
          icon={<ArrowLeftOutlined />} 
          onClick={() => navigate('/tickets')}
        >
          Back to Tickets
        </Button>
      </Space>
      
      <Title level={2}>Ticket PHM-{ticketId}</Title>
      
      <Card title="Ticket Details" style={{ marginBottom: 16 }}>
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <div>
            <Text strong>Title: </Text>
            <Text>Database connection issues</Text>
          </div>
          
          <div>
            <Text strong>Priority: </Text>
            <Tag color="red">P0</Tag>
          </div>
          
          <div>
            <Text strong>Status: </Text>
            <Tag color="blue">OPEN</Tag>
          </div>
          
          <div>
            <Text strong>Assignee: </Text>
            <Text>John Doe</Text>
          </div>
          
          <div>
            <Text strong>Description: </Text>
            <Text>
              We are experiencing intermittent database connection timeouts in the production environment.
              This is affecting user authentication and data retrieval operations.
            </Text>
          </div>
        </Space>
      </Card>
      
      <Card title="Conversation">
        <Text>Conversation history will be displayed here...</Text>
      </Card>
    </div>
  )
}

export default TicketDetail