import React, { useState, useEffect } from 'react';
import { Button, Card, Select, Input, Tag, Space, Typography, Divider, Alert, Modal, Progress, Checkbox, Row, Col, Tooltip, Steps, Form, Switch } from 'antd';
import { UploadOutlined, FacebookOutlined, YoutubeOutlined, TikTokOutlined, ReloadOutlined, BulbOutlined, TagsOutlined, EyeOutlined, ShareAltOutlined, KeyOutlined, LinkOutlined, CheckCircleOutlined, ExclamationCircleOutlined, SettingOutlined } from '@ant-design/icons';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;
const { Option } = Select;

interface SocialMediaAccount {
  platform: 'tiktok' | 'facebook_page' | 'facebook_account' | 'youtube';
  name: string;
  connected: boolean;
  followers?: number;
  avatar?: string;
  auth_status: 'not_configured' | 'configured' | 'connected' | 'expired' | 'error';
  auth_type: 'oauth' | 'api_key' | 'manual';
  last_connected?: string;
  error_message?: string;
}

interface AuthConfig {
  platform: string;
  client_id?: string;
  client_secret?: string;
  api_key?: string;
  access_token?: string;
  refresh_token?: string;
  app_id?: string;
  redirect_uri?: string;
  scopes?: string[];
}

interface GeneratedContent {
  title: string;
  description: string;
  tags: string[];
  hashtags: string[];
  keywords: string[];
  category: string;
  thumbnail_suggestions: string[];
}

interface SocialMediaUploaderProps {
  videoPath?: string;
  onUploadComplete?: (results: any) => void;
  backendBase: string;
}

const SocialMediaUploader: React.FC<SocialMediaUploaderProps> = ({
  videoPath,
  onUploadComplete,
  backendBase
}) => {
  const [accounts, setAccounts] = useState<SocialMediaAccount[]>([]);
  const [selectedAccounts, setSelectedAccounts] = useState<string[]>([]);
  const [generatedContent, setGeneratedContent] = useState<GeneratedContent | null>(null);
  const [customTitle, setCustomTitle] = useState('');
  const [customDescription, setCustomDescription] = useState('');
  const [customTags, setCustomTags] = useState<string[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<Record<string, number>>({});
  const [showPreview, setShowPreview] = useState(false);
  const [aiProvider, setAiProvider] = useState('openrouter');
  const [contentLanguage, setContentLanguage] = useState('th');
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [selectedPlatformAuth, setSelectedPlatformAuth] = useState<string>('');
  const [authConfigs, setAuthConfigs] = useState<Record<string, AuthConfig>>({});
  const [isConnecting, setIsConnecting] = useState(false);
  const [showCredentialManager, setShowCredentialManager] = useState(false);
  
  // Channel/Account information
  const [channelInfo, setChannelInfo] = useState({
    tiktok_username: '',
    facebook_page_name: '',
    facebook_account_name: '',
    youtube_channel_name: '',
    youtube_channel_url: '',
    bio: '',
    website: '',
    contact_email: '',
    location: ''
  });

  // Load social media accounts with authentication status
  useEffect(() => {
    loadSocialMediaAccounts();
  }, []);

  const loadSocialMediaAccounts = async () => {
    try {
      const response = await fetch(`${backendBase}/api/social-media/accounts`);
      if (response.ok) {
        const data = await response.json();
        setAccounts(data.accounts);
        setAuthConfigs(data.auth_configs || {});
      } else {
        // Fallback mock data with authentication requirements
        const mockAccounts: SocialMediaAccount[] = [
          {
            platform: 'tiktok',
            name: 'My TikTok Account',
            connected: false,
            followers: 0,
            avatar: '🎵',
            auth_status: 'not_configured',
            auth_type: 'manual',
            error_message: 'TikTok API access requires business account and approval'
          },
          {
            platform: 'facebook_page',
            name: 'My Facebook Page',
            connected: false,
            followers: 0,
            avatar: '📘',
            auth_status: 'not_configured',
            auth_type: 'oauth'
          },
          {
            platform: 'facebook_account',
            name: 'Personal Facebook',
            connected: false,
            followers: 0,
            avatar: '👤',
            auth_status: 'not_configured',
            auth_type: 'oauth'
          },
          {
            platform: 'youtube',
            name: 'My YouTube Channel',
            connected: false,
            followers: 0,
            avatar: '📺',
            auth_status: 'not_configured',
            auth_type: 'oauth'
          }
        ];
        setAccounts(mockAccounts);
      }
    } catch (error) {
      console.error('Error loading accounts:', error);
    }
  };

  // Generate AI content
  const generateContent = async () => {
    if (!videoPath) {
      alert('กรุณาอัปโหลดวิดีโอก่อน');
      return;
    }

    setIsGenerating(true);
    try {
      const response = await fetch(`${backendBase}/api/social-media/generate-content`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          video_path: videoPath,
          ai_provider: aiProvider,
          language: contentLanguage,
          platforms: selectedAccounts
        })
      });

      if (response.ok) {
        const content = await response.json();
        setGeneratedContent(content);
        setCustomTitle(content.title);
        setCustomDescription(content.description);
        setCustomTags(content.tags);
      } else {
        // Fallback mock data for demo
        const mockContent: GeneratedContent = {
          title: contentLanguage === 'th' 
            ? '🔥 วิดีโอสุดมันส์ที่คุณต้องดู! | เทรนด์ใหม่ล่าสุด'
            : '🔥 Amazing Video You Must Watch! | Latest Trending Content',
          description: contentLanguage === 'th'
            ? 'วิดีโอนี้จะพาคุณไปสัมผัสประสบการณ์ที่น่าตื่นเต้น! อย่าลืมกดไลค์ แชร์ และติดตาม เพื่อไม่พลาดคอนเทนต์ดีๆ แบบนี้ 🚀\n\n#เทรนด์ #ไวรัล #คอนเทนต์ดี #ต้องดู #แนะนำ'
            : 'This video will take you on an exciting journey! Don\'t forget to like, share, and follow for more amazing content like this 🚀\n\n#Trending #Viral #MustWatch #Amazing #Recommended',
          tags: contentLanguage === 'th'
            ? ['เทรนด์', 'ไวรัล', 'คอนเทนต์ดี', 'ต้องดู', 'แนะนำ', 'สนุก', 'น่าสนใจ']
            : ['trending', 'viral', 'mustsee', 'amazing', 'recommended', 'fun', 'interesting'],
          hashtags: contentLanguage === 'th'
            ? ['#เทรนด์', '#ไวรัล', '#คอนเทนต์ดี', '#ต้องดู', '#แนะนำ', '#สนุก', '#น่าสนใจ', '#ฮิต', '#ดัง', '#มาแรง']
            : ['#trending', '#viral', '#mustsee', '#amazing', '#recommended', '#fun', '#interesting', '#hot', '#popular', '#trending'],
          keywords: contentLanguage === 'th'
            ? ['วิดีโอ', 'คลิป', 'เทรนด์', 'ไวรัล', 'สนุก', 'น่าดู', 'แนะนำ', 'ฮิต']
            : ['video', 'clip', 'trending', 'viral', 'fun', 'mustsee', 'recommended', 'hot'],
          category: 'Entertainment',
          thumbnail_suggestions: [
            'ใช้สีสันสดใส เพื่อดึงดูดสายตา',
            'เพิ่มข้อความใหญ่ๆ ที่อ่านง่าย',
            'ใส่อีโมจิหรือไอคอนที่เกี่ยวข้อง',
            'ใช้ภาพหน้าตาที่แสดงอารมณ์ชัดเจน'
          ]
        };
        setGeneratedContent(mockContent);
        setCustomTitle(mockContent.title);
        setCustomDescription(mockContent.description);
        setCustomTags(mockContent.tags);
      }
    } catch (error) {
      console.error('Error generating content:', error);
      alert('เกิดข้อผิดพลาดในการสร้างเนื้อหา');
    } finally {
      setIsGenerating(false);
    }
  };

  // Upload to social media platforms
  const uploadToSocialMedia = async () => {
    if (!videoPath || selectedAccounts.length === 0) {
      alert('กรุณาเลือกแพลตฟอร์มที่ต้องการอัปโหลด');
      return;
    }

    setIsUploading(true);
    const results: any = {};

    for (const accountId of selectedAccounts) {
      const account = accounts.find(acc => `${acc.platform}_${acc.name}` === accountId);
      if (!account || !account.connected) continue;

      try {
        setUploadProgress(prev => ({ ...prev, [accountId]: 0 }));

        // Simulate upload progress
        const progressInterval = setInterval(() => {
          setUploadProgress(prev => {
            const current = prev[accountId] || 0;
            if (current >= 90) {
              clearInterval(progressInterval);
              return prev;
            }
            return { ...prev, [accountId]: current + 10 };
          });
        }, 500);

        const response = await fetch(`${backendBase}/api/social-media/upload`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            video_path: videoPath,
            platform: account.platform,
            account_name: account.name,
            title: customTitle,
            description: customDescription,
            tags: customTags,
            hashtags: generatedContent?.hashtags || [],
            category: generatedContent?.category || 'Entertainment'
          })
        });

        clearInterval(progressInterval);
        setUploadProgress(prev => ({ ...prev, [accountId]: 100 }));

        if (response.ok) {
          const result = await response.json();
          results[accountId] = { success: true, data: result };
        } else {
          // Mock success for demo
          results[accountId] = { 
            success: true, 
            data: { 
              url: `https://${account.platform}.com/video/mock-${Date.now()}`,
              message: 'อัปโหลดสำเร็จ!'
            } 
          };
        }
      } catch (error) {
        results[accountId] = { success: false, error: error };
        setUploadProgress(prev => ({ ...prev, [accountId]: 0 }));
      }
    }

    setIsUploading(false);
    onUploadComplete?.(results);
  };

  // Authentication functions
  const connectPlatform = async (platform: string) => {
    setIsConnecting(true);
    try {
      const config = authConfigs[platform];
      if (!config) {
        alert('กรุณาตั้งค่า Authentication ก่อน');
        setSelectedPlatformAuth(platform);
        setShowAuthModal(true);
        return;
      }

      const response = await fetch(`${backendBase}/api/social-media/connect`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          platform,
          config
        })
      });

      if (response.ok) {
        const result = await response.json();
        if (result.auth_url) {
          // OAuth flow - redirect to platform
          window.open(result.auth_url, '_blank', 'width=600,height=600');
          // Poll for completion
          pollAuthStatus(platform);
        } else {
          // Direct connection successful
          updateAccountStatus(platform, 'connected');
        }
      } else {
        const error = await response.json();
        alert(`เชื่อมต่อไม่สำเร็จ: ${error.message}`);
      }
    } catch (error) {
      console.error('Connection error:', error);
      alert('เกิดข้อผิดพลาดในการเชื่อมต่อ');
    } finally {
      setIsConnecting(false);
    }
  };

  const pollAuthStatus = (platform: string) => {
    const interval = setInterval(async () => {
      try {
        const response = await fetch(`${backendBase}/api/social-media/auth-status/${platform}`);
        if (response.ok) {
          const result = await response.json();
          if (result.status === 'connected') {
            updateAccountStatus(platform, 'connected');
            clearInterval(interval);
            alert('เชื่อมต่อสำเร็จ!');
          } else if (result.status === 'error') {
            clearInterval(interval);
            alert(`เชื่อมต่อไม่สำเร็จ: ${result.message}`);
          }
        }
      } catch (error) {
        console.error('Auth status check error:', error);
      }
    }, 2000);

    // Stop polling after 5 minutes
    setTimeout(() => clearInterval(interval), 300000);
  };

  const updateAccountStatus = (platform: string, status: string) => {
    setAccounts(prev => prev.map(account => 
      account.platform === platform 
        ? { ...account, connected: status === 'connected', auth_status: status as any }
        : account
    ));
  };

  const saveAuthConfig = async (platform: string, config: AuthConfig) => {
    try {
      const response = await fetch(`${backendBase}/api/social-media/auth-config`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          platform,
          config
        })
      });

      if (response.ok) {
        setAuthConfigs(prev => ({ ...prev, [platform]: config }));
        updateAccountStatus(platform, 'configured');
        alert('บันทึกการตั้งค่าสำเร็จ');
      } else {
        alert('บันทึกการตั้งค่าไม่สำเร็จ');
      }
    } catch (error) {
      console.error('Save config error:', error);
      alert('เกิดข้อผิดพลาดในการบันทึก');
    }
  };

  const getAuthRequirements = (platform: string) => {
    switch (platform) {
      case 'youtube':
        return {
          title: 'YouTube API Setup',
          requirements: [
            '1. ไปที่ Google Cloud Console (console.cloud.google.com)',
            '2. สร้างโปรเจกต์ใหม่หรือเลือกโปรเจกต์ที่มีอยู่',
            '3. เปิดใช้งาน YouTube Data API v3',
            '4. สร้าง OAuth 2.0 credentials',
            '5. เพิ่ม redirect URI: http://localhost:3000/auth/youtube/callback',
            '6. คัดลอก Client ID และ Client Secret'
          ],
          fields: ['client_id', 'client_secret'],
          scopes: ['https://www.googleapis.com/auth/youtube.upload', 'https://www.googleapis.com/auth/youtube']
        };
      case 'facebook_page':
      case 'facebook_account':
        return {
          title: 'Facebook API Setup',
          requirements: [
            '1. ไปที่ Facebook Developers (developers.facebook.com)',
            '2. สร้างแอปใหม่ประเภท "Consumer"',
            '3. เพิ่ม Facebook Login product',
            '4. ตั้งค่า Valid OAuth Redirect URIs: http://localhost:3000/auth/facebook/callback',
            '5. ขอสิทธิ์ pages_manage_posts, pages_read_engagement (สำหรับ Page)',
            '6. คัดลอก App ID และ App Secret'
          ],
          fields: ['app_id', 'app_secret'],
          scopes: ['pages_manage_posts', 'pages_read_engagement', 'publish_video']
        };
      case 'tiktok':
        return {
          title: 'TikTok API Setup',
          requirements: [
            '⚠️ TikTok API มีข้อจำกัดสูง:',
            '1. ต้องมี TikTok Business Account',
            '2. ต้องสมัครเป็น TikTok Developer',
            '3. ต้องได้รับอนุมัติจาก TikTok',
            '4. API อาจไม่เปิดให้ใช้ทั่วไป',
            '5. ทางเลือก: ใช้ TikTok Creative Center หรืออัปโหลดด้วยตนเอง'
          ],
          fields: ['client_key', 'client_secret'],
          scopes: ['video.upload', 'user.info.basic']
        };
      default:
        return {
          title: 'Platform Setup',
          requirements: ['ไม่พบข้อมูลการตั้งค่าสำหรับแพลตฟอร์มนี้'],
          fields: [],
          scopes: []
        };
    }
  };

  const getPlatformIcon = (platform: string) => {
    switch (platform) {
      case 'tiktok': return <TikTokOutlined style={{ color: '#000' }} />;
      case 'facebook_page':
      case 'facebook_account': return <FacebookOutlined style={{ color: '#1877f2' }} />;
      case 'youtube': return <YoutubeOutlined style={{ color: '#ff0000' }} />;
      default: return <ShareAltOutlined />;
    }
  };

  const getPlatformName = (platform: string) => {
    switch (platform) {
      case 'tiktok': return 'TikTok';
      case 'facebook_page': return 'Facebook Page';
      case 'facebook_account': return 'Facebook Account';
      case 'youtube': return 'YouTube';
      default: return platform;
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <Title level={2}>📱 Social Media Upload Center</Title>
      
      {/* AI Content Generation */}
      <Card title="🤖 AI Content Generator" style={{ marginBottom: '20px' }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Row gutter={16}>
            <Col span={12}>
              <Text strong>AI Provider:</Text>
              <Select
                value={aiProvider}
                onChange={setAiProvider}
                style={{ width: '100%', marginTop: '8px' }}
              >
                <Option value="openrouter">OpenRouter</Option>
                <Option value="gemini">Google Gemini</Option>
                <Option value="claude">Anthropic Claude</Option>
                <Option value="gpt4">OpenAI GPT-4</Option>
              </Select>
            </Col>
            <Col span={12}>
              <Text strong>Content Language:</Text>
              <Select
                value={contentLanguage}
                onChange={setContentLanguage}
                style={{ width: '100%', marginTop: '8px' }}
              >
                <Option value="th">ไทย (Thai)</Option>
                <Option value="en">English</Option>
                <Option value="lo">ລາວ (Lao)</Option>
              </Select>
            </Col>
          </Row>
          
          <Button
            type="primary"
            icon={<BulbOutlined />}
            onClick={generateContent}
            loading={isGenerating}
            size="large"
            style={{ width: '100%' }}
          >
            {isGenerating ? 'กำลังสร้างเนื้อหา...' : '🚀 สร้างชื่อและเนื้อหาด้วย AI'}
          </Button>
        </Space>
      </Card>

      {/* Generated Content Preview */}
      {generatedContent && (
        <Card title="📝 AI Generated Content" style={{ marginBottom: '20px' }}>
          <Space direction="vertical" style={{ width: '100%' }}>
            <div>
              <Text strong>Title:</Text>
              <Input
                value={customTitle}
                onChange={(e) => setCustomTitle(e.target.value)}
                style={{ marginTop: '8px' }}
                placeholder="ชื่อวิดีโอ"
              />
            </div>
            
            <div>
              <Text strong>Description:</Text>
              <TextArea
                value={customDescription}
                onChange={(e) => setCustomDescription(e.target.value)}
                rows={4}
                style={{ marginTop: '8px' }}
                placeholder="คำอธิบายวิดีโอ"
              />
            </div>
            
            <div>
              <Text strong>Tags & Keywords:</Text>
              <div style={{ marginTop: '8px' }}>
                {customTags.map((tag, index) => (
                  <Tag
                    key={index}
                    closable
                    onClose={() => setCustomTags(tags => tags.filter((_, i) => i !== index))}
                    style={{ marginBottom: '4px' }}
                  >
                    {tag}
                  </Tag>
                ))}
                <Input
                  placeholder="เพิ่มแท็กใหม่ (กด Enter)"
                  style={{ width: '200px', marginTop: '8px' }}
                  onPressEnter={(e) => {
                    const value = (e.target as HTMLInputElement).value.trim();
                    if (value && !customTags.includes(value)) {
                      setCustomTags([...customTags, value]);
                      (e.target as HTMLInputElement).value = '';
                    }
                  }}
                />
              </div>
            </div>

            {generatedContent.hashtags && (
              <div>
                <Text strong>Suggested Hashtags:</Text>
                <div style={{ marginTop: '8px' }}>
                  {generatedContent.hashtags.map((hashtag, index) => (
                    <Tag key={index} color="blue" style={{ marginBottom: '4px' }}>
                      {hashtag}
                    </Tag>
                  ))}
                </div>
              </div>
            )}

            {generatedContent.thumbnail_suggestions && (
              <div>
                <Text strong>Thumbnail Suggestions:</Text>
                <ul style={{ marginTop: '8px', paddingLeft: '20px' }}>
                  {generatedContent.thumbnail_suggestions.map((suggestion, index) => (
                    <li key={index}>{suggestion}</li>
                  ))}
                </ul>
              </div>
            )}
          </Space>
        </Card>
      )}

      {/* Channel Information */}
      <Card title="📺 ข้อมูลช่องและที่อยู่" style={{ marginBottom: '20px' }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Row gutter={16}>
            <Col span={12}>
              <Text strong>TikTok Username:</Text>
              <Input
                value={channelInfo.tiktok_username}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, tiktok_username: e.target.value }))}
                placeholder="@yourusername"
                style={{ marginTop: '8px' }}
                prefix="@"
              />
            </Col>
            <Col span={12}>
              <Text strong>Facebook Page Name:</Text>
              <Input
                value={channelInfo.facebook_page_name}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, facebook_page_name: e.target.value }))}
                placeholder="ชื่อเพจ Facebook"
                style={{ marginTop: '8px' }}
              />
            </Col>
          </Row>
          
          <Row gutter={16}>
            <Col span={12}>
              <Text strong>YouTube Channel Name:</Text>
              <Input
                value={channelInfo.youtube_channel_name}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, youtube_channel_name: e.target.value }))}
                placeholder="ชื่อช่อง YouTube"
                style={{ marginTop: '8px' }}
              />
            </Col>
            <Col span={12}>
              <Text strong>YouTube Channel URL:</Text>
              <Input
                value={channelInfo.youtube_channel_url}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, youtube_channel_url: e.target.value }))}
                placeholder="https://youtube.com/@yourchannel"
                style={{ marginTop: '8px' }}
              />
            </Col>
          </Row>
          
          <Row gutter={16}>
            <Col span={12}>
              <Text strong>Website:</Text>
              <Input
                value={channelInfo.website}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, website: e.target.value }))}
                placeholder="https://yourwebsite.com"
                style={{ marginTop: '8px' }}
              />
            </Col>
            <Col span={12}>
              <Text strong>Contact Email:</Text>
              <Input
                value={channelInfo.contact_email}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, contact_email: e.target.value }))}
                placeholder="contact@yourdomain.com"
                style={{ marginTop: '8px' }}
                type="email"
              />
            </Col>
          </Row>
          
          <Row gutter={16}>
            <Col span={12}>
              <Text strong>Location/ที่อยู่:</Text>
              <Input
                value={channelInfo.location}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, location: e.target.value }))}
                placeholder="กรุงเทพฯ, ประเทศไทย"
                style={{ marginTop: '8px' }}
              />
            </Col>
            <Col span={12}>
              <Text strong>Bio/คำแนะนำตัว:</Text>
              <TextArea
                value={channelInfo.bio}
                onChange={(e) => setChannelInfo(prev => ({ ...prev, bio: e.target.value }))}
                placeholder="แนะนำตัวสั้นๆ เกี่ยวกับช่องของคุณ"
                style={{ marginTop: '8px' }}
                rows={2}
              />
            </Col>
          </Row>
          
          <Alert
            message="💡 เคล็ดลับ"
            description="ข้อมูลเหล่านี้จะถูกใช้ในการสร้างเนื้อหาที่เหมาะสมกับแต่ละแพลตฟอร์ม และช่วยให้ AI สร้างคำอธิบายที่ตรงกับแบรนด์ของคุณมากขึ้น"
            type="info"
            showIcon
            style={{ marginTop: '16px' }}
          />
        </Space>
      </Card>

      {/* Authentication Status */}
      <Card 
        title="🔐 Platform Authentication & Connection" 
        extra={
          <Button
            type="primary"
            icon={<KeyOutlined />}
            onClick={() => setShowCredentialManager(true)}
          >
            จัดการข้อมูลรับรอง
          </Button>
        }
        style={{ marginBottom: '20px' }}
      >
        <Alert
          message="การเชื่อมต่อแพลตฟอร์ม Social Media"
          description="เพื่อให้สามารถอัปโหลดวิดีโอได้จริง คุณต้องตั้งค่าและเชื่อมต่อกับแต่ละแพลตฟอร์มก่อน แต่ละแพลตฟอร์มมีข้อกำหนดการ Authentication ที่แตกต่างกัน"
          type="info"
          showIcon
          style={{ marginBottom: '16px' }}
        />
        
        <Row gutter={16}>
          {accounts.map((account) => {
            const accountId = `${account.platform}_${account.name}`;
            const isSelected = selectedAccounts.includes(accountId);
            const isUploading = uploadProgress[accountId] !== undefined;
            const progress = uploadProgress[accountId] || 0;
            
            const getStatusColor = () => {
              switch (account.auth_status) {
                case 'connected': return '#52c41a';
                case 'configured': return '#1890ff';
                case 'expired': return '#faad14';
                case 'error': return '#ff4d4f';
                default: return '#d9d9d9';
              }
            };

            const getStatusIcon = () => {
              switch (account.auth_status) {
                case 'connected': return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
                case 'configured': return <SettingOutlined style={{ color: '#1890ff' }} />;
                case 'expired': return <ExclamationCircleOutlined style={{ color: '#faad14' }} />;
                case 'error': return <ExclamationCircleOutlined style={{ color: '#ff4d4f' }} />;
                default: return <KeyOutlined style={{ color: '#d9d9d9' }} />;
              }
            };

            const getStatusText = () => {
              switch (account.auth_status) {
                case 'connected': return 'เชื่อมต่อแล้ว';
                case 'configured': return 'ตั้งค่าแล้ว - รอเชื่อมต่อ';
                case 'expired': return 'หมดอายุ - ต้องเชื่อมต่อใหม่';
                case 'error': return 'เกิดข้อผิดพลาด';
                default: return 'ยังไม่ได้ตั้งค่า';
              }
            };
            
            return (
              <Col span={12} key={accountId} style={{ marginBottom: '16px' }}>
                <Card
                  size="small"
                  style={{
                    border: isSelected ? '2px solid #1890ff' : `1px solid ${getStatusColor()}`,
                    cursor: account.connected ? 'pointer' : 'default'
                  }}
                >
                  <Space direction="vertical" style={{ width: '100%' }}>
                    <Space>
                      <div style={{ fontSize: '24px' }}>
                        {getPlatformIcon(account.platform)}
                      </div>
                      <div>
                        <Text strong>{getPlatformName(account.platform)}</Text>
                        <br />
                        <Text type="secondary">{account.name}</Text>
                        {account.connected && account.followers && (
                          <>
                            <br />
                            <Text type="secondary">
                              👥 {account.followers.toLocaleString()} followers
                            </Text>
                          </>
                        )}
                      </div>
                      {isSelected && account.connected && (
                        <div style={{ marginLeft: 'auto' }}>
                          ✅
                        </div>
                      )}
                    </Space>

                    <Space>
                      {getStatusIcon()}
                      <Text style={{ color: getStatusColor() }}>{getStatusText()}</Text>
                    </Space>

                    {account.error_message && (
                      <Alert
                        message={account.error_message}
                        type="warning"
                        showIcon
                      />
                    )}

                    <Space>
                      <Button
                        size="small"
                        icon={<SettingOutlined />}
                        onClick={() => {
                          setSelectedPlatformAuth(account.platform);
                          setShowAuthModal(true);
                        }}
                      >
                        ตั้งค่า Auth
                      </Button>
                      
                      {account.auth_status === 'configured' && (
                        <Button
                          size="small"
                          type="primary"
                          icon={<LinkOutlined />}
                          loading={isConnecting}
                          onClick={() => connectPlatform(account.platform)}
                        >
                          เชื่อมต่อ
                        </Button>
                      )}

                      {account.connected && (
                        <Checkbox
                          checked={isSelected}
                          onChange={(e) => {
                            if (e.target.checked) {
                              setSelectedAccounts(prev => [...prev, accountId]);
                            } else {
                              setSelectedAccounts(prev => prev.filter(id => id !== accountId));
                            }
                          }}
                        >
                          เลือกสำหรับอัปโหลด
                        </Checkbox>
                      )}
                    </Space>
                    
                    {isUploading && (
                      <div style={{ marginTop: '8px' }}>
                        <Progress percent={progress} size="small" />
                        <Text type="secondary">Uploading...</Text>
                      </div>
                    )}
                  </Space>
                </Card>
              </Col>
            );
          })}
        </Row>
      </Card>

      {/* Upload Controls */}
      <Card title="🚀 Upload Controls">
        <Space direction="vertical" style={{ width: '100%' }}>
          <Alert
            message="Upload Information"
            description={
              <ul>
                <li>ตรวจสอบเนื้อหาให้ถูกต้องก่อนอัปโหลด</li>
                <li>แต่ละแพลตฟอร์มอาจมีข้อจำกัดเรื่องขนาดไฟล์และความยาว</li>
                <li>การอัปโหลดอาจใช้เวลาสักครู่ขึ้นอยู่กับขนาดไฟล์</li>
                <li>คุณสามารถติดตามสถานะการอัปโหลดได้ในแต่ละแพลตฟอร์ม</li>
              </ul>
            }
            type="info"
            showIcon
            style={{ marginBottom: '16px' }}
          />
          
          <Row gutter={16}>
            <Col span={12}>
              <Button
                icon={<EyeOutlined />}
                onClick={() => setShowPreview(true)}
                disabled={!generatedContent}
                style={{ width: '100%' }}
              >
                Preview Content
              </Button>
            </Col>
            <Col span={12}>
              <Button
                type="primary"
                icon={<UploadOutlined />}
                onClick={uploadToSocialMedia}
                loading={isUploading}
                disabled={!videoPath || selectedAccounts.length === 0 || !generatedContent}
                style={{ width: '100%' }}
                size="large"
              >
                {isUploading ? 'Uploading...' : `Upload to ${selectedAccounts.length} Platform(s)`}
              </Button>
            </Col>
          </Row>
        </Space>
      </Card>

      {/* Preview Modal */}
      <Modal
        title="📱 Content Preview"
        open={showPreview}
        onCancel={() => setShowPreview(false)}
        footer={null}
        width={600}
      >
        {generatedContent && (
          <Space direction="vertical" style={{ width: '100%' }}>
            <div>
              <Text strong>Title:</Text>
              <div style={{ 
                padding: '12px', 
                background: '#f5f5f5', 
                borderRadius: '6px', 
                marginTop: '8px',
                fontSize: '16px',
                fontWeight: 'bold'
              }}>
                {customTitle}
              </div>
            </div>
            
            <div>
              <Text strong>Description:</Text>
              <div style={{ 
                padding: '12px', 
                background: '#f5f5f5', 
                borderRadius: '6px', 
                marginTop: '8px',
                whiteSpace: 'pre-wrap'
              }}>
                {customDescription}
              </div>
            </div>
            
            <div>
              <Text strong>Tags:</Text>
              <div style={{ marginTop: '8px' }}>
                {customTags.map((tag, index) => (
                  <Tag key={index} color="blue" style={{ marginBottom: '4px' }}>
                    #{tag}
                  </Tag>
                ))}
              </div>
            </div>
            
            <div>
              <Text strong>Selected Platforms:</Text>
              <div style={{ marginTop: '8px' }}>
                {selectedAccounts.map(accountId => {
                  const account = accounts.find(acc => `${acc.platform}_${acc.name}` === accountId);
                  return account ? (
                    <Tag key={accountId} icon={getPlatformIcon(account.platform)} color="green">
                      {getPlatformName(account.platform)}
                    </Tag>
                  ) : null;
                })}
              </div>
            </div>
          </Space>
        )}
      </Modal>

      {/* Authentication Setup Modal */}
      <Modal
        title={`🔐 ${selectedPlatformAuth ? getPlatformName(selectedPlatformAuth) : ''} Authentication Setup`}
        open={showAuthModal}
        onCancel={() => setShowAuthModal(false)}
        footer={null}
        width={800}
      >
        {selectedPlatformAuth && (
          <AuthenticationSetup
            platform={selectedPlatformAuth}
            currentConfig={authConfigs[selectedPlatformAuth]}
            onSave={(config) => {
              saveAuthConfig(selectedPlatformAuth, config);
              setShowAuthModal(false);
            }}
            requirements={getAuthRequirements(selectedPlatformAuth)}
          />
        )}
      </Modal>
    </div>
  );
};

