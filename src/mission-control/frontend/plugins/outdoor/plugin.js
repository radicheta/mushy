/**
 * OutdoorPlugin -- OpenMCT telemetry plugin for the farm's weather station.
 *
 * Same data path as LogYardPlugin: history from the bridge (GET
 * <historyUrl>/<topic>?start&end), live values from its WebSocket broadcast
 * ({"ws.<name>": value, "timestamp": ms}).
 *
 * Usage: openmct.install(OutdoorPlugin({ bridgeUrl: 'ws://host:8081', historyUrl: 'http://host:8081/history' }))
 */
(function () {
    'use strict';

    var ROOT_ID = { namespace: 'outdoor', key: 'root' };

    var STALE_AFTER_SEC = 300; // the display sends about once a minute

    // key is the bridge topic (OUTDOOR_DB_TOPICS in bridge/src/outdoor.js).
    var TOPICS = [
        { key: 'ws.temperature',        name: 'Temperature',          unit: '°C' },
        { key: 'ws.humidity',           name: 'Humidity',             unit: '%', min: 0, max: 100 },
        { key: 'ws.rain_rate',          name: 'Rain rate',            unit: 'mm/h' },
        { key: 'ws.rain_day',           name: 'Rain today',           unit: 'mm' },
        { key: 'ws.rain_total',         name: 'Rain total',           unit: 'mm' },
        { key: 'ws.wind',               name: 'Wind',                 unit: 'km/h' },
        { key: 'ws.gust',               name: 'Gust',                 unit: 'km/h' },
        { key: 'ws.wind_dir',           name: 'Wind direction',       unit: '°', min: 0, max: 360 },
        { key: 'ws.pressure_rel',       name: 'Pressure (relative)',  unit: 'hPa' },
        { key: 'ws.pressure_abs',       name: 'Pressure (absolute)',  unit: 'hPa' },
        { key: 'ws.indoor_temperature', name: 'Temperature at the display', unit: '°C' },
        { key: 'ws.indoor_humidity',    name: 'Humidity at the display',    unit: '%', min: 0, max: 100 },
        { key: 'ws.battery',            name: 'Outdoor battery flag', unit: '' },
        { key: 'ws.age_sec',            name: 'Reading age',          unit: 's' }
    ].map(function (t) {
        t.identifier = { namespace: 'outdoor', key: t.key };
        return t;
    });

    // Series are listed up front: Open MCT adds missing ones by mutating the
    // plot, which throws for a read-only object and leaves the plot blank.
    var OVERVIEW_IDS = ['ws.temperature', 'ws.humidity']
        .map(function (name) { return { namespace: 'outdoor', key: name }; });
    var OVERVIEW = {
        identifier: { namespace: 'outdoor', key: 'ws.overview' },
        name: 'Outdoor temperature and humidity',
        type: 'telemetry.plot.overlay',
        composition: OVERVIEW_IDS,
        configuration: { series: OVERVIEW_IDS.map(function (id) { return { identifier: id }; }) }
    };

    function findTopic(key) {
        return TOPICS.find(function (t) { return t.key === key; });
    }

    function OutdoorPlugin(options) {
        var bridgeUrl = (options && options.bridgeUrl) || 'ws://localhost:8081';
        var historyUrl = (options && options.historyUrl) || 'http://localhost:8081/history';

        return function install(openmct) {

            openmct.types.addType('outdoor.topic', {
                name: 'Outdoor Telemetry',
                description: 'Weather station telemetry',
                cssClass: 'icon-telemetry',
                creatable: false
            });

            openmct.objects.addProvider('outdoor', {
                get: function (identifier) {
                    if (identifier.key === 'root') {
                        return Promise.resolve({
                            identifier: ROOT_ID,
                            name: 'Outdoor',
                            type: 'folder',
                            location: 'ROOT',
                            composition: [OVERVIEW.identifier].concat(
                                TOPICS.map(function (t) { return t.identifier; }))
                        });
                    }
                    if (identifier.key === OVERVIEW.identifier.key) {
                        return Promise.resolve(Object.assign({}, OVERVIEW, {
                            location: openmct.objects.makeKeyString(ROOT_ID)
                        }));
                    }
                    var topic = findTopic(identifier.key);
                    if (!topic) return Promise.resolve(null);
                    var range = {
                        key: 'value',
                        name: topic.name,
                        unit: topic.unit,
                        hints: { range: 1 }
                    };
                    if (topic.min !== undefined) range.min = topic.min;
                    if (topic.max !== undefined) range.max = topic.max;
                    return Promise.resolve({
                        identifier: topic.identifier,
                        name: topic.name,
                        type: 'outdoor.topic',
                        location: openmct.objects.makeKeyString(ROOT_ID),
                        telemetry: {
                            values: [
                                range,
                                { key: 'utc', name: 'Timestamp (UTC)', format: 'utc', hints: { domain: 2 } },
                                { key: 'uyt', source: 'utc', name: 'Timestamp (UYT)', format: 'uyt', hints: { domain: 1 } }
                            ]
                        }
                    });
                }
            });

            openmct.objects.addRoot(ROOT_ID);

            // ── Own WebSocket (bridge broadcasts to every client) ────────────
            var ws = null;
            var subs = {}; // topic key -> Set<callback>

            function hasActive() {
                return Object.keys(subs).some(function (k) { return subs[k].size > 0; });
            }

            function connect() {
                ws = new WebSocket(bridgeUrl);

                ws.onmessage = function (event) {
                    var data;
                    try { data = JSON.parse(event.data); } catch (e) { return; }
                    if (!data || typeof data !== 'object') return;
                    Object.keys(subs).forEach(function (key) {
                        if (data[key] === undefined) return;
                        var datum = { value: data[key], utc: data.timestamp };
                        subs[key].forEach(function (cb) {
                            try { cb(datum); } catch (e) { /* per-handler errors must not stop others */ }
                        });
                    });
                };

                ws.onclose = function () {
                    ws = null;
                    if (hasActive()) setTimeout(connect, 3000);
                };
            }

            openmct.telemetry.addProvider({
                supportsRequest: function (d) { return d.type === 'outdoor.topic'; },
                supportsSubscribe: function (d) { return d.type === 'outdoor.topic'; },
                request: function (domainObject, opts) {
                    var topic = findTopic(domainObject.identifier.key);
                    if (!topic) return Promise.resolve([]);
                    var url = historyUrl + '/' + encodeURIComponent(topic.key)
                        + '?start=' + opts.start + '&end=' + opts.end;
                    return fetch(url)
                        .then(function (resp) { return resp.ok ? resp.json() : []; })
                        .catch(function () { return []; });
                },
                subscribe: function (domainObject, callback) {
                    var topic = findTopic(domainObject.identifier.key);
                    if (!topic) return function () {};
                    if (!subs[topic.key]) subs[topic.key] = new Set();
                    subs[topic.key].add(callback);
                    if (!ws) connect();
                    return function unsubscribe() {
                        subs[topic.key].delete(callback);
                    };
                }
            });

            // Marks the reading age red once the station has gone quiet.
            openmct.telemetry.addProvider({
                supportsLimits: function (d) { return d.type === 'outdoor.topic' && d.identifier.key === 'ws.age_sec'; },
                getLimitEvaluator: function () {
                    return {
                        evaluate: function (datum) {
                            if (datum.value <= STALE_AFTER_SEC) return undefined;
                            return { cssClass: 'is-limit--upr is-limit--red', name: 'No recent reading', low: STALE_AFTER_SEC, high: Infinity };
                        }
                    };
                }
            });
        };
    }

    window.OutdoorPlugin = OutdoorPlugin;
})();
