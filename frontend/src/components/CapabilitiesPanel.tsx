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

interface CapabilitiesPanelProps {
  onOpenRVCManager?: () => void;
}

export default function CapabilitiesPanel({ onOpenRVCManager }: CapabilitiesPanelProps) {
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

  return (
    <div style={{
      background: 'rgba(255,255,255,0.95)',
      borderRadius: '20px',
      padding: '1.5rem',
      boxShadow: '0 10px 30px rgba(0,0,0,0.12)',
      border: '1px solid rgba(255,255,255,0.25)'
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
        <h3 style={{ fontSize: '1.25rem', fontWeight: 600, color: '#111827', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          ⚙️ ความสามารถของระบบ (Capabilities)
        </h3>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          {onOpenRVCManager && (
            <button onClick={onOpenRVCManager} style={{
              padding: '0.35rem 0.75rem',
              borderRadius: '10px',
              border: '1px solid #e5e7eb',
              background: 'linear-gradient(135deg, #3b82f6, #8b5cf6)',
              color: 'white',
              cursor: 'pointer',
              fontSize: '0.9rem'
            }}>
              🎭 จัดการ RVC
            </button>
          )}
          <button onClick={() => setExpanded(v => !v)} style={{
            padding: '0.35rem 0.75rem',
            borderRadius: '10px',
            border: '1px solid #e5e7eb',
            background: '#f9fafb',
            cursor: 'pointer'
          }}>
            {expanded ? 'ซ่อนรายละเอียด' : 'แสดงรายละเอียด'}
          </button>
        </div>
      </div>

      {loading && (
        <div style={{ color: '#6b7280' }}>กำลังโหลดข้อมูล...</div>
      )}
      {error && (
        <div style={{ color: '#b91c1c' }}>เกิดข้อผิดพลาด: {error}</div>
      )}
      {data && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
          <div>
            <div style={{ fontSize: '0.9rem', color: '#6b7280' }}>อุปกรณ์</div>
            <div style={{ fontWeight: 600 }}>{data.device?.toUpperCase?.() || '-'}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.9rem', color: '#6b7280' }}>เอนจินแปลภาษา</div>
            <div style={{ fontWeight: 600 }}>{data.backend?.toUpperCase?.() || '-'}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.9rem', color: '#6b7280' }}>คิวงาน (Redis)</div>
            <div style={{ fontWeight: 600 }}>{data.queue_available ? 'พร้อมใช้งาน' : 'ไม่พร้อม/ไม่ใช้'}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.9rem', color: '#6b7280' }}>โมเดลเสียง TTS</div>
            <div style={{ fontWeight: 600 }}>{data.tts_models ?? 0}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.9rem', color: '#6b7280' }}>โมเดล RVC</div>
            <div style={{ fontWeight: 600 }}>{data.rvc_models ?? 0}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.9rem', color: '#6b7280' }}>ฟอร์แมตที่รองรับ (วิดีโอ/เสียง)</div>
            <div style={{ fontWeight: 600 }}>
              {(data.supported_formats?.video?.length || 0)} / {(data.supported_formats?.audio?.length || 0)}
            </div>
          </div>
        </div>
      )}

      {expanded && data && (
        <div style={{ marginTop: '1rem', borderTop: '1px solid #e5e7eb', paddingTop: '1rem' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>อินพุตที่รองรับ</div>
              <ul style={{ margin: 0, paddingLeft: '1rem', color: '#374151' }}>
                {Object.entries(data.inputs || {}).map(([k, v]) => (
                  <li key={k}>{k}: {v ? '✅' : '❌'}</li>
                ))}
              </ul>
            </div>
            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>โมเดลที่ใช้ได้</div>
              <div style={{ fontSize: '0.95rem' }}>
                <div><strong>OpenAI</strong>: {data.models?.openai?.default} ({data.models?.openai?.list?.length || 0} รุ่น)</div>
                <div><strong>Gemini</strong>: {data.models?.gemini?.default} ({data.models?.gemini?.list?.length || 0} รุ่น)</div>
              </div>
            </div>
            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>ภาษาเสียงพากย์</div>
              <div>{data.voices?.supported_languages?.join(', ') || '-'}</div>
            </div>
            <div>
              <div style={{ fontWeight: 600, marginBottom: '0.5rem' }}>เอนด์พอยต์</div>
              <div style={{ fontSize: '0.9rem', color: '#374151' }}>{data.endpoints?.length || 0} endpoints</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
} 