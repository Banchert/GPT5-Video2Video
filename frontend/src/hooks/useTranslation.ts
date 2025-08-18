/**
 * Translation Hook
 * Hook สำหรับจัดการการแปลภาษา
 */

import { useState, useEffect, useCallback } from 'react';
import { 
  detectLanguage, 
  saveLanguagePreference, 
  type SupportedLanguage 
} from '../i18n';
import { getTranslation } from '../i18n/translations';

export function useTranslation() {
  const [currentLanguage, setCurrentLanguage] = useState<SupportedLanguage>(() => 
    detectLanguage()
  );

  const translations = getTranslation(currentLanguage);

  // Change language function
  const changeLanguage = useCallback((language: SupportedLanguage) => {
    setCurrentLanguage(language);
    saveLanguagePreference(language);
    
    // Update document language attribute
    document.documentElement.lang = language;
  }, []);

  // Translation function with nested key support
  const t = useCallback((key: string, fallback?: string): string => {
    const keys = key.split('.');
    let value: any = translations;
    
    for (const k of keys) {
      if (value && typeof value === 'object' && k in value) {
        value = value[k];
      } else {
        return fallback || key;
      }
    }
    
    return typeof value === 'string' ? value : fallback || key;
  }, [translations]);

  // Initialize language on mount
  useEffect(() => {
    document.documentElement.lang = currentLanguage;
  }, [currentLanguage]);

  return {
    currentLanguage,
    changeLanguage,
    t,
    translations
  };
}