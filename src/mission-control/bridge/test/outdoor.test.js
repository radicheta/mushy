const fs = require('fs');
const path = require('path');
const { OUTDOOR_TOPICS, OUTDOOR_DB_TOPICS, subscribeOutdoor } = require('../src/outdoor');

function fakeNode() { const subs = []; return { subs, createSubscription: (type, topic, cb) => subs.push({ type, topic, cb }) }; }

test('a station reading is stored and broadcast under its full ws.* name', async () => {
  const n = fakeNode(); const ins = jest.fn(); const bc = jest.fn();
  subscribeOutdoor(n, { insertTelemetry: ins, broadcast: bc, now: () => 1000 });
  const s = n.subs.find(x => x.topic === '/ws/temperature');
  expect(s.type).toBe('std_msgs/msg/Float32');
  await s.cb({ data: 20.5 });
  expect(ins).toHaveBeenCalledWith('ws.temperature', 20.5, 1000, 1000 * 1e6);
  expect(bc).toHaveBeenCalledWith({ 'ws.temperature': 20.5, timestamp: 1000 });
});
test('every db topic is ws.-prefixed and unique', () => {
  expect(OUTDOOR_DB_TOPICS.every(t => t.startsWith('ws.'))).toBe(true);
  expect(new Set(OUTDOOR_DB_TOPICS).size).toBe(OUTDOOR_TOPICS.length);
});
// The three lists live in different languages; a name missing from one shows
// up only as a plot with no data.
test('receiver, bridge and Mission Control agree on the topic list', () => {
  const root = path.join(__dirname, '../../../..');
  const py = fs.readFileSync(path.join(root, 'src/outdoor/ws-core/ws_core/reading.py'), 'utf8');
  const published = [...py.matchAll(/^    '\w+': \('(\w+)'/gm)].map(m => `ws.${m[1]}`).concat('ws.age_sec');
  const js = fs.readFileSync(path.join(root, 'src/mission-control/frontend/plugins/outdoor/plugin.js'), 'utf8');
  const shown = [...js.matchAll(/\{ key: '(ws\.\w+)'/g)].map(m => m[1]);
  expect([...OUTDOOR_DB_TOPICS].sort()).toEqual(published.sort());
  expect([...OUTDOOR_DB_TOPICS].sort()).toEqual(shown.sort());
});
test('index.js serves history for ws.* and subscribes to the station', () => {
  const src = fs.readFileSync(path.join(__dirname, '../src/index.js'), 'utf8');
  expect(src).toMatch(/ALLOWED_TOPICS = \[[^\]]*\.\.\.OUTDOOR_DB_TOPICS/);
  expect(src).toMatch(/subscribeOutdoor\(node, \{ insertTelemetry, broadcast \}\)/);
});
