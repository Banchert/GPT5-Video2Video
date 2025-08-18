import React, { useState, useEffect } from 'react';
import { Button, Card, Select, Upload, message, Modal, List, Tag, Space, Typography, Divider, Alert } from 'antd';
import { UploadOutlined, ReloadOutlined, DeleteOutlined, DownloadOutlined, InfoCircleOutlined } from '@ant-design/icons';
import type { UploadFile, UploadProps } from 'antd/es/upload/interface';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;

interface RVCModel {
  name: string;
  path: string;
  files: Record<string, any>;
  complete: boolean;
  size_mb?: number;
  missing_files?: string[];
}

interface RVCStatus {
  rvc_available: boolean;
  models_count: number;
  models_dir: string;
  models: Record<string, RVCModel>;
  last_refresh: string | null;
}

interface DownloadLinks {
  voice_models_com: string;
  huggingface_rvc: string;
  civitai_rvc: string;
  github_rvc_collection: string;
  instructions: Record<string, string>;
}

const RVCManager: React.FC = () => {
  const [rvcStatus, setRvcStatus] = useState<RVCStatus | null>(null);
  const [downloadLinks, setDownloadLinks] = useState<DownloadLinks | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [showDownloadModal, setShowDownloadModal] = useState(false);
  const [fileList, setFileList] = useState<UploadFile[]>([]);

  // โหลดข้อมูล RVC
  const loadRVCStatus = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/rvc/status');
      if (response.ok) {
        const data = await response.json();
        setRvcStatus(data);
      } else {
        message.error('ไม่สามารถโหลดข้อมูล RVC ได้');
      }
    } catch (error) {
      message.error('เกิดข้อผิดพลาดในการโหลดข้อมูล RVC');
    } finally {
      setLoading(false);
    }
  };

  // โหลดลิงก์ดาวน์โหลด
  const loadDownloadLinks = async () => {
    try {
      const response = await fetch('/api/rvc/download-links');
      if (response.ok) {
        const data = await response.json();
        setDownloadLinks(data);
      }
    } catch (error) {
      console.error('Error loading download links:', error);
    }
  };

  // รีเฟรชรายการโมเดล
  const refreshModels = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/rvc/refresh', { method: 'POST' });
      if (response.ok) {
        const data = await response.json();
        message.success(data.message);
        await loadRVCStatus();
      } else {
        message.error('ไม่สามารถรีเฟรชรายการโมเดลได้');
      }
    } catch (error) {
      message.error('เกิดข้อผิดพลาดในการรีเฟรช');
    } finally {
      setLoading(false);
    }
  };

  // อัปโหลดโมเดล
  const handleUpload = async (file: File) => {
    setUploadLoading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/rvc/upload', {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        message.success(data.message);
        await loadRVCStatus();
        setFileList([]);
      } else {
        const errorData = await response.json();
        message.error(errorData.error || 'เกิดข้อผิดพลาดในการอัปโหลด');
      }
    } catch (error) {
      message.error('เกิดข้อผิดพลาดในการอัปโหลด');
    } finally {
      setUploadLoading(false);
    }
  };

  // ลบโมเดล
  const deleteModel = async (modelName: string) => {
    try {
      const response = await fetch(`/api/rvc/models/${modelName}`, {
        method: 'DELETE',
      });

      if (response.ok) {
        const data = await response.json();
        message.success(data.message);
        await loadRVCStatus();
      } else {
        const errorData = await response.json();
        message.error(errorData.error || 'เกิดข้อผิดพลาดในการลบโมเดล');
      }
    } catch (error) {
      message.error('เกิดข้อผิดพลาดในการลบโมเดล');
    }
  };

  // Upload props
  const uploadProps: UploadProps = {
    fileList,
    beforeUpload: (file) => {
      const isZip = file.type === 'application/zip' || file.name.endsWith('.zip');
      if (!isZip) {
        message.error('กรุณาอัปโหลดไฟล์ .zip เท่านั้น!');
        return false;
      }
      const isLt100M = file.size / 1024 / 1024 < 100;
      if (!isLt100M) {
        message.error('ไฟล์ต้องมีขนาดน้อยกว่า 100MB!');
        return false;
      }
      return false; // Prevent auto upload
    },
    onChange: ({ fileList: newFileList }) => {
      setFileList(newFileList);
    },
    onRemove: () => {
      setFileList([]);
    },
  };

  // โหลดข้อมูลเมื่อ component mount
  useEffect(() => {
    loadRVCStatus();
    loadDownloadLinks();
  }, []);

  const modelList = rvcStatus ? Object.values(rvcStatus.models) : [];

  return (
    <div style={{ padding: '20px' }}>
      <Title level={2}>🎭 RVC Model Manager</Title>
      
      {/* สถานะระบบ */}
      <Card style={{ marginBottom: '20px' }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <Text strong>สถานะระบบ RVC: </Text>
              <Tag color={rvcStatus?.rvc_available ? 'green' : 'red'}>
                {rvcStatus?.rvc_available ? 'พร้อมใช้งาน' : 'ไม่พร้อมใช้งาน'}
              </Tag>
            </div>
            <Button 
              icon={<ReloadOutlined />} 
              onClick={refreshModels} 
              loading={loading}
            >
              รีเฟรช
            </Button>
          </div>
          
          <div>
            <Text>จำนวนโมเดล: </Text>
            <Tag color="blue">{rvcStatus?.models_count || 0}</Tag>
          </div>
          
          <div>
            <Text>โฟลเดอร์: </Text>
            <Text code>{rvcStatus?.models_dir}</Text>
          </div>
        </Space>
      </Card>

      {/* อัปโหลดโมเดล */}
      <Card title="📤 อัปโหลดโมเดล RVC" style={{ marginBottom: '20px' }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Alert
            message="คำแนะนำการอัปโหลด"
            description="ดาวน์โหลดไฟล์ .zip ของโมเดล RVC จากลิงก์ด้านล่าง แล้วอัปโหลดที่นี่"
            type="info"
            showIcon
            icon={<InfoCircleOutlined />}
          />
          
          <Upload {...uploadProps}>
            <Button icon={<UploadOutlined />} loading={uploadLoading}>
              เลือกไฟล์ .zip
            </Button>
          </Upload>
          
          {fileList.length > 0 && (
            <Button 
              type="primary" 
              onClick={() => handleUpload(fileList[0].originFileObj!)}
              loading={uploadLoading}
            >
              อัปโหลดโมเดล
            </Button>
          )}
          
          <Button 
            type="link" 
            icon={<DownloadOutlined />}
            onClick={() => setShowDownloadModal(true)}
          >
            ดูลิงก์ดาวน์โหลดโมเดล
          </Button>
        </Space>
      </Card>

      {/* รายการโมเดล */}
      <Card title="📋 รายการโมเดล RVC">
        {modelList.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px' }}>
            <Text type="secondary">ไม่พบโมเดล RVC</Text>
            <br />
            <Text type="secondary">อัปโหลดโมเดลหรือดาวน์โหลดจากลิงก์ด้านล่าง</Text>
          </div>
        ) : (
          <List
            dataSource={modelList}
            renderItem={(model) => (
              <List.Item
                actions={[
                  <Button 
                    danger 
                    icon={<DeleteOutlined />}
                    onClick={() => deleteModel(model.name)}
                    size="small"
                  >
                    ลบ
                  </Button>
                ]}
              >
                <List.Item.Meta
                  title={
                    <Space>
                      <Text strong>{model.name}</Text>
                      <Tag color={model.complete ? 'green' : 'orange'}>
                        {model.complete ? 'สมบูรณ์' : 'ไม่สมบูรณ์'}
                      </Tag>
                    </Space>
                  }
                  description={
                    <Space direction="vertical" size="small">
                      <Text type="secondary">ขนาด: {model.size_mb?.toFixed(2) || 'N/A'} MB</Text>
                      {!model.complete && model.missing_files && (
                        <Text type="danger">
                          ไฟล์ที่ขาด: {model.missing_files.join(', ')}
                        </Text>
                      )}
                    </Space>
                  }
                />
              </List.Item>
            )}
          />
        )}
      </Card>

      {/* Modal สำหรับลิงก์ดาวน์โหลด */}
      <Modal
        title="🔗 ลิงก์ดาวน์โหลดโมเดล RVC"
        open={showDownloadModal}
        onCancel={() => setShowDownloadModal(false)}
        footer={null}
        width={600}
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <Alert
            message="คำแนะนำ"
            description={
              <ul>
                <li>ดาวน์โหลดไฟล์ .zip ของโมเดล RVC</li>
                <li>ไฟล์ต้องมี model.pth และ index.pth</li>
                <li>อัปโหลดไฟล์ .zip ผ่านหน้าเว็บ</li>
              </ul>
            }
            type="info"
            showIcon
          />
          
          <Divider />
          
          <div>
            <Title level={4}>แหล่งดาวน์โหลด:</Title>
            <List>
              <List.Item>
                <List.Item.Meta
                  title={
                    <a href={downloadLinks?.voice_models_com} target="_blank" rel="noopener noreferrer">
                      🎭 Voice Models (.com)
                    </a>
                  }
                  description="แหล่งรวมโมเดลเสียงคุณภาพสูง"
                />
              </List.Item>
              
              <List.Item>
                <List.Item.Meta
                  title={
                    <a href={downloadLinks?.huggingface_rvc} target="_blank" rel="noopener noreferrer">
                      🤗 HuggingFace RVC
                    </a>
                  }
                  description="โมเดล RVC บน HuggingFace"
                />
              </List.Item>
              
              <List.Item>
                <List.Item.Meta
                  title={
                    <a href={downloadLinks?.civitai_rvc} target="_blank" rel="noopener noreferrer">
                      🎨 CivitAI RVC Models
                    </a>
                  }
                  description="โมเดล RVC บน CivitAI"
                />
              </List.Item>
              
              <List.Item>
                <List.Item.Meta
                  title={
                    <a href={downloadLinks?.github_rvc_collection} target="_blank" rel="noopener noreferrer">
                      📚 GitHub RVC Collection
                    </a>
                  }
                  description="คอลเลกชันโมเดล RVC บน GitHub"
                />
              </List.Item>
            </List>
          </div>
        </Space>
      </Modal>
    </div>
  );
};

export default RVCManager;
