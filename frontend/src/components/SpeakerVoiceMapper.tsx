import React, { useState, useEffect } from 'react';
import { SpeakerProfile, VoiceMapping } from '../types/video-translation';

interface SpeakerVoiceMapperProps {
  speakers: SpeakerProfile[];
  voiceMappings: { [speakerId: string]: VoiceMapping };
  ttsProvider: string;
  onVoiceMappingChange: (speakerId: string, mapping: VoiceMapping) => void;
  onVoiceMappingsUpdate: (mappings: { [speakerId: string]: VoiceMapping }) => void;
}

const SpeakerVoiceMapper: React.FC<SpeakerVoiceMapperProps> = ({
  speakers,
  voiceMappings,
  ttsProvider,
  onVoiceMappingChange,
  onVoiceMappingsUpdate,
}) => {
  const [isVisible, setIsVisible] = useState(false);

  // Available voices by provider
  const availableVoices = {
    'edge': {
      'male': [
        { id: 'th-TH-NiwatNeural', name: 'Thai Male (Niwat)', lang: 'Thai' },
        { id: 'lo-LA-ChanthavongNeural', name: 'Lao Male (Chanthavong)', lang: 'Lao' },
        { id: 'en-US-GuyNeural', name: 'English Male (Guy)', lang: 'English' },
        { id: 'en-US-BrianNeural', name: 'English Male (Brian)', lang: 'English' },
        { id: 'ja-JP-KeitaNeural', name: 'Japanese Male (Keita)', lang: 'Japanese' },
      ],
      'female': [
        { id: 'th-TH-PremwadeeNeural', name: 'Thai Female (Premwadee)', lang: 'Thai' },
        { id: 'lo-LA-KeomanyNeural', name: 'Lao Female (Keomany)', lang: 'Lao' },
        { id: 'en-US-JennyNeural', name: 'English Female (Jenny)', lang: 'English' },
        { id: 'en-US-AriaNeural', name: 'English Female (Aria)', lang: 'English' },
        { id: 'ja-JP-NanamiNeural', name: 'Japanese Female (Nanami)', lang: 'Japanese' },
      ]
    },
    'google': {
      'male': [
        { id: 'th-TH-Standard-B', name: 'Thai Male (Standard)', lang: 'Thai' },
        { id: 'th-TH-Wavenet-B', name: 'Thai Male (Wavenet)', lang: 'Thai' },
        { id: 'lo-LA-Standard-B', name: 'Lao Male (Standard)', lang: 'Lao' },
        { id: 'en-US-Standard-B', name: 'English Male (Standard)', lang: 'English' },
        { id: 'en-US-Wavenet-B', name: 'English Male (Wavenet)', lang: 'English' },
      ],
      'female': [
        { id: 'th-TH-Standard-A', name: 'Thai Female (Standard)', lang: 'Thai' },
        { id: 'th-TH-Wavenet-A', name: 'Thai Female (Wavenet)', lang: 'Thai' },
        { id: 'lo-LA-Standard-A', name: 'Lao Female (Standard)', lang: 'Lao' },
        { id: 'en-US-Standard-A', name: 'English Female (Standard)', lang: 'English' },
        { id: 'en-US-Wavenet-A', name: 'English Female (Wavenet)', lang: 'English' },
      ]
    },
    'gemini': {
      'male': [
        { id: 'th-male-1', name: 'Thai Male Voice 1', lang: 'Thai' },
        { id: 'th-male-2', name: 'Thai Male Voice 2', lang: 'Thai' },
        { id: 'en-male-1', name: 'English Male Voice 1', lang: 'English' },
      ],
      'female': [
        { id: 'th-female-1', name: 'Thai Female Voice 1', lang: 'Thai' },
        { id: 'th-female-2', name: 'Thai Female Voice 2', lang: 'Thai' },
        { id: 'en-female-1', name: 'English Female Voice 1', lang: 'English' },
      ]
    }
  };

  const provider = ttsProvider === 'google-cloud' ? 'google' : 
                  ttsProvider === 'edge-tts' ? 'edge' : 
                  ttsProvider;

  const updateVoiceMapping = (speakerId: string, updates: Partial<VoiceMapping>) => {
    const currentMapping = voiceMappings[speakerId] || {
      speaker_id: speakerId,
      gender: speakers.find(s => s.speaker_id === speakerId)?.gender || 'unknown',
      tts_provider: provider,
      voice_name: '',
      speed_rate: 1.0,
      pitch_adjustment: 0.0,
    };

    const updatedMapping = { ...currentMapping, ...updates };
    onVoiceMappingChange(speakerId, updatedMapping);
  };

  const autoAssignVoices = () => {
    const newMappings: { [speakerId: string]: VoiceMapping } = {};
    
    speakers.forEach((speaker, index) => {
      const genderVoices = availableVoices[provider]?.[speaker.gender === 'unknown' ? 'male' : speaker.gender] || [];
      const voiceIndex = index % genderVoices.length;
      const selectedVoice = genderVoices[voiceIndex] || genderVoices[0];

      if (selectedVoice) {
        newMappings[speaker.speaker_id] = {
          speaker_id: speaker.speaker_id,
          gender: speaker.gender,
          tts_provider: provider,
          voice_name: selectedVoice.id,
          speed_rate: 1.0,
          pitch_adjustment: 0.0,
        };
      }
    });

    onVoiceMappingsUpdate(newMappings);
  };

  const getGenderIcon = (gender: string) => {
    switch (gender) {
      case 'male': return '👨';
      case 'female': return '👩';
      default: return '👤';
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600';
    if (confidence >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  if (speakers.length === 0) {
    return null;
  }

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center">
          <div className="w-3 h-8 bg-gradient-to-b from-purple-500 to-pink-600 rounded-full mr-4"></div>
          <h2 className="text-2xl font-bold text-gray-800">🎭 Speaker Voice Mapping</h2>
        </div>
        <button
          className="text-sm text-gray-600 hover:text-gray-800"
          onClick={() => setIsVisible(!isVisible)}
        >
          {isVisible ? '🔼 Hide' : '🔽 Show'} ({speakers.length} speakers)
        </button>
      </div>

      {isVisible && (
        <div className="space-y-6">
          <div className="flex justify-between items-center">
            <p className="text-sm text-gray-600">
              Configure voice mapping for each detected speaker
            </p>
            <button
              className="px-4 py-2 bg-purple-500 text-white rounded-lg hover:bg-purple-600 transition-colors"
              onClick={autoAssignVoices}
            >
              ⚡ Auto-assign Voices
            </button>
          </div>

          <div className="grid gap-4">
            {speakers.map((speaker) => {
              const mapping = voiceMappings[speaker.speaker_id];
              const genderVoices = availableVoices[provider]?.[speaker.gender === 'unknown' ? 'male' : speaker.gender] || [];
              
              return (
                <div
                  key={speaker.speaker_id}
                  className="border border-gray-200 rounded-lg p-4 bg-gray-50"
                >
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center space-x-3">
                      <span className="text-2xl">{getGenderIcon(speaker.gender)}</span>
                      <div>
                        <h3 className="font-semibold text-gray-800">
                          Speaker {speaker.speaker_id}
                        </h3>
                        <p className="text-sm text-gray-600">
                          {speaker.gender} • 
                          <span className={`ml-1 font-medium ${getConfidenceColor(speaker.confidence)}`}>
                            {(speaker.confidence * 100).toFixed(0)}% confidence
                          </span>
                          • {speaker.avg_pitch.toFixed(0)}Hz • {speaker.segments_count} segments
                        </p>
                      </div>
                    </div>
                    <div className="text-right text-sm text-gray-600">
                      <div>{(speaker.duration).toFixed(1)}s total</div>
                      <div>{speaker.avg_energy.toFixed(3)} energy</div>
                    </div>
                  </div>

                  <div className="grid md:grid-cols-2 gap-4">
                    {/* Voice Selection */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        🎤 Voice Selection
                      </label>
                      <select
                        className="w-full p-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                        value={mapping?.voice_name || ''}
                        onChange={(e) => updateVoiceMapping(speaker.speaker_id, { voice_name: e.target.value })}
                      >
                        <option value="">Select voice...</option>
                        {genderVoices.map((voice) => (
                          <option key={voice.id} value={voice.id}>
                            {voice.name} ({voice.lang})
                          </option>
                        ))}
                      </select>
                    </div>

                    {/* Voice Adjustments */}
                    <div className="space-y-3">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          ⚡ Speed Rate: {mapping?.speed_rate?.toFixed(1) || '1.0'}x
                        </label>
                        <input
                          type="range"
                          min="0.5"
                          max="2.0"
                          step="0.1"
                          value={mapping?.speed_rate || 1.0}
                          onChange={(e) => updateVoiceMapping(speaker.speaker_id, { speed_rate: parseFloat(e.target.value) })}
                          className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          🎵 Pitch: {mapping?.pitch_adjustment ? (mapping.pitch_adjustment > 0 ? '+' : '') + mapping.pitch_adjustment.toFixed(0) + 'Hz' : '0Hz'}
                        </label>
                        <input
                          type="range"
                          min="-50"
                          max="50"
                          step="5"
                          value={mapping?.pitch_adjustment || 0}
                          onChange={(e) => updateVoiceMapping(speaker.speaker_id, { pitch_adjustment: parseFloat(e.target.value) })}
                          className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Preview Controls */}
                  <div className="flex justify-between items-center mt-3 pt-3 border-t border-gray-200">
                    <div className="text-sm text-gray-600">
                      Current: {mapping?.voice_name ? 
                        genderVoices.find(v => v.id === mapping.voice_name)?.name || 'Unknown Voice'
                        : 'No voice selected'
                      }
                    </div>
                    <button
                      className="px-3 py-1 text-sm bg-gray-200 text-gray-700 rounded hover:bg-gray-300 transition-colors"
                      onClick={() => {
                        // TODO: Implement voice preview
                        console.log('Preview voice for', speaker.speaker_id);
                      }}
                    >
                      🔊 Preview
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Summary */}
          <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
            <h4 className="text-sm font-semibold text-gray-700 mb-2">📊 Configuration Summary</h4>
            <div className="text-sm text-gray-600 space-y-1">
              <div>• Total Speakers: {speakers.length}</div>
              <div>• TTS Provider: {ttsProvider}</div>
              <div>• Configured Voices: {Object.keys(voiceMappings).length}/{speakers.length}</div>
              <div>• Gender Distribution: 
                {speakers.filter(s => s.gender === 'male').length} male, 
                {speakers.filter(s => s.gender === 'female').length} female, 
                {speakers.filter(s => s.gender === 'unknown').length} unknown
              </div>
            </div>
          </div>

          {/* Natural TTS Info */}
          <div className="mt-4 p-4 bg-green-50 rounded-lg border border-green-200">
            <div className="flex items-center mb-2">
              <span className="text-green-600 mr-2">🌟</span>
              <h4 className="text-sm font-semibold text-gray-700">Natural TTS Timing</h4>
            </div>
            <p className="text-sm text-gray-600">
              The system will generate speech at natural speed without time-stretching. Each speaker's audio 
              will be positioned at the correct timestamp, allowing for natural conversation flow and better audio quality.
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default SpeakerVoiceMapper;
