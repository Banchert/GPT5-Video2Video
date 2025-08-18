/**
 * App Header Component with beautiful design
 * หัวแอปพลิเคชันที่สวยงาม
 */

import React from 'react';
import { Layout, Typography, Space, Button, Divider } from 'antd';
import { 
  VideoCamera, 
  Sparkles, 
  Globe, 
  Settings, 
  Star,
  Zap
} from 'lucide-react';
import { LanguageSwitcher } from './LanguageSwitcher';
import { useTranslation } from '../hooks/useTranslation';

const { Header } = Layout;
const { Title, Text } = Typography;

interface AppHeaderProps {
  className?: string;
}

export const AppHeader: React.FC<AppHeaderProps> = ({ className }) => {
  const { t } = useTranslation();

  return (
    <Header 
      className={`${className} app-header`}
      style={{
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        padding: '0 24px',
        height: 'auto',
        minHeight: '80px',
        boxShadow: '0 4px 20px rgba(0,0,0,0.1)',
        borderBottom: '1px solid rgba(255,255,255,0.1)'
      }}
    >
      <div style={{ 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'space-between',
        maxWidth: '1400px',
        margin: '0 auto',
        padding: '16px 0'
      }}>
        {/* Left side - Logo and Title */}
        <Space size="large" align="center">
          <div style={{ 
            display: 'flex', 
            alignItems: 'center', 
            padding: '8px 16px',
            background: 'rgba(255,255,255,0.15)',
            borderRadius: '16px',
            backdropFilter: 'blur(10px)'
          }}>
            <div style={{ 
              position: 'relative',
              marginRight: '12px'
            }}>
              <VideoCamera 
                size={32} 
                color="#ffffff" 
                style={{
                  filter: 'drop-shadow(0 2px 4px rgba(0,0,0,0.2))'
                }}
              />
              <Sparkles 
                size={16} 
                color="#ffd700" 
                style={{
                  position: 'absolute',
                  top: '-4px',
                  right: '-4px',
                  animation: 'sparkle 2s ease-in-out infinite'
                }}
              />
            </div>
            
            <div>
              <Title 
                level={2} 
                style={{ 
                  margin: 0, 
                  color: '#ffffff',
                  fontSize: '24px',
                  fontWeight: 700,
                  textShadow: '0 2px 4px rgba(0,0,0,0.2)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px'
                }}
              >
                {t('app.title')}
                <Zap size={20} color="#ffd700" />
              </Title>
              
              <Text 
                style={{ 
                  color: 'rgba(255,255,255,0.9)',
                  fontSize: '13px',
                  display: 'block',
                  marginTop: '2px',
                  textShadow: '0 1px 2px rgba(0,0,0,0.2)'
                }}
              >
                {t('app.subtitle')}
              </Text>
            </div>
          </div>

          {/* Creator Badge */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            padding: '6px 12px',
            background: 'rgba(255,215,0,0.2)',
            borderRadius: '20px',
            border: '1px solid rgba(255,215,0,0.3)'
          }}>
            <Star size={16} color="#ffd700" style={{ marginRight: '6px' }} />
            <Text style={{ 
              color: '#ffd700', 
              fontSize: '12px',
              fontWeight: 600,
              textShadow: '0 1px 2px rgba(0,0,0,0.3)'
            }}>
              {t('app.createdBy')}
            </Text>
          </div>
        </Space>

        {/* Right side - Language Switcher and Actions */}
        <Space size="medium" align="center">
          <LanguageSwitcher size="middle" />
          
          <Divider type="vertical" style={{ 
            borderColor: 'rgba(255,255,255,0.3)',
            height: '32px'
          }} />
          
          <Button
            type="text"
            icon={<Settings size={18} />}
            style={{
              color: 'rgba(255,255,255,0.9)',
              border: '1px solid rgba(255,255,255,0.2)',
              borderRadius: '8px',
              height: '36px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'rgba(255,255,255,0.1)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
            }}
          >
            Settings
          </Button>
        </Space>
      </div>

      {/* Add sparkle animation CSS */}
      <style>{`
        @keyframes sparkle {
          0%, 100% { 
            opacity: 1; 
            transform: scale(1) rotate(0deg); 
          }
          50% { 
            opacity: 0.7; 
            transform: scale(1.2) rotate(180deg); 
          }
        }
        
        .app-header {
          position: relative;
          overflow: hidden;
        }
        
        .app-header::before {
          content: '';
          position: absolute;
          top: 0;
          left: -100%;
          width: 100%;
          height: 100%;
          background: linear-gradient(
            90deg,
            transparent,
            rgba(255,255,255,0.1),
            transparent
          );
          animation: shimmer 3s ease-in-out infinite;
        }
        
        @keyframes shimmer {
          0% { left: -100%; }
          100% { left: 100%; }
        }

        .language-switcher-dropdown .ant-select-item {
          padding: 8px 12px !important;
        }
        
        .language-switcher-dropdown .ant-select-item:hover {
          background-color: rgba(102, 126, 234, 0.1) !important;
        }
      `}</style>
    </Header>
  );
};