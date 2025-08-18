/**
 * Internationalization (i18n) System
 * สำหรับรองรับภาษาไทย, ลาว, และอังกฤษ
 */

export type SupportedLanguage = 'th' | 'lo' | 'en';

export interface Translation {
  [key: string]: string | Translation;
}

export interface LanguageConfig {
  code: SupportedLanguage;
  name: string;
  nativeName: string;
  flag: string;
}

// Supported languages configuration
export const SUPPORTED_LANGUAGES: LanguageConfig[] = [
  {
    code: 'th',
    name: 'Thai',
    nativeName: 'ไทย',
    flag: '🇹🇭'
  },
  {
    code: 'lo',
    name: 'Lao',
    nativeName: 'ລາວ',
    flag: '🇱🇦'
  },
  {
    code: 'en',
    name: 'English',
    nativeName: 'English',
    flag: '🇺🇸'
  }
];

// Default language
export const DEFAULT_LANGUAGE: SupportedLanguage = 'th';

// Language detection from browser/localStorage
export function detectLanguage(): SupportedLanguage {
  // 1. Check localStorage
  const stored = localStorage.getItem('victor-language') as SupportedLanguage;
  if (stored && SUPPORTED_LANGUAGES.some(lang => lang.code === stored)) {
    return stored;
  }

  // 2. Check browser language
  const browserLang = navigator.language.toLowerCase();
  
  if (browserLang.startsWith('th')) return 'th';
  if (browserLang.startsWith('lo')) return 'lo';
  if (browserLang.startsWith('en')) return 'en';

  // 3. Default fallback
  return DEFAULT_LANGUAGE;
}

// Save language preference
export function saveLanguagePreference(language: SupportedLanguage): void {
  localStorage.setItem('victor-language', language);
}

// Get language configuration
export function getLanguageConfig(code: SupportedLanguage): LanguageConfig {
  return SUPPORTED_LANGUAGES.find(lang => lang.code === code) || SUPPORTED_LANGUAGES[0];
}