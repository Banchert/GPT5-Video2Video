import React from 'react';

interface OpenRouterModelSelectorProps {
  models: any;
  selectedModel: string;
  onModelChange: (modelId: string) => void;
}

const OpenRouterModelSelector: React.FC<OpenRouterModelSelectorProps> = ({
  models,
  selectedModel,
  onModelChange
}) => {
  const [searchTerm, setSearchTerm] = React.useState('');
  const [selectedCategory, setSelectedCategory] = React.useState('all');

  // Filter models based on search and category
  const filteredModels = React.useMemo(() => {
    const allModelIds = Object.keys(models.models);
    
    let filtered = allModelIds;
    
    // Filter by category
    if (selectedCategory !== 'all') {
      filtered = models.categories[selectedCategory] || [];
    }
    
    // Filter by search term
    if (searchTerm) {
      filtered = filtered.filter(modelId => {
        const model = models.models[modelId];
        return model && (
          model.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
          model.provider.toLowerCase().includes(searchTerm.toLowerCase()) ||
          model.description.toLowerCase().includes(searchTerm.toLowerCase())
        );
      });
    }
    
    return filtered;
  }, [models, searchTerm, selectedCategory]);

  return (
    <div style={{ marginBottom: '1.5rem' }}>
      <label style={{
        display: 'block',
        fontWeight: '500',
        marginBottom: '0.5rem',
        color: '#1e293b',
        fontSize: '0.9rem'
      }}>
        🎯 โมเดล OpenRouter
      </label>

      {/* Search and Filter Controls */}
      <div style={{
        display: 'flex',
        gap: '0.5rem',
        marginBottom: '0.75rem'
      }}>
        <input
          type="text"
          placeholder="🔍 ค้นหาโมเดล..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          style={{
            flex: 1,
            padding: '0.5rem 0.75rem',
            border: '1px solid #e2e8f0',
            borderRadius: '8px',
            fontSize: '0.9rem',
            background: 'white'
          }}
        />
        <select
          value={selectedCategory}
          onChange={(e) => setSelectedCategory(e.target.value)}
          style={{
            padding: '0.5rem 0.75rem',
            border: '1px solid #e2e8f0',
            borderRadius: '8px',
            fontSize: '0.9rem',
            background: 'white',
            minWidth: '120px'
          }}
        >
          <option value="all">🌟 ทั้งหมด</option>
          <option value="budget">💰 ประหยัด</option>
          <option value="balanced">⚖️ สมดุล</option>
          <option value="premium">🏆 พรีเมียม</option>
        </select>
      </div>

      {/* Model Selection */}
      <select 
        value={selectedModel}
        onChange={(e) => onModelChange(e.target.value)}
        style={{
          width: '100%',
          padding: '0.75rem 1rem',
          border: '2px solid #e2e8f0',
          borderRadius: '12px',
          fontSize: '1rem',
          transition: 'all 0.3s ease',
          background: 'white'
        }}
      >
        <option value="">เลือกโมเดล...</option>
        {filteredModels.map((modelId) => {
          const model = models.models[modelId];
          if (!model) return null;
          
          return (
            <option key={modelId} value={modelId}>
              {model.name} ({model.provider}) - ${model.price_per_1m_tokens}/1M tokens
            </option>
          );
        })}
      </select>

      {/* Model Info Display */}
      {selectedModel && models.models[selectedModel] && (
        <div style={{
          marginTop: '0.75rem',
          padding: '1rem',
          background: 'rgba(59, 130, 246, 0.05)',
          borderRadius: '8px',
          border: '1px solid rgba(59, 130, 246, 0.2)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '1.1rem', fontWeight: '600', color: '#1e293b' }}>
              {models.models[selectedModel].name}
            </span>
            <span style={{ 
              fontSize: '0.8rem', 
              padding: '0.2rem 0.5rem', 
              background: '#3b82f6', 
              color: 'white', 
              borderRadius: '4px' 
            }}>
              {models.models[selectedModel].provider}
            </span>
          </div>
          
          <div style={{ 
            fontSize: '0.85rem', 
            color: '#64748b', 
            marginBottom: '0.5rem' 
          }}>
            {models.models[selectedModel].description}
          </div>
          
          <div style={{ 
            display: 'flex', 
            gap: '1rem', 
            fontSize: '0.8rem', 
            color: '#475569',
            flexWrap: 'wrap'
          }}>
            <span>
              💰 <strong>${models.models[selectedModel].price_per_1m_tokens}</strong>/1M tokens
            </span>
            <span>
              📏 <strong>{models.models[selectedModel].context_length.toLocaleString()}</strong> context
            </span>
            <span>
              ⭐ <strong>{models.models[selectedModel].best_for}</strong>
            </span>
          </div>
        </div>
      )}

      {/* Quick Recommendations */}
      {!selectedModel && models.recommendations && (
        <div style={{
          marginTop: '0.75rem',
          padding: '0.75rem',
          background: 'rgba(34, 197, 94, 0.05)',
          borderRadius: '8px',
          border: '1px solid rgba(34, 197, 94, 0.2)'
        }}>
          <p style={{ 
            fontSize: '0.85rem', 
            fontWeight: '600', 
            marginBottom: '0.5rem',
            color: '#1e293b'
          }}>
            ⚡ แนะนำสำหรับการใช้งาน:
          </p>
          <div style={{ 
            display: 'grid', 
            gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', 
            gap: '0.5rem' 
          }}>
            <button
              type="button"
              onClick={() => onModelChange(models.recommendations.translation_general)}
              style={{
                padding: '0.4rem 0.6rem',
                border: '1px solid #22c55e',
                borderRadius: '6px',
                fontSize: '0.75rem',
                background: 'white',
                color: '#22c55e',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500'
              }}
            >
              🎯 ทั่วไป
            </button>
            <button
              type="button"
              onClick={() => onModelChange(models.recommendations.translation_quality)}
              style={{
                padding: '0.4rem 0.6rem',
                border: '1px solid #3b82f6',
                borderRadius: '6px',
                fontSize: '0.75rem',
                background: 'white',
                color: '#3b82f6',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500'
              }}
            >
              🌟 คุณภาพสูง
            </button>
            <button
              type="button"
              onClick={() => onModelChange(models.recommendations.translation_budget)}
              style={{
                padding: '0.4rem 0.6rem',
                border: '1px solid #f59e0b',
                borderRadius: '6px',
                fontSize: '0.75rem',
                background: 'white',
                color: '#f59e0b',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500'
              }}
            >
              💰 ประหยัด
            </button>
            <button
              type="button"
              onClick={() => onModelChange(models.recommendations.translation_long_video)}
              style={{
                padding: '0.4rem 0.6rem',
                border: '1px solid #8b5cf6',
                borderRadius: '6px',
                fontSize: '0.75rem',
                background: 'white',
                color: '#8b5cf6',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                fontWeight: '500'
              }}
            >
              🎬 วิดีโอยาว
            </button>
          </div>
        </div>
      )}

      {/* Results Count */}
      {searchTerm && (
        <div style={{
          marginTop: '0.5rem',
          fontSize: '0.8rem',
          color: '#64748b',
          textAlign: 'center'
        }}>
          พบ {filteredModels.length} โมเดลจากการค้นหา "{searchTerm}"
        </div>
      )}
    </div>
  );
};

export default OpenRouterModelSelector;
