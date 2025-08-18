/**
 * Language Switcher Component
 * คอมโพเนนต์สำหรับเปลี่ยนภาษา interface
 */

import React from 'react';
import { Select, Space, Typography } from 'antd';
import { GlobalOutlined } from '@ant-design/icons';
import { SUPPORTED_LANGUAGES, type SupportedLanguage } from '../i18n';
import { useTranslation } from '../hooks/useTranslation';

const { Text } = Typography;

interface LanguageSwitcherProps {
  className?: string;
  showLabel?: boolean;
  size?: 'small' | 'middle' | 'large';
}

export const LanguageSwitcher: React.FC<LanguageSwitcherProps> = ({
  className,
  showLabel = true,
  size = 'middle'
}) => {
  const { currentLanguage, changeLanguage, t } = useTranslation();

  const handleLanguageChange = (language: SupportedLanguage) => {
    changeLanguage(language);
  };

  return (
    <Space size="small" className={className}>
      {showLabel && (
        <Text type="secondary">
          <GlobalOutlined style={{ marginRight: 4 }} />
          {t('language.switcher')}
        </Text>
      )}
      
      <Select
        value={currentLanguage}
        onChange={handleLanguageChange}
        size={size}
        style={{ minWidth: 120 }}
        options={SUPPORTED_LANGUAGES.map(lang => ({
          value: lang.code,
          label: (
            <Space size="small">
              <span style={{ fontSize: '16px' }}>{lang.flag}</span>
              <span>{lang.nativeName}</span>
            </Space>
          )
        }))}
        suffixIcon={<GlobalOutlined />}
        popupClassName="language-switcher-dropdown"
      />
    </Space>
  );
};