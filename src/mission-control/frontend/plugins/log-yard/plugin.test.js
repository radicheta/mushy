// Run: node --test src/mission-control/frontend/plugins/log-yard/plugin.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Open MCT adds any series missing from the configuration by mutating the plot,
// which throws for objects from this read-only provider and leaves it blank.
test('overview plot lists every series up front', async () => {
    let objects;
    const ctx = { window: {} };
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, 'plugin.js'), 'utf8'), ctx);
    ctx.window.LogYardPlugin()({
        types: { addType: () => {} },
        objects: { addProvider: (ns, p) => { objects = p; }, addRoot: () => {}, makeKeyString: (id) => id.key },
        telemetry: { addProvider: () => {} }
    });
    const plot = await objects.get({ namespace: 'log-yard', key: 'fc2.overview' });
    assert.ok(plot.composition.length > 0);
    assert.deepEqual(plot.configuration.series.map((s) => s.identifier.key), plot.composition.map((id) => id.key));
});