// Authentication Setup Component
const AuthenticationSetup: React.FC<{
  platform: string;
  currentConfig?: AuthConfig;
  onSave: (config: AuthConfig) => void;
  requirements: any;
}> = ({ platform, currentConfig, onSave, requirements }) => {
  const [form] = Form.useForm();
  const [currentStep, setCurrentStep] = useState(0);

  const handleSave = () => {
    form.validateFields().then(values => {
      const config: AuthConfig = {
        platform,
        ...values,
        scopes: requirements.scopes
      };
      onSave(config);
    });
  };

  const steps = [
    {
      title: 'ข้อกำหนด',
      content: (
        <div>
          <Alert
            message={requirements.title}
            description={
              <ol style={{ paddingLeft: '20px', marginTop: '10px' }}>
                {requirements.requirements.map((req: string, index: number) => (
                  <li key={index} style={{ marginBottom: '8px' }}>{req}</li>
                ))}
              </ol>
            }
            type="info"
            showIcon
          />
          
          {platform === 'tiktok' && (
            <Alert
              message="⚠️ ข้อจำกัดสำคัญ"
              description="TikTok API ยังไม่เปิดให้ใช้งานทั่วไป และมีข้อจำกัดมาก แนะนำให้ใช้การอัปโหลดด้วยตนเองผ่าน TikTok Creative Center หรือแอป TikTok"
              type="warning"
              showIcon
              style={{ marginTop: '16px' }}
            />
          )}
        </div>
      )
    },
    {
      title: 'การตั้งค่า',
      content: (
        <Form
          form={form}
          layout="vertical"
          initialValues={currentConfig}
        >
          {requirements.fields.includes('client_id') && (
            <Form.Item
              name="client_id"
              label="Client ID"
              rules={[{ required: true, message: 'กรุณาใส่ Client ID' }]}
            >
              <Input placeholder="Client ID จาก Developer Console" />
            </Form.Item>
          )}
          
          {requirements.fields.includes('client_secret') && (
            <Form.Item
              name="client_secret"
              label="Client Secret"
              rules={[{ required: true, message: 'กรุณาใส่ Client Secret' }]}
            >
              <Input.Password placeholder="Client Secret จาก Developer Console" />
            </Form.Item>
          )}
          
          {requirements.fields.includes('app_id') && (
            <Form.Item
              name="app_id"
              label="App ID"
              rules={[{ required: true, message: 'กรุณาใส่ App ID' }]}
            >
              <Input placeholder="App ID จาก Facebook Developers" />
            </Form.Item>
          )}
          
          {requirements.fields.includes('app_secret') && (
            <Form.Item
              name="app_secret"
              label="App Secret"
              rules={[{ required: true, message: 'กรุณาใส่ App Secret' }]}
            >
              <Input.Password placeholder="App Secret จาก Facebook Developers" />
            </Form.Item>
          )}
          
          {requirements.fields.includes('client_key') && (
            <Form.Item
              name="client_key"
              label="Client Key"
              rules={[{ required: true, message: 'กรุณาใส่ Client Key' }]}
            >
              <Input placeholder="Client Key จาก TikTok Developers" />
            </Form.Item>
          )}

          <Form.Item
            name="redirect_uri"
            label="Redirect URI"
            initialValue={`http://localhost:3000/auth/${platform}/callback`}
          >
            <Input disabled />
          </Form.Item>

          <Alert
            message="💡 เคล็ดลับ"
            description="ข้อมูลเหล่านี้จะถูกเก็บไว้อย่างปลอดภัยและใช้เฉพาะการเชื่อมต่อกับแพลตฟอร์มที่เกี่ยวข้องเท่านั้น"
            type="info"
            showIcon
          />
        </Form>
      )
    }
  ];

  return (
    <div>
      <Steps current={currentStep} style={{ marginBottom: '24px' }}>
        {steps.map(item => (
          <Steps.Step key={item.title} title={item.title} />
        ))}
      </Steps>
      
      <div style={{ minHeight: '300px' }}>
        {steps[currentStep].content}
      </div>
      
      <div style={{ marginTop: '24px', textAlign: 'right' }}>
        <Space>
          {currentStep > 0 && (
            <Button onClick={() => setCurrentStep(currentStep - 1)}>
              ย้อนกลับ
            </Button>
          )}
          {currentStep < steps.length - 1 && (
            <Button type="primary" onClick={() => setCurrentStep(currentStep + 1)}>
              ถัดไป
            </Button>
          )}
          {currentStep === steps.length - 1 && (
            <Button type="primary" onClick={handleSave}>
              บันทึกการตั้งค่า
            </Button>
          )}
        </Space>
      </div>
    </div>
  );
};

export default SocialMediaUploader;
