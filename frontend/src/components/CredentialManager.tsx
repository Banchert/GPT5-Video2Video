import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Button, 
  Modal, 
  Form, 
  Input, 
  Select, 
  Table, 
  Space, 
  Typography, 
  Alert, 
  Tabs, 
  Tag, 
  Popconfirm,
  Tooltip,
  Row,
  Col,
  Divider,
  Steps,
  Switch,
  DatePicker
} from 'antd';
import { 
  KeyOutlined, 
  PlusOutlined, 
  EditOutlined, 
  DeleteOutlined, 
  EyeOutlined, 
  EyeInvisibleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  InfoCircleOutlined,
  SafetyCertificateOutlined,
  CloudOutlined,
  FacebookOutlined,
  YoutubeOutlined,
  TikTokOutlined,
  GoogleOutlined,
  ApiOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;
const { TabPane } = Tabs;

interface Credential {
  id: string;
  platform: string;
  credential_type: string;
  name: string;
  created_at: string;
  updated_at: string;
  expires_at?: string;
  is_active: boolean;
  metadata?: Record<string, any>;
}

interface CredentialManagerProps {
  backendBase: string;
  onCredentialChange?: () => void;
}

const CredentialManager: React.FC<CredentialManagerProps> = ({
  backendBase,
  onCredentialChange
}) => {
  const [credentials, setCredentials] = useState<Credential[]>([]);
  const [platforms, setPlatforms] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [editingCredential, setEditingCredential] = useState<Credential | null>(null);
  const [form] = Form.useForm();
  const [editForm] = Form.useForm();
  const [showPassword, setShowPassword] = useState<Record<string, boolean>>({});
  const [summary, setSummary] = useState<any>({});

  // Platform configurations
  const platformConfigs = {
    youtube: {
      name: 'YouTube',
      icon: <YoutubeOutlined style={{ color: '#ff0000' }} />,
      color: '#ff0000',
      fields: [
        { key: 'client_id', label: 'Client ID', type: 'text', required: true },
        { key: 'client_secret', label: 'Client Secret', type: 'password', required: true },
        { key: 'redirect_uri', label: 'Redirect URI', type: 'text', required: false }
      ],
      description: 'YouTube Data API v3 credentials for video uploads'
    },
    facebook: {
      name: 'Facebook',
      icon: <FacebookOutlined style={{ color: '#1877f2' }} />,
      color: '#1877f2',
      fields: [
        { key: 'app_id', label: 'App ID', type: 'text', required: true },
        { key: 'app_secret', label: 'App Secret', type: 'password', required: true },
        { key: 'redirect_uri', label: 'Redirect URI', type: 'text', required: false }
      ],
      description: 'Facebook Graph API credentials for page and account posting'
    },
    tiktok: {
      name: 'TikTok',
      icon: <TikTokOutlined style={{ color: '#000000' }} />,
      color: '#000000',
      fields: [
        { key: 'client_key', label: 'Client Key', type: 'text', required: true },
        { key: 'client_secret', label: 'Client Secret', type: 'password', required: true }
      ],
      description: 'TikTok for Developers API credentials (requires approval)'
    },
    openrouter: {
      name: 'OpenRouter',
      icon: <ApiOutlined style={{ color: '#7c3aed' }} />,
      color: '#7c3aed',
      fields: [
        { key: 'api_key', label: 'API Key', type: 'password', required: true }
      ],
      description: 'OpenRouter API key for AI translation services'
    },
    openai: {
      name: 'OpenAI',
      icon: <ApiOutlined style={{ color: '#10a37f' }} />,
      color: '#10a37f',
      fields: [
        { key: 'api_key', label: 'API Key', type: 'password', required: true }
      ],
      description: 'OpenAI API key for GPT models'
    },
    gemini: {
      name: 'Google Gemini',
      icon: <GoogleOutlined style={{ color: '#4285f4' }} />,
      color: '#4285f4',
      fields: [
        { key: 'api_key', label: 'API Key', type: 'password', required: true }
      ],
      description: 'Google Gemini AI API key'
    },
    google_cloud: {
      name: 'Google Cloud',
      icon: <CloudOutlined style={{ color: '#4285f4' }} />,
      color: '#4285f4',
      fields: [
        { key: 'credentials_json', label: 'Service Account JSON', type: 'textarea', required: true },
        { key: 'project_id', label: 'Project ID', type: 'text', required: false }
      ],
      description: 'Google Cloud service account credentials for TTS and other services'
    }
  };

  useEffect(() => {
    loadCredentials();
    loadSummary();
  }, []);

  const loadCredentials = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${backendBase}/api/credentials`);
      if (response.ok) {
        const data = await response.json();
        setCredentials(data.credentials || []);
        setPlatforms(data.platforms || []);
      }
    } catch (error) {
      console.error('Error loading credentials:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadSummary = async () => {
    try {
      const response = await fetch(`${backendBase}/api/credentials/summary`);
      if (response.ok) {
        const data = await response.json();
        setSummary(data);
      }
    } catch (error) {
      console.error('Error loading summary:', error);
    }
  };

  const handleAddCredential = async (values: any) => {
    try {
      const { platform, name, expires_at, ...credentialData } = values;
      
      const payload = {
        platform,
        name,
        credential_type: platformConfigs[platform as keyof typeof platformConfigs]?.fields.some(f => f.key === 'client_id') ? 'oauth_token' : 'api_key',
        credential_data: credentialData,
        expires_at: expires_at ? expires_at.toISOString() : null
      };

      const response = await fetch(`${backendBase}/api/credentials`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
      });

      if (response.ok) {
        setShowAddModal(false);
        form.resetFields();
        loadCredentials();
        loadSummary();
        onCredentialChange?.();
      } else {
        const error = await response.json();
        throw new Error(error.error || 'Failed to save credential');
      }
    } catch (error) {
      console.error('Error saving credential:', error);
      alert(`เกิดข้อผิดพลาด: ${error}`);
    }
  };

  const handleEditCredential = async (values: any) => {
    if (!editingCredential) return;

    try {
      const { expires_at, ...credentialData } = values;
      
      const payload = {
        credential_data: credentialData,
        expires_at: expires_at ? expires_at.toISOString() : null
      };

      const response = await fetch(`${backendBase}/api/credentials/${editingCredential.id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
      });

      if (response.ok) {
        setShowEditModal(false);
        setEditingCredential(null);
        editForm.resetFields();
        loadCredentials();
        loadSummary();
        onCredentialChange?.();
      } else {
        const error = await response.json();
        throw new Error(error.error || 'Failed to update credential');
      }
    } catch (error) {
      console.error('Error updating credential:', error);
      alert(`เกิดข้อผิดพลาด: ${error}`);
    }
  };

  const handleDeleteCredential = async (credentialId: string) => {
    try {
      const response = await fetch(`${backendBase}/api/credentials/${credentialId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        loadCredentials();
        loadSummary();
        onCredentialChange?.();
      } else {
        const error = await response.json();
        throw new Error(error.error || 'Failed to delete credential');
      }
    } catch (error) {
      console.error('Error deleting credential:', error);
      alert(`เกิดข้อผิดพลาด: ${error}`);
    }
  };

  const testCredential = async (credentialId: string) => {
    try {
      const response = await fetch(`${backendBase}/api/credentials/${credentialId}/test`, {
        method: 'POST'
      });

      const result = await response.json();
      
      if (result.success) {
        alert('✅ การทดสอบสำเร็จ! ข้อมูลรับรองถูกต้อง');
      } else {
        alert(`❌ การทดสอบล้มเหลว: ${result.error}`);
      }
    } catch (error) {
      console.error('Error testing credential:', error);
      alert(`เกิดข้อผิดพลาดในการทดสอบ: ${error}`);
    }
  };

  const getPlatformIcon = (platform: string) => {
    return platformConfigs[platform as keyof typeof platformConfigs]?.icon || <KeyOutlined />;
  };

  const getPlatformName = (platform: string) => {
    return platformConfigs[platform as keyof typeof platformConfigs]?.name || platform;
  };

  const getStatusTag = (credential: Credential) => {
    const now = new Date();
    
    if (!credential.is_active) {
      return <Tag color="red">ไม่ใช้งาน</Tag>;
    }
    
    if (credential.expires_at) {
      const expiresAt = new Date(credential.expires_at);
      const daysUntilExpiry = Math.ceil((expiresAt.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
      
      if (daysUntilExpiry < 0) {
        return <Tag color="red">หมดอายุแล้ว</Tag>;
      } else if (daysUntilExpiry <= 7) {
        return <Tag color="orange">หมดอายุเร็วๆ นี้</Tag>;
      }
    }
    
    return <Tag color="green">ใช้งานได้</Tag>;
  };

  const columns = [
    {
      title: 'แพลตฟอร์ม',
      dataIndex: 'platform',
      key: 'platform',
      render: (platform: string) => (
        <Space>
          {getPlatformIcon(platform)}
          <Text strong>{getPlatformName(platform)}</Text>
        </Space>
      ),
    },
    {
      title: 'ชื่อ',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: 'ประเภท',
      dataIndex: 'credential_type',
      key: 'credential_type',
      render: (type: string) => (
        <Tag color={type === 'api_key' ? 'blue' : 'purple'}>
          {type === 'api_key' ? 'API Key' : 'OAuth'}
        </Tag>
      ),
    },
    {
      title: 'สถานะ',
      key: 'status',
      render: (record: Credential) => getStatusTag(record),
    },
    {
      title: 'อัปเดตล่าสุด',
      dataIndex: 'updated_at',
      key: 'updated_at',
      render: (date: string) => dayjs(date).format('DD/MM/YYYY HH:mm'),
    },
    {
      title: 'การดำเนินการ',
      key: 'actions',
      render: (record: Credential) => (
        <Space>
          <Tooltip title="ทดสอบการเชื่อมต่อ">
            <Button
              size="small"
              icon={<CheckCircleOutlined />}
              onClick={() => testCredential(record.id)}
            />
          </Tooltip>
          <Tooltip title="แก้ไข">
            <Button
              size="small"
              icon={<EditOutlined />}
              onClick={() => {
                setEditingCredential(record);
                setShowEditModal(true);
              }}
            />
          </Tooltip>
          <Popconfirm
            title="คุณแน่ใจหรือไม่ที่จะลบข้อมูลรับรองนี้?"
            onConfirm={() => handleDeleteCredential(record.id)}
            okText="ลบ"
            cancelText="ยกเลิก"
          >
            <Tooltip title="ลบ">
              <Button
                size="small"
                danger
                icon={<DeleteOutlined />}
              />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const renderCredentialForm = (formInstance: any, isEdit: boolean = false) => {
    const selectedPlatform = formInstance.getFieldValue('platform');
    const config = platformConfigs[selectedPlatform as keyof typeof platformConfigs];

    return (
      <Form
        form={formInstance}
        layout="vertical"
        onFinish={isEdit ? handleEditCredential : handleAddCredential}
      >
        {!isEdit && (
          <>
            <Form.Item
              name="platform"
              label="แพลตฟอร์ม"
              rules={[{ required: true, message: 'กรุณาเลือกแพลตฟอร์ม' }]}
            >
              <Select placeholder="เลือกแพลตฟอร์ม">
                {Object.entries(platformConfigs).map(([key, config]) => (
                  <Option key={key} value={key}>
                    <Space>
                      {config.icon}
                      {config.name}
                    </Space>
                  </Option>
                ))}
              </Select>
            </Form.Item>

            <Form.Item
              name="name"
              label="ชื่อ"
              rules={[{ required: true, message: 'กรุณาใส่ชื่อ' }]}
            >
              <Input placeholder="เช่น My YouTube Account" />
            </Form.Item>
          </>
        )}

        {config && (
          <>
            <Divider orientation="left">ข้อมูลรับรอง</Divider>
            <Alert
              message={config.description}
              type="info"
              showIcon
              style={{ marginBottom: 16 }}
            />

            {config.fields.map((field) => (
              <Form.Item
                key={field.key}
                name={field.key}
                label={field.label}
                rules={field.required ? [{ required: true, message: `กรุณาใส่${field.label}` }] : []}
              >
                {field.type === 'password' ? (
                  <Input.Password
                    placeholder={`ใส่${field.label}`}
                    visibilityToggle={{
                      visible: showPassword[field.key],
                      onVisibleChange: (visible) => 
                        setShowPassword(prev => ({ ...prev, [field.key]: visible }))
                    }}
                  />
                ) : field.type === 'textarea' ? (
                  <Input.TextArea
                    rows={4}
                    placeholder={`ใส่${field.label}`}
                  />
                ) : (
                  <Input placeholder={`ใส่${field.label}`} />
                )}
              </Form.Item>
            ))}

            <Form.Item
              name="expires_at"
              label="วันหมดอายุ (ไม่บังคับ)"
            >
              <DatePicker
                showTime
                format="DD/MM/YYYY HH:mm"
                placeholder="เลือกวันหมดอายุ"
                style={{ width: '100%' }}
              />
            </Form.Item>
          </>
        )}

        <Form.Item>
          <Space>
            <Button type="primary" htmlType="submit">
              {isEdit ? 'อัปเดต' : 'บันทึก'}
            </Button>
            <Button onClick={() => {
              if (isEdit) {
                setShowEditModal(false);
                setEditingCredential(null);
              } else {
                setShowAddModal(false);
              }
              formInstance.resetFields();
            }}>
              ยกเลิก
            </Button>
          </Space>
        </Form.Item>
      </Form>
    );
  };

  return (
    <div style={{ padding: '20px' }}>
      <Title level={2}>
        <SafetyCertificateOutlined /> จัดการข้อมูลรับรอง
      </Title>

      {/* Summary Cards */}
      <Row gutter={16} style={{ marginBottom: '20px' }}>
        <Col span={6}>
          <Card>
            <div style={{ textAlign: 'center' }}>
              <Title level={3} style={{ margin: 0, color: '#1890ff' }}>
                {summary.total_active || 0}
              </Title>
              <Text type="secondary">ข้อมูลรับรองทั้งหมด</Text>
            </div>
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <div style={{ textAlign: 'center' }}>
              <Title level={3} style={{ margin: 0, color: '#52c41a' }}>
                {Object.keys(summary.by_platform || {}).length}
              </Title>
              <Text type="secondary">แพลตฟอร์ม</Text>
            </div>
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <div style={{ textAlign: 'center' }}>
              <Title level={3} style={{ margin: 0, color: summary.expiring_soon > 0 ? '#faad14' : '#52c41a' }}>
                {summary.expiring_soon || 0}
              </Title>
              <Text type="secondary">หมดอายุเร็วๆ นี้</Text>
            </div>
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <div style={{ textAlign: 'center' }}>
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setShowAddModal(true)}
                size="large"
              >
                เพิ่มข้อมูลรับรอง
              </Button>
            </div>
          </Card>
        </Col>
      </Row>

      {/* Main Content */}
      <Tabs defaultActiveKey="credentials">
        <TabPane tab="ข้อมูลรับรอง" key="credentials">
          <Card>
            <Table
              columns={columns}
              dataSource={credentials}
              rowKey="id"
              loading={loading}
              pagination={{
                pageSize: 10,
                showSizeChanger: true,
                showQuickJumper: true,
                showTotal: (total, range) => 
                  `${range[0]}-${range[1]} จาก ${total} รายการ`,
              }}
            />
          </Card>
        </TabPane>

        <TabPane tab="คู่มือการตั้งค่า" key="guide">
          <Row gutter={16}>
            {Object.entries(platformConfigs).map(([key, config]) => (
              <Col span={12} key={key} style={{ marginBottom: '16px' }}>
                <Card
                  title={
                    <Space>
                      {config.icon}
                      {config.name}
                    </Space>
                  }
                  size="small"
                >
                  <Paragraph>{config.description}</Paragraph>
                  <Title level={5}>ข้อมูลที่ต้องการ:</Title>
                  <ul>
                    {config.fields.map((field) => (
                      <li key={field.key}>
                        <Text strong>{field.label}</Text>
                        {field.required && <Text type="danger"> *</Text>}
                      </li>
                    ))}
                  </ul>
                </Card>
              </Col>
            ))}
          </Row>
        </TabPane>

        <TabPane tab="ความปลอดภัย" key="security">
          <Card>
            <Alert
              message="ความปลอดภัยของข้อมูล"
              description={
                <div>
                  <p>🔐 <strong>การเข้ารหัส:</strong> ข้อมูลรับรองทั้งหมดถูกเข้ารหัสด้วย AES-256 ก่อนจัดเก็บ</p>
                  <p>🗄️ <strong>การจัดเก็บ:</strong> ข้อมูลถูกเก็บในฐานข้อมูล SQLite ที่มีการป้องกันการเข้าถึง</p>
                  <p>🔑 <strong>กุญแจเข้ารหัส:</strong> กุญแจเข้ารหัสถูกสร้างแบบสุ่มและเก็บแยกจากข้อมูล</p>
                  <p>⏰ <strong>การหมดอายุ:</strong> สามารถตั้งวันหมดอายุเพื่อความปลอดภัยเพิ่มเติม</p>
                  <p>🗑️ <strong>การลบ:</strong> ข้อมูลที่ลบจะถูกทำเครื่องหมายเป็นไม่ใช้งานแทนการลบจริง</p>
                </div>
              }
              type="info"
              showIcon
            />
          </Card>
        </TabPane>
      </Tabs>

      {/* Add Credential Modal */}
      <Modal
        title="เพิ่มข้อมูลรับรองใหม่"
        open={showAddModal}
        onCancel={() => {
          setShowAddModal(false);
          form.resetFields();
        }}
        footer={null}
        width={600}
      >
        {renderCredentialForm(form)}
      </Modal>

      {/* Edit Credential Modal */}
      <Modal
        title="แก้ไขข้อมูลรับรอง"
        open={showEditModal}
        onCancel={() => {
          setShowEditModal(false);
          setEditingCredential(null);
          editForm.resetFields();
        }}
        footer={null}
        width={600}
      >
        {renderCredentialForm(editForm, true)}
      </Modal>
    </div>
  );
};

export default CredentialManager;
