import { useEffect, useState } from 'react';

interface CapabilitiesData {
  device: string;
  backend: string;
  queue_available: boolean;
  inputs: Record<string, boolean>;
  supported_formats: { video?: string[]; audio?: string[]; image?: string[] };
  models: {
    openai?: { default?: string; list?: string[] };
    gemini?: { default?: string; list?: string[] };
    openrouter?: any;
  };
  voices?: { supported_languages?: string[] };
  summary?: any;
  features?: Record<string, unknown>;
  rvc_models?: number;
  tts_models?: number;
  endpoints?: string[];
}

export default function EnhancedCapabilitiesPanel() {
  const [data, setData] = useState<CapabilitiesData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [expanded, setExpanded] = useState<boolean>(false);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const envUrl = (import.meta as any).env?.VITE_BACKEND_URL as string | undefined;
        const isDev = Boolean((import.meta as any).env?.DEV);
        let url = '/capabilities';
        if (isDev) {
          // In Vite dev, proxy expects /api prefix
          url = '/api/capabilities';
        } else if (envUrl && envUrl.trim().length > 0) {
          url = envUrl.replace(/\/$/, '') + '/capabilities';
        }
        const res = await fetch(url);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = await res.json();
        if (mounted) {
          setData(json);
          setLoading(false);
        }
      } catch (e: any) {
        if (mounted) {
          setError(e?.message || 'Failed to load capabilities');
          setLoading(false);
        }
      }
    })();
    return () => { mounted = false; };
  }, []);

  // CSS Variables
  const styles = {
    card: {
      background: 'rgba(255,255,255,0.95)',
      borderRadius: '20px',
      padding: '1.5rem',
      boxShadow: '0 10px 30px rgba(0,0,0,0.12)',
      border: '1px solid rgba(255,255,255,0.25)',
      animation: 'fadeIn 0.8s ease-out'
    },
    header: {
      display: 'flex', 
      justifyContent: 'space-between', 
      alignItems: 'center', 
      marginBottom: '1rem'
    },
    title: {
      fontSize: '1.25rem', 
      fontWeight: 600, 
      color: '#111827', 
      display: 'flex', 
      alignItems: 'center', 
      gap: '0.5rem'
    },
    button: {
      padding: '0.5rem 1rem',
      borderRadius: '10px',
      border: '1px solid #e5e7eb',
      background: expanded ? 'rgba(59, 130, 246, 0.1)' : '#f9fafb',
      color: expanded ? '#3b82f6' : '#64748b',
      cursor: 'pointer',
      fontSize: '0.9rem',
      fontWeight: 500,
      transition: 'all 0.2s ease'
    },
    grid: {
      display: 'grid', 
      gridTemplateColumns: '1fr 1fr 1fr', 
      gap: '1.25rem',
      marginTop: '1rem'
    },
    stat: {
      background: 'white',
      padding: '1rem',
      borderRadius: '12px',
      boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
      border: '1px solid #f1f5f9'
    },
    statLabel: {
      fontSize: '0.85rem', 
      color: '#64748b',
      marginBottom: '0.25rem',
      display: 'flex',
      alignItems: 'center',
      gap: '0.5rem'
    },
    statValue: {
      fontWeight: 600,
      color: '#1e293b',
      fontSize: '1.1rem'
    },
    expandedSection: {
      marginTop: '1.5rem', 
      borderTop: '1px solid #e5e7eb', 
      paddingTop: '1.5rem',
      animation: 'fadeIn 0.4s ease-out'
    },
    badgeSuccess: {
      display: 'inline-block',
      padding: '0.2rem 0.5rem',
      borderRadius: '6px',
      fontSize: '0.8rem',
      fontWeight: 500,
      background: 'rgba(16, 185, 129, 0.1)',
      color: '#10b981',
      marginLeft: '0.5rem'
    },
    badgeWarning: {
      display: 'inline-block',
      padding: '0.2rem 0.5rem',
      borderRadius: '6px',
      fontSize: '0.8rem',
      fontWeight: 500,
      background: 'rgba(245, 158, 11, 0.1)',
      color: '#f59e0b',
      marginLeft: '0.5rem'
    },
    badgeDanger: {
      display: 'inline-block',
      padding: '0.2rem 0.5rem',
      borderRadius: '6px',
      fontSize: '0.8rem',
      fontWeight: 500,
      background: 'rgba(239, 68, 68, 0.1)',
      color: '#ef4444',
      marginLeft: '0.5rem'
    },
    errorText: {
      color: '#ef4444',
      padding: '1rem',
      textAlign: 'center' as const,
      fontSize: '0.9rem'
    }
  };

  // Icon components
  const icons = {
    device: '💻',
    engine: '🤖',
    queue: '🔄',
    voices: '🎙️',
    rvc: '🎭',
    formats: '📁',
    inputs: '📥',
    models: '🧠',
    languages: '🌐',
    endpoints: '🔌',
  };

  if (loading) {
    return (
      <div style={styles.card}>
        <div style={styles.header}>
          <h3 style={styles.title}>
            ⚙️ ความสามารถของระบบ (Capabilities)
          </h3>
        </div>
        <div style={{
          padding: '2rem 0',
          textAlign: 'center',
          color: '#6b7280',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '1rem'
        }}>
          <div style={{
            width: '40px',
            height: '40px',
            borderRadius: '50%',
            border: '3px solid #e5e7eb',
            borderTopColor: '#3b82f6',
            animation: 'spin 1s linear infinite'
          }}></div>
          กำลังโหลดข้อมูลความสามารถของระบบ...
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div style={styles.card}>
        <div style={styles.header}>
          <h3 style={styles.title}>
            ⚙️ ความสามารถของระบบ (Capabilities)
          </h3>
        </div>
        <div style={styles.errorText}>
          <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>⚠️</div>
          เกิดข้อผิดพลาดในการโหลดข้อมูล:<br />
          {error}
        </div>
      </div>
    );
  }

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <h3 style={styles.title}>
          ⚙️ ความสามารถของระบบ (System Capabilities)
        </h3>
        <button 
          onClick={() => setExpanded(prev => !prev)} 
          style={styles.button}
        >
          {expanded ? '🔼 ซ่อนรายละเอียด' : '🔽 แสดงรายละเอียด'}
        </button>
      </div>

      {data && (
        <div style={styles.grid}>
          <div style={styles.stat}>
            <div style={styles.statLabel}>
              {icons.device} อุปกรณ์
            </div>
            <div style={styles.statValue}>
              {data.device?.toUpperCase?.() === 'GPU' ? (
                <>GPU <span style={styles.badgeSuccess}>High Performance</span></>
              ) : data.device?.toUpperCase?.() === 'CPU' ? (
                <>CPU <span style={styles.badgeWarning}>Standard</span></>
              ) : (
                data.device?.toUpperCase() || '-'
              )}
            </div>
          </div>

          <div style={styles.stat}>
            <div style={styles.statLabel}>
              {icons.engine} เอนจินแปลภาษา
            </div>
            <div style={styles.statValue}>
              {data.backend?.toUpperCase?.() || '-'}
            </div>
          </div>

          <div style={styles.stat}>
            <div style={styles.statLabel}>
              {icons.queue} คิวงาน (Redis)
            </div>
            <div style={styles.statValue}>
              {data.queue_available ? (
                <>พร้อมใช้งาน <span style={styles.badgeSuccess}>Active</span></>
              ) : (
                <>ไม่พร้อม/ไม่ใช้ <span style={styles.badgeWarning}>Inactive</span></>
              )}
            </div>
          </div>

          <div style={styles.stat}>
            <div style={styles.statLabel}>
              {icons.voices} โมเดลเสียง TTS
            </div>
            <div style={styles.statValue}>
              {(data.tts_models ?? 0) > 0 ? (
                <>{data.tts_models} โมเดล</>
              ) : (
                <>ไม่มีโมเดล</>
              )}
            </div>
          </div>

          <div style={styles.stat}>
            <div style={styles.statLabel}>
              {icons.rvc} โมเดล RVC
            </div>
            <div style={styles.statValue}>
              {(data.rvc_models ?? 0) > 0 ? (
                <>{data.rvc_models} โมเดล</>
              ) : (
                <>ไม่มีโมเดล</>
              )}
            </div>
          </div>

          <div style={styles.stat}>
            <div style={styles.statLabel}>
              {icons.formats} ฟอร์แมต (วิดีโอ/เสียง)
            </div>
            <div style={styles.statValue}>
              {(data.supported_formats?.video?.length || 0) + (data.supported_formats?.audio?.length || 0)} รูปแบบ
            </div>
          </div>
        </div>
      )}

      {expanded && data && (
        <div style={styles.expandedSection}>
          <div style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gap: '1.5rem'
          }}>
            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.75rem', color: '#1e293b' }}>
                {icons.inputs} อินพุตที่รองรับ
              </div>
              <div style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '0.5rem',
                fontSize: '0.9rem'
              }}>
                {Object.entries(data.inputs || {}).map(([k, v]) => (
                  <div key={k} style={{ 
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    padding: '0.4rem 0.75rem',
                    background: v ? 'rgba(16, 185, 129, 0.05)' : 'rgba(239, 68, 68, 0.05)',
                    borderRadius: '6px',
                    color: v ? '#065f46' : '#991b1b'
                  }}>
                    <span>{v ? '✅' : '❌'}</span> {k}
                  </div>
                ))}
              </div>
            </div>

            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.75rem', color: '#1e293b' }}>
                {icons.models} โมเดลที่ใช้ได้
              </div>
              <div style={{
                fontSize: '0.95rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.5rem'
              }}>
                <div style={{ padding: '0.5rem', background: 'rgba(59, 130, 246, 0.05)', borderRadius: '6px' }}>
                  <strong>OpenAI</strong>: {data.models?.openai?.default} 
                  <div style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '0.25rem' }}>
                    มีโมเดลทั้งหมด {data.models?.openai?.list?.length || 0} รุ่น
                  </div>
                </div>
                <div style={{ padding: '0.5rem', background: 'rgba(59, 130, 246, 0.05)', borderRadius: '6px' }}>
                  <strong>Gemini</strong>: {data.models?.gemini?.default}
                  <div style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '0.25rem' }}>
                    มีโมเดลทั้งหมด {data.models?.gemini?.list?.length || 0} รุ่น
                  </div>
                </div>
              </div>
            </div>

            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.75rem', color: '#1e293b' }}>
                {icons.languages} ภาษาเสียงพากย์
              </div>
              <div style={{
                background: 'rgba(59, 130, 246, 0.05)',
                padding: '0.75rem',
                borderRadius: '8px',
                fontSize: '0.9rem',
                color: '#1e293b',
                maxHeight: '100px',
                overflowY: 'auto'
              }}>
                {data.voices?.supported_languages?.join(', ') || 'ไม่มีข้อมูล'}
              </div>
            </div>

            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.75rem', color: '#1e293b' }}>
                {icons.endpoints} เอนด์พอยต์ API
              </div>
              <div style={{
                background: 'rgba(59, 130, 246, 0.05)',
                padding: '0.75rem',
                borderRadius: '8px',
                fontSize: '0.9rem',
                color: '#1e293b'
              }}>
                <div>จำนวน: <strong>{data.endpoints?.length || 0}</strong> endpoints</div>
                <div style={{ fontSize: '0.85rem', marginTop: '0.5rem', color: '#64748b' }}>
                  {data.endpoints?.slice(0, 3).join(', ')}{data.endpoints && data.endpoints.length > 3 ? '...' : ''}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
