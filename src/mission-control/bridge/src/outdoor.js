// The farm's own weather station (WS-1965, src/outdoor/ws-core): subscribe,
// store, broadcast live. Kept apart from the Open-Meteo rows in the `weather`
// table, which the chamber fits read (BONE-55).
const { subscribeTopics } = require('./fc2');

const OUTDOOR_TOPICS = [
    'temperature', 'humidity', 'wind', 'gust', 'wind_dir', 'pressure_rel', 'pressure_abs',
    'rain_rate', 'rain_day', 'rain_total', 'indoor_temperature', 'indoor_humidity',
    'battery', 'age_sec',
].map(name => ({ ros: `/ws/${name}`, type: 'std_msgs/msg/Float32', db: `ws.${name}` }));
const OUTDOOR_DB_TOPICS = OUTDOOR_TOPICS.map(t => t.db);

function subscribeOutdoor(node, deps) {
    subscribeTopics(node, OUTDOOR_TOPICS, 'outdoor', deps);
}

module.exports = { OUTDOOR_TOPICS, OUTDOOR_DB_TOPICS, subscribeOutdoor };
