import React, { useState, useEffect } from 'react';
import openRouterModels from '../../../openrouter_models.json';

interface Model {
  name: string;
  provider: string;
  price_per_1m_tokens: number;
  context_length: number;
  best_for: string;
  description: string;
}

interface EnhancedOpenRouterSelectorProps {
  apiKey?: string;
  onApiKeyChange?: (key: string) => void;
  onModelChange: (modelId: string) => void;
}

export const EnhancedOpenRouterSelector: React.FC<EnhancedOpenRouterSelectorProps> = ({
  apiKey,
  onApiKeyChange,
  onModelChange,
}) => {
  const [selectedModel, setSelectedModel] = useState(openRouterModels.default_model);

  const handleModelChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const modelId = e.target.value;
    setSelectedModel(modelId);
    onModelChange(modelId);
  };

  const renderModelOptions = (modelIds: string[]) => {
    return modelIds.map((id) => {
      const model = (openRouterModels.models as Record<string, Model>)[id];
      if (!model) return null;
      const price = model.price_per_1m_tokens === 0 ? 'ฟรี' : `$${model.price_per_1m_tokens.toFixed(2)}/1M`;
      return (
        <option key={id} value={id}>
          {model.name} ({price}) - {model.best_for}
        </option>
      );
    });
  };

  return (
    <div className="enhanced-openrouter-selector">
      <div className="setting-group">
        <label className="setting-label">OpenRouter API Key</label>
        <input
          type="password"
          value={apiKey || ''}
          onChange={(e) => onApiKeyChange?.(e.target.value)}
          placeholder="ใส่ OpenRouter API Key"
          className="setting-input"
        />
      </div>
      <div className="setting-group">
        <label className="setting-label">เลือกโมเดล</label>
        <select
          value={selectedModel}
          onChange={handleModelChange}
          className="setting-select"
        >
          <optgroup label="⭐ แนะนำสำหรับไทย/ลาว">
            {renderModelOptions(['openai/gpt-4o-mini', 'anthropic/claude-3.5-sonnet', 'google/gemini-flash-1.5'])}
          </optgroup>
          <optgroup label="💰 ประหยัด (คุณภาพดี)">
            {renderModelOptions(openRouterModels.categories.budget)}
          </optgroup>
          <optgroup label="⚖️ สมดุล (เร็วและคุณภาพสูง)">
            {renderModelOptions(openRouterModels.categories.balanced)}
          </optgroup>
          <optgroup label="💎 พรีเมียม (คุณภาพสูงสุด)">
            {renderModelOptions(openRouterModels.categories.premium)}
          </optgroup>
        </select>
      </div>
      <div className="model-description">
        {selectedModel && (
          <>
            <p>
              <strong>{(openRouterModels.models as Record<string, Model>)[selectedModel]?.name}</strong>
            </p>
            <p>{(openRouterModels.models as Record<string, Model>)[selectedModel]?.description}</p>
          </>
        )}
      </div>
    </div>
  );
};
