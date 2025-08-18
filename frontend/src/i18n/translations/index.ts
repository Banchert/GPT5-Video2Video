/**
 * Translation Index
 * รวมการแปลทุกภาษา
 */

import { thTranslations } from './th';
import { loTranslations } from './lo';
import { enTranslations } from './en';
import type { SupportedLanguage } from '../index';

export const translations = {
  th: thTranslations,
  lo: loTranslations,
  en: enTranslations
} as const;

export type TranslationKeys = keyof typeof thTranslations;

// Type-safe translation getter
export function getTranslation(language: SupportedLanguage) {
  return translations[language] || translations.th;
}