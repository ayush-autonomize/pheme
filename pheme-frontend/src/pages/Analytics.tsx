import React from 'react'
import { Typography, Card, Row, Col, Statistic } from 'antd'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from 'recharts'

const { Title } = Typography

const Analytics: React.FC = () => {
  // Sample data
  const ticketTrends = [
    { date: 'Jan 1', created: 5, resolved: 3 },
    { date: 'Jan 2', created: 8, resolved: 6 },
    { date: 'Jan 3', created: 12, resolved: 10 },
    { date: 'Jan 4', created: 7, resolved: 9 },
    { date: 'Jan 5', created: 15, resolved: 12 },
    { date: 'Jan 6', created: 9, resolved: 11 },
    { date: 'Jan 7', created: 6, resolved: 8 },
  ]

  const priorityData = [
    { name: 'P0', value: 5, color: '#ff4d4f' },
    { name: 'P1', value: 12, color: '#faad14' },
    { name: 'P2', value: 25, color: '#1890ff' },
    { name: 'P3', value: 8, color: '#52c41a' },
  ]

  const teamPerformance = [
    { name: 'John Doe', resolved: 15, assigned: 18 },
    { name: 'Jane Smith', resolved: 12, assigned: 14 },
    { name: 'Bob Johnson', resolved: 9, assigned: 11 },
  ]

  return (
    <div>
      <Title level={2}>Analytics Dashboard</Title>
      
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Avg Response Time"
              value={2.4}
              suffix="hours"
              precision={1}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Resolution Rate"
              value={87.5}
              suffix="%"
              precision={1}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="SLA Compliance"
              value={94.2}
              suffix="%"
              precision={1}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Customer Satisfaction"
              value={4.6}
              suffix="/ 5"
              precision={1}
            />
          </Card>
        </Col>
      </Row>
      
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} lg={16}>
          <Card title="Ticket Trends">
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={ticketTrends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="created" stroke="#1890ff" strokeWidth={2} />
                <Line type="monotone" dataKey="resolved" stroke="#52c41a" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </Card>
        </Col>
        
        <Col xs={24} lg={8}>
          <Card title="Priority Distribution">
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={priorityData}
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  dataKey="value"
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {priorityData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>
      
      <Row gutter={[16, 16]}>
        <Col xs={24}>
          <Card title="Team Performance">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={teamPerformance}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="assigned" fill="#1890ff" name="Assigned" />
                <Bar dataKey="resolved" fill="#52c41a" name="Resolved" />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default Analytics