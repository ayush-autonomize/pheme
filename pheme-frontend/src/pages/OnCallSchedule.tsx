import React from 'react'
import { Typography, Card, Calendar, Badge, Space, Avatar } from 'antd'
import { UserOutlined } from '@ant-design/icons'
import type { Dayjs } from 'dayjs'

const { Title, Text } = Typography

const OnCallSchedule: React.FC = () => {
  const getListData = (value: Dayjs) => {
    // Sample data - replace with actual schedule data
    const scheduleData: Record<string, { type: string; content: string }[]> = {
      '2024-01-15': [
        { type: 'success', content: 'Primary: John Doe' },
        { type: 'processing', content: 'Secondary: Jane Smith' },
      ],
      '2024-01-16': [
        { type: 'success', content: 'Primary: John Doe' },
        { type: 'processing', content: 'Secondary: Jane Smith' },
      ],
    }
    
    return scheduleData[value.format('YYYY-MM-DD')] || []
  }

  const dateCellRender = (value: Dayjs) => {
    const listData = getListData(value)
    return (
      <ul style={{ margin: 0, padding: 0, listStyle: 'none' }}>
        {listData.map((item, index) => (
          <li key={index}>
            <Badge status={item.type as any} text={item.content} />
          </li>
        ))}
      </ul>
    )
  }

  return (
    <div>
      <Title level={2}>On-Call Schedule</Title>
      
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <Card title="Current On-Call">
          <Space size="large">
            <div>
              <Text strong>Primary: </Text>
              <Space>
                <Avatar icon={<UserOutlined />} />
                <Text>John Doe</Text>
              </Space>
            </div>
            
            <div>
              <Text strong>Secondary: </Text>
              <Space>
                <Avatar icon={<UserOutlined />} />
                <Text>Jane Smith</Text>
              </Space>
            </div>
          </Space>
        </Card>
        
        <Card title="Schedule Calendar">
          <Calendar 
            dateCellRender={dateCellRender}
            style={{ border: 'none' }}
          />
        </Card>
      </Space>
    </div>
  )
}

export default OnCallSchedule