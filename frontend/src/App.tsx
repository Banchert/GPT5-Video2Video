import React, { useState } from 'react';
import { OrganizedVideoTranslator } from './components/OrganizedVideoTranslator';
import './App.css';

export default function App() {
  const [apiKey, setApiKey] = useState<string>('');

  return (
    <div className="app-container">
      <OrganizedVideoTranslator 
        apiKey={apiKey}
        onApiKeyChange={setApiKey}
      />
    </div>
  );
}