// Run: node --test src/mission-control/frontend/plugins/outdoor/
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function install() {
    const got = { sockets: [], urls: [], telemetry: [] };
    const ctx = {
        window: {},
        setTimeout: () => {},
        WebSocket: function (url) { this.url = url; got.sockets.push(this); },
        fetch: (url) => { got.urls.push(url); return Promise.resolve({ ok: true, json: () => [{ value: 1, utc: 2 }] }); }
    };
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, 'plugin.js'), 'utf8'), ctx);
    ctx.window.OutdoorPlugin({ bridgeUrl: 'ws://b', historyUrl: 'http://b/history' })({
        types: { addType: () => {} },
        objects: {
            addProvider: (ns, p) => { got.ns = ns; got.objects = p; },
            addRoot: (id) => { got.root = id; },
            makeKeyString: (id) => id.namespace + ':' + id.key
        },
        telemetry: { addProvider: (p) => got.telemetry.push(p) }
    });
    got.provider = (method) => got.telemetry.find((p) => p[method]);
    return got;
}

test('root folder lists objects that all resolve', async () => {
    const m = install();
    const root = await m.objects.get(m.root);
    assert.equal(root.name, 'Outdoor');
    assert.ok(root.composition.length > 5);
    for (const id of root.composition) assert.ok(await m.objects.get(id), id.key);
});

test('history is requested from the bridge by topic', async () => {
    const m = install();
    const obj = await m.objects.get({ namespace: m.ns, key: 'ws.temperature' });
    const rows = await m.provider('request').request(obj, { start: 1, end: 9 });
    assert.equal(m.urls[0], 'http://b/history/ws.temperature?start=1&end=9');
    assert.equal(rows.length, 1);
});

test('live frames reach only the matching subscriber', async () => {
    const m = install();
    const obj = await m.objects.get({ namespace: m.ns, key: 'ws.temperature' });
    const seen = [];
    m.provider('subscribe').subscribe(obj, (d) => seen.push({ ...d }));
    m.sockets[0].onmessage({ data: '{"ws.humidity":50,"timestamp":6}' });
    m.sockets[0].onmessage({ data: '{"ws.temperature":20,"timestamp":7}' });
    assert.deepEqual(seen, [{ value: 20, utc: 7 }]);
});

test('reading age turns red after 5 minutes', async () => {
    const m = install();
    const age = await m.objects.get({ namespace: m.ns, key: 'ws.age_sec' });
    const temp = await m.objects.get({ namespace: m.ns, key: 'ws.temperature' });
    const limits = m.provider('getLimitEvaluator');
    assert.ok(limits.supportsLimits(age));
    assert.ok(!limits.supportsLimits(temp));
    const value = age.telemetry.values[0];
    assert.equal(limits.getLimitEvaluator(age).evaluate({ value: 300 }, value), undefined);
    assert.match(limits.getLimitEvaluator(age).evaluate({ value: 301 }, value).cssClass, /is-limit--red/);
});

// Open MCT adds any series missing from the configuration by mutating the plot,
// which throws for objects from this read-only provider and leaves it blank.
test('overview plot lists every series up front', async () => {
    const m = install();
    const plot = await m.objects.get({ namespace: m.ns, key: 'ws.overview' });
    assert.ok(plot.composition.length > 0);
    assert.deepEqual(plot.configuration.series.map((s) => s.identifier.key), plot.composition.map((id) => id.key));
});
