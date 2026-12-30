import React from 'react';
import { useI18n } from '../../i18n';

export const SEARCH_PROVIDERS = [
    {
        id: 'duckduckgo',
        name: 'DuckDuckGo',
        description: 'Hybrid web + news search with smart optimization. Fast and free.',
        requiresKey: false,
        keyType: null,
    },
    {
        id: 'serper',
        name: 'Serper (Google)',
        description: 'Real Google search results. 2,500 free queries. Fast and accurate.',
        requiresKey: true,
        keyType: 'serper',
    },
    {
        id: 'tavily',
        name: 'Tavily',
        description: 'Purpose-built for LLMs. Returns rich, relevant content. Requires API key.',
        requiresKey: true,
        keyType: 'tavily',
    },
    {
        id: 'brave',
        name: 'Brave Search',
        description: 'Privacy-focused search. 2,000 free queries/month. Requires API key.',
        requiresKey: true,
        keyType: 'brave',
    },
    {
        id: 'tinyfish',
        name: 'TinyFish',
        description: 'AI-powered search with free tier (5 req/min). Free API key, no credit card. Includes batch content fetching.',
        requiresKey: true,
        keyType: 'tinyfish',
    },
    {
        id: 'parallel',
        name: 'Parallel MCP',
        description: 'Free web search with no API key. Sends your search query and any article URLs selected for fetching to Parallel.',
        requiresKey: false,
        keyType: null,
    },
    {
        id: 'keenable',
        name: 'Keenable',
        description: 'Search and fetch pages without an API key. Keenable logs your query, which can include your full prompt, and any URLs sent for fetching.',
        requiresKey: false,
        keyType: null,
    },
    {
        id: 'specstream',
        name: 'SpecStream',
        description: 'Requires an API key. SpecStream receives your query, which can include your full prompt, and any URLs sent for fetching. Search history is saved unless zero retention is enabled on your key.',
        requiresKey: true,
        keyType: 'specstream',
    },
    {
        id: 'searchapi',
        name: 'SearchApi',
        description: 'Requires an API key. SearchApi receives your query, which can include your full prompt. Jina Reader receives any URLs sent for fetching.',
        requiresKey: true,
        keyType: 'searchapi',
    },
    {
        id: 'webrouter',
        availabilityKey: 'webrouter_available',
        name: 'WebRouter',
        description: 'Keyless search and article fetching. Nimble and Tavily may receive your search query and URLs selected for fetching.',
        requiresKey: false,
        keyType: null,
    },
    {
        id: 'supersearch',
        availabilityKey: 'supersearch_available',
        name: 'SuperSearch (papers)',
        description: 'Sends your query, which may include your full prompt, to arXiv and Semantic Scholar. Returns paper excerpts and source status without fetching articles.',
        requiresKey: false,
        keyType: null,
    },
    {
        id: 'supersearch_public',
        availabilityKey: 'supersearch_available',
        name: 'SuperSearch (public)',
        description: 'Use public queries only. Selected services may receive your full prompt. DDGS can contact multiple engines. Cached queries and results can remain on disk until cleared, even after the 24-hour reuse period.',
        requiresKey: false,
        keyType: null,
    },
];

export default function SearchSettings({
    settings,
    selectedSearchProvider,
    setSelectedSearchProvider,
    supersearchSources,
    setSupersearchSources,
    // Serper (Google)
    serperApiKey,
    setSerperApiKey,
    handleTestSerper,
    isTestingSerper,
    serperTestResult,
    setSerperTestResult,
    // Tavily
    tavilyApiKey,
    setTavilyApiKey,
    handleTestTavily,
    isTestingTavily,
    tavilyTestResult,
    setTavilyTestResult,
    // Brave
    braveApiKey,
    setBraveApiKey,
    handleTestBrave,
    isTestingBrave,
    braveTestResult,
    setBraveTestResult,
    // TinyFish
    tinyfishApiKey,
    setTinyfishApiKey,
    handleTestTinyfish,
    isTestingTinyfish,
    tinyfishTestResult,
    setTinyfishTestResult,
    // SpecStream
    specstreamApiKey,
    setSpecstreamApiKey,
    handleTestSpecstream,
    isTestingSpecstream,
    specstreamTestResult,
    setSpecstreamTestResult,
    // SearchApi
    searchapiApiKey,
    setSearchapiApiKey,
    handleTestSearchapi,
    isTestingSearchapi,
    searchapiTestResult,
    setSearchapiTestResult,
    // Other Settings
    fullContentResults,
    setFullContentResults,
    searchKeywordExtraction,
    setSearchKeywordExtraction,
    // New DuckDuckGo optimization settings
    searchResultCount,
    setSearchResultCount,
    searchHybridMode,
    setSearchHybridMode,
    onDisconnectSearchKey,
}) {
    const { t } = useI18n();
    const isAvailable = provider => {
        if (provider.id === 'supersearch_public' && !settings?.supersearch_profiles) return false;
        return !provider.availabilityKey || settings?.[provider.availabilityKey];
    };

    return (
        <section className="settings-section">
            <h3>{t('Web Search Provider')}</h3>
            <div className="provider-options">
                {SEARCH_PROVIDERS.filter(provider => (
                    isAvailable(provider) || selectedSearchProvider === provider.id
                )).map(provider => (
                    <div key={provider.id} className={`provider-option-container ${selectedSearchProvider === provider.id ? 'selected' : ''}`}>
                        <label className="provider-option">
                            <input
                                type="radio"
                                name="search_provider"
                                value={provider.id}
                                checked={selectedSearchProvider === provider.id}
                                disabled={!isAvailable(provider)}
                                onChange={() => setSelectedSearchProvider(provider.id)}
                            />
                            <div className="provider-info">
                                <span className="provider-name">{provider.name}</span>
                                <span className="provider-description">{t(provider.description)}</span>
                            </div>
                        </label>

                        {provider.id === 'supersearch_public' && selectedSearchProvider === provider.id && settings.supersearch_profiles && (
                            <div className="provider-config-nested">
                                <p className="setting-description">{t('These sources apply to all public searches, including saved advisor presets. No articles are fetched.')}</p>
                                <div className="api-key-input-row">
                                    <button type="button" className="test-button" onClick={() => setSupersearchSources(settings.supersearch_profiles.general)}>
                                        {t('General search')}
                                    </button>
                                    <button type="button" className="test-button" onClick={() => setSupersearchSources(settings.supersearch_profiles.developer)}>
                                        {t('Developer search')}
                                    </button>
                                </div>
                                {Object.entries(settings.supersearch_source_names).map(([id, name]) => {
                                    const checked = supersearchSources.includes(id);
                                    const available = settings.supersearch_available_sources.includes(id);
                                    return (
                                        <label key={id} className="provider-option">
                                            <input
                                                type="checkbox"
                                                checked={checked}
                                                disabled={checked ? supersearchSources.length === 1 : !available}
                                                onChange={() => setSupersearchSources(checked
                                                    ? supersearchSources.filter(item => item !== id)
                                                    : [...supersearchSources, id])}
                                            />
                                            {name}{!available && t(' (unavailable locally)')}
                                        </label>
                                    );
                                })}
                            </div>
                        )}

                        {/* Inline API Key Input for Serper (Google) */}
                        {selectedSearchProvider === 'serper' && provider.id === 'serper' && (
                            <div className="inline-api-key-section">
                                <div className="api-key-input-row">
                                    <input
                                        type="password"
                                        placeholder={settings?.serper_api_key_set ? '••••••••••••••••' : t('Enter Serper API key')}
                                        value={serperApiKey}
                                        onChange={e => {
                                            setSerperApiKey(e.target.value);
                                            if (setSerperTestResult) setSerperTestResult(null);
                                        }}
                                        className={settings?.serper_api_key_set && !serperApiKey ? 'key-configured' : ''}
                                    />
                                    <button
                                        type="button"
                                        className="test-button"
                                        onClick={handleTestSerper}
                                        disabled={isTestingSerper || (!serperApiKey && !settings?.serper_api_key_set)}
                                    >
                                        {isTestingSerper ? t('Testing...') : (settings?.serper_api_key_set && !serperApiKey ? t('Retest') : t('Test'))}
                                    </button>
                                </div>
                                {settings?.serper_api_key_set && !serperApiKey && (
                                    <div className="key-status set key-status-row">
                                        <span>✓ {t('API key configured')}</span>
                                        <button
                                            type="button"
                                            className="test-button danger"
                                            onClick={() => onDisconnectSearchKey?.('serper')}
                                        >
                                            {t('Disconnect')}
                                        </button>
                                    </div>
                                )}
                                {serperTestResult && (
                                    <div className={`test-result ${serperTestResult.success ? 'success' : 'error'}`}>
                                        {serperTestResult.success ? '✓' : '✗'} {t(serperTestResult.message)}
                                    </div>
                                )}
                                <a 
                                    href="https://serper.dev" 
                                    target="_blank" 
                                    rel="noopener noreferrer"
                                    className="api-key-link"
                                    style={{ marginTop: '8px', display: 'inline-block', fontSize: 'calc(12px * var(--font-scale))', color: '#60a5fa' }}
                                >
                                    {t('Get API key at')} serper.dev →
                                </a>
                            </div>
                        )}

                        {/* Inline API Key Input for Tavily */}
                        {selectedSearchProvider === 'tavily' && provider.id === 'tavily' && (
                            <div className="inline-api-key-section">
                                <div className="api-key-input-row">
                                    <input
                                        type="password"
                                        placeholder={settings?.tavily_api_key_set ? '••••••••••••••••' : t('Enter Tavily API key')}
                                        value={tavilyApiKey}
                                        onChange={e => {
                                            setTavilyApiKey(e.target.value);
                                            if (setTavilyTestResult) setTavilyTestResult(null);
                                        }}
                                        className={settings?.tavily_api_key_set && !tavilyApiKey ? 'key-configured' : ''}
                                    />
                                    <button
                                        type="button"
                                        className="test-button"
                                        onClick={handleTestTavily}
                                        disabled={isTestingTavily || (!tavilyApiKey && !settings?.tavily_api_key_set)}
                                    >
                                        {isTestingTavily ? t('Testing...') : (settings?.tavily_api_key_set && !tavilyApiKey ? t('Retest') : t('Test'))}
                                    </button>
                                </div>
                                {settings?.tavily_api_key_set && !tavilyApiKey && (
                                    <div className="key-status set key-status-row">
                                        <span>✓ {t('API key configured')}</span>
                                        <button
                                            type="button"
                                            className="test-button danger"
                                            onClick={() => onDisconnectSearchKey?.('tavily')}
                                        >
                                            {t('Disconnect')}
                                        </button>
                                    </div>
                                )}
                                {tavilyTestResult && (
                                    <div className={`test-result ${tavilyTestResult.success ? 'success' : 'error'}`}>
                                        {tavilyTestResult.success ? '✓' : '✗'} {t(tavilyTestResult.message)}
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Inline API Key Input for Brave */}
                        {selectedSearchProvider === 'brave' && provider.id === 'brave' && (
                            <div className="inline-api-key-section">
                                <div className="api-key-input-row">
                                    <input
                                        type="password"
                                        placeholder={settings?.brave_api_key_set ? '••••••••••••••••' : t('Enter Brave API key')}
                                        value={braveApiKey}
                                        onChange={e => {
                                            setBraveApiKey(e.target.value);
                                            if (setBraveTestResult) setBraveTestResult(null);
                                        }}
                                        className={settings?.brave_api_key_set && !braveApiKey ? 'key-configured' : ''}
                                    />
                                    <button
                                        type="button"
                                        className="test-button"
                                        onClick={handleTestBrave}
                                        disabled={isTestingBrave || (!braveApiKey && !settings?.brave_api_key_set)}
                                    >
                                        {isTestingBrave ? t('Testing...') : (settings?.brave_api_key_set && !braveApiKey ? t('Retest') : t('Test'))}
                                    </button>
                                </div>
                                {settings?.brave_api_key_set && !braveApiKey && (
                                    <div className="key-status set key-status-row">
                                        <span>✓ {t('API key configured')}</span>
                                        <button
                                            type="button"
                                            className="test-button danger"
                                            onClick={() => onDisconnectSearchKey?.('brave')}
                                        >
                                            {t('Disconnect')}
                                        </button>
                                    </div>
                                )}
                                {braveTestResult && (
                                    <div className={`test-result ${braveTestResult.success ? 'success' : 'error'}`}>
                                        {braveTestResult.success ? '✓' : '✗'} {t(braveTestResult.message)}
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Inline API Key Input for TinyFish */}
                        {selectedSearchProvider === 'tinyfish' && provider.id === 'tinyfish' && (
                            <div className="inline-api-key-section">
                                <div className="api-key-input-row">
                                    <input
                                        type="password"
                                        placeholder={settings?.tinyfish_api_key_set ? '••••••••••••••••' : t('Enter TinyFish API key')}
                                        value={tinyfishApiKey}
                                        onChange={e => {
                                            setTinyfishApiKey(e.target.value);
                                            if (setTinyfishTestResult) setTinyfishTestResult(null);
                                        }}
                                        className={settings?.tinyfish_api_key_set && !tinyfishApiKey ? 'key-configured' : ''}
                                    />
                                    <button
                                        type="button"
                                        className="test-button"
                                        onClick={handleTestTinyfish}
                                        disabled={isTestingTinyfish || (!tinyfishApiKey && !settings?.tinyfish_api_key_set)}
                                    >
                                        {isTestingTinyfish ? t('Testing...') : (settings?.tinyfish_api_key_set && !tinyfishApiKey ? t('Retest') : t('Test'))}
                                    </button>
                                </div>
                                {settings?.tinyfish_api_key_set && !tinyfishApiKey && (
                                    <div className="key-status set key-status-row">
                                        <span>✓ {t('API key configured')}</span>
                                        <button
                                            type="button"
                                            className="test-button danger"
                                            onClick={() => onDisconnectSearchKey?.('tinyfish')}
                                        >
                                            {t('Disconnect')}
                                        </button>
                                    </div>
                                )}
                                {tinyfishTestResult && (
                                    <div className={`test-result ${tinyfishTestResult.success ? 'success' : 'error'}`}>
                                        {tinyfishTestResult.success ? '✓' : '✗'} {t(tinyfishTestResult.message)}
                                    </div>
                                )}
                                <div className="rate-limit-notice" style={{ marginTop: '8px', fontSize: 'calc(12px * var(--font-scale))', color: '#94a3b8' }}>
                                    ⚠ {t('Free tier: 5 searches/min. Upgrade at')} <a href="https://agent.tinyfish.ai" target="_blank" rel="noopener noreferrer" style={{ color: '#60a5fa' }}>agent.tinyfish.ai</a> {t('for higher limits.')}
                                </div>
                                <a
                                    href="https://agent.tinyfish.ai/api-keys"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="api-key-link"
                                    style={{ marginTop: '8px', display: 'inline-block', fontSize: 'calc(12px * var(--font-scale))', color: '#60a5fa' }}
                                >
                                    {t('Get free API key at')} agent.tinyfish.ai →
                                </a>
                            </div>
                        )}

                        {/* Inline API Key Input for SpecStream */}
                        {selectedSearchProvider === 'specstream' && provider.id === 'specstream' && (
                            <div className="inline-api-key-section">
                                <div className="api-key-input-row">
                                    <input
                                        type="password"
                                        aria-label={t('SpecStream API key')}
                                        placeholder={settings?.specstream_api_key_set ? '••••••••••••••••' : t('Enter SpecStream API key')}
                                        value={specstreamApiKey}
                                        onChange={e => {
                                            setSpecstreamApiKey(e.target.value);
                                            if (setSpecstreamTestResult) setSpecstreamTestResult(null);
                                        }}
                                        className={settings?.specstream_api_key_set && !specstreamApiKey ? 'key-configured' : ''}
                                    />
                                    <button
                                        type="button"
                                        className="test-button"
                                        onClick={handleTestSpecstream}
                                        disabled={isTestingSpecstream || (!specstreamApiKey && !settings?.specstream_api_key_set)}
                                    >
                                        {isTestingSpecstream ? t('Testing...') : (settings?.specstream_api_key_set && !specstreamApiKey ? t('Retest') : t('Test'))}
                                    </button>
                                </div>
                                {settings?.specstream_api_key_set && !specstreamApiKey && (
                                    <div className="key-status set key-status-row">
                                        <span>✓ {t('API key configured')}</span>
                                        <button
                                            type="button"
                                            className="test-button danger"
                                            onClick={() => onDisconnectSearchKey?.('specstream')}
                                        >
                                            {t('Disconnect')}
                                        </button>
                                    </div>
                                )}
                                {specstreamTestResult && (
                                    <div className={`test-result ${specstreamTestResult.success ? 'success' : 'error'}`}>
                                        {specstreamTestResult.success ? '✓' : '✗'} {t(specstreamTestResult.message)}
                                    </div>
                                )}
                                <a
                                    href="https://specstream.ai"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="api-key-link"
                                    style={{ marginTop: '8px', display: 'inline-block', fontSize: 'calc(12px * var(--font-scale))', color: '#60a5fa' }}
                                >
                                    {t('Get API key at')} specstream.ai →
                                </a>
                            </div>
                        )}

                        {/* Inline API Key Input for SearchApi */}
                        {selectedSearchProvider === 'searchapi' && provider.id === 'searchapi' && (
                            <div className="inline-api-key-section">
                                <div className="api-key-input-row">
                                    <input
                                        type="password"
                                        aria-label={t('SearchApi API key')}
                                        placeholder={settings?.searchapi_api_key_set ? '••••••••••••••••' : t('Enter SearchApi API key')}
                                        value={searchapiApiKey}
                                        onChange={e => {
                                            setSearchapiApiKey(e.target.value.trim());
                                            if (setSearchapiTestResult) setSearchapiTestResult(null);
                                        }}
                                        className={settings?.searchapi_api_key_set && !searchapiApiKey ? 'key-configured' : ''}
                                    />
                                    <button
                                        type="button"
                                        className="test-button"
                                        onClick={handleTestSearchapi}
                                        disabled={isTestingSearchapi || (!searchapiApiKey && !settings?.searchapi_api_key_set)}
                                    >
                                        {isTestingSearchapi ? t('Testing...') : (settings?.searchapi_api_key_set && !searchapiApiKey ? t('Retest') : t('Test'))}
                                    </button>
                                </div>
                                {settings?.searchapi_api_key_set && !searchapiApiKey && (
                                    <div className="key-status set key-status-row">
                                        <span>✓ {t('API key configured')}</span>
                                        <button
                                            type="button"
                                            className="test-button danger"
                                            onClick={() => onDisconnectSearchKey?.('searchapi')}
                                        >
                                            {t('Disconnect')}
                                        </button>
                                    </div>
                                )}
                                {searchapiTestResult && (
                                    <div className={`test-result ${searchapiTestResult.success ? 'success' : 'error'}`}>
                                        {searchapiTestResult.success ? '✓' : '✗'} {t(searchapiTestResult.message)}
                                    </div>
                                )}
                                <a
                                    href="https://www.searchapi.io"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="api-key-link"
                                    style={{ marginTop: '8px', display: 'inline-block', fontSize: 'calc(12px * var(--font-scale))', color: '#60a5fa' }}
                                >
                                    {t('Get API key at')} searchapi.io →
                                </a>
                            </div>
                        )}
                    </div>
                ))}
            </div>

            {!['supersearch', 'supersearch_public'].includes(selectedSearchProvider) && <div className="full-content-section">
                <label>{t('Full Article Fetch')}</label>
                <p className="setting-description">
                    {t('Fetch article text for the top search results.')}
                    <strong> {t('Set to 0 to disable.')}</strong>
                </p>
                <div className="full-content-input-row">
                    <input
                        type="range"
                        min="0"
                        max="5"
                        value={fullContentResults}
                        onChange={e => setFullContentResults(parseInt(e.target.value, 10))}
                        className="full-content-slider"
                    />
                    <span className="full-content-value">{t('{count} results', { count: fullContentResults })}</span>
                </div>
            </div>}

            {/* DuckDuckGo-specific optimization settings */}
            {selectedSearchProvider === 'duckduckgo' && (
                <div className="ddg-optimization-section" style={{ marginTop: '24px', paddingTop: '20px', borderTop: '1px solid rgba(255, 255, 255, 0.1)' }}>
                    <label>{t('DuckDuckGo Optimization')}</label>
                    <p className="setting-description">
                        {t('DuckDuckGo includes built-in intelligent query processing that automatically:')}
                    </p>
                    <ul className="feature-list" style={{ margin: '8px 0 12px 20px', fontSize: 'calc(12px * var(--font-scale))', color: 'var(--text-secondary)', lineHeight: '1.6' }}>
                        <li>{t('Removes conversational fluff from your prompts')}</li>
                        <li>{t('Detects query intent (news, factual, comparison)')}</li>
                        <li>{t('Adds temporal context for current events')}</li>
                        <li>{t('Reranks results by relevance')}</li>
                    </ul>

                    {/* Result Count Slider */}
                    <div className="result-count-section" style={{ marginTop: '16px' }}>
                        <div className="setting-row">
                            <span className="setting-label">{t('Search Result Count')}</span>
                            <span className="setting-value">{t('{count} results', { count: searchResultCount })}</span>
                        </div>
                        <input
                            type="range"
                            min="5"
                            max="15"
                            value={searchResultCount}
                            onChange={e => setSearchResultCount(parseInt(e.target.value, 10))}
                            className="full-content-slider"
                        />
                        <p className="setting-hint">{t('More results = better coverage but slower. Default: 8')}</p>
                    </div>

                    {/* Hybrid Mode Toggle */}
                    <div className="hybrid-mode-section" style={{ marginTop: '16px' }}>
                        <label className="toggle-wrapper">
                            <input
                                type="checkbox"
                                checked={searchHybridMode}
                                onChange={e => setSearchHybridMode(e.target.checked)}
                            />
                            <span className="toggle-label">{t('Hybrid Search (Web + News)')}</span>
                        </label>
                        <p className="setting-hint" style={{ marginTop: '4px', marginLeft: '28px' }}>
                            {t('Combines general web results with recent news for better coverage of current events.')}
                        </p>
                    </div>
                </div>
            )}

            {/* Search Query Processing */}
            <div className="keyword-extraction-section" style={{ marginTop: '24px', paddingTop: '20px', borderTop: '1px solid rgba(255, 255, 255, 0.1)' }}>
                <label>{t('Search Query Processing')}</label>
                <p className="setting-description">
                    {t('Choose how your prompt is sent to the search engine.')}
                    {selectedSearchProvider === 'duckduckgo' && (
                        <span style={{ display: 'block', marginTop: '4px', color: 'var(--text-tertiary)', fontSize: 'calc(12px * var(--font-scale))' }}>
                            {t('ℹ️ DuckDuckGo uses built-in query optimization. Direct mode is recommended.')}
                        </span>
                    )}
                </p>

                <div className="provider-options">
                    <div className={`provider-option-container ${searchKeywordExtraction === 'direct' ? 'selected' : ''}`}>
                        <label className="provider-option">
                            <input
                                type="radio"
                                name="keyword_extraction"
                                value="direct"
                                checked={searchKeywordExtraction === 'direct'}
                                onChange={() => setSearchKeywordExtraction('direct')}
                            />
                            <div className="provider-info">
                                <span className="provider-name">{t('Direct (Recommended)')}</span>
                                <span className="provider-description">
                                    {t('Send your exact query to the search engine. Best for most providers.')}
                                </span>
                            </div>
                        </label>
                    </div>

                    <div className={`provider-option-container ${searchKeywordExtraction === 'yake' ? 'selected' : ''}`}>
                        <label className="provider-option">
                            <input
                                type="radio"
                                name="keyword_extraction"
                                value="yake"
                                checked={searchKeywordExtraction === 'yake'}
                                onChange={() => setSearchKeywordExtraction('yake')}
                            />
                            <div className="provider-info">
                                <span className="provider-name">{t('Smart Keywords (YAKE)')}</span>
                                <span className="provider-description">
                                    {t('Extract key terms from your prompt before searching. Useful if you paste very long prompts that confuse the search engine.')}
                                </span>
                            </div>
                        </label>
                    </div>

                    <div className={`provider-option-container ${searchKeywordExtraction === 'llm' ? 'selected' : ''}`}>
                        <label className="provider-option">
                            <input
                                type="radio"
                                name="keyword_extraction"
                                value="llm"
                                checked={searchKeywordExtraction === 'llm'}
                                onChange={() => setSearchKeywordExtraction('llm')}
                            />
                            <div className="provider-info">
                                <span className="provider-name">{t('LLM Reformulation')}</span>
                                <span className="provider-description">
                                    {t('Use the Chairman model to rephrase your query into an optimal search term. Slower but can improve results for complex questions.')}
                                </span>
                            </div>
                        </label>
                    </div>
                </div>
            </div>
        </section>
    );
}
