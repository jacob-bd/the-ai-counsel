import test from 'node:test';
import assert from 'node:assert/strict';

test('Council, debate and Advisor streams carry the source IDs shown in the public picker', async (t) => {
  globalThis.window = { __AI_COUNSEL_CONFIG__: { apiUrl: 'http://test' } };
  t.after(() => { delete globalThis.window; });
  const { api, buildAvailableSearchProviders } = await import('./api.js');
  const providers = buildAvailableSearchProviders({
    supersearch_available: true,
    supersearch_sources: ['hn', 'github'],
    supersearch_source_names: { hn: 'Hacker News', github: 'GitHub' },
  });
  const selected = providers.find(p => p.name === 'SuperSearch (Hacker News, GitHub)');
  const papers = providers.find(p => p.id === 'supersearch');
  const requests = [];
  t.mock.method(globalThis, 'fetch', async (url, { body }) => {
    requests.push(JSON.parse(body));
    return new Response('');
  });
  for (const send of [api.sendMessageStream, api.streamDebateMessage, api.sendDebateStream]) {
    await send('test', { searchProvider: selected.id, expectedSupersearchSources: selected.sources });
    assert.deepEqual(requests.at(-1).expected_supersearch_sources, ['hn', 'github']);
    await send('test', { searchProvider: papers.id, expectedSupersearchSources: papers.sources });
    assert.equal(Object.hasOwn(requests.at(-1), 'expected_supersearch_sources'), false);
  }
});
