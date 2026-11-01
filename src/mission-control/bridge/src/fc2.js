// FC-2 (outdoor log-yard sprinklers) telemetry: subscribe, store, broadcast live.
// Live broadcast keys are the full fc2.* names, never bare FC-1 field names
// (the FC-1 plugin maps bare `temperature`/`humidity` onto FC-1 sensors).
const F = 'std_msgs/msg/Float32';
const FC2_TOPICS = [
    { ros: '/fc2/valve', type: 'std_msgs/msg/Bool', db: 'fc2.valve', latched: true },
    { ros: '/fc2/duty_pct_1h', type: F, db: 'fc2.duty_pct_1h' },
    { ros: '/fc2/bursts_per_hour', type: F, db: 'fc2.bursts_per_hour' },
    { ros: '/fc2/mode', type: 'std_msgs/msg/Int32', db: 'fc2.mode' },
    { ros: '/fc2/weather/temperature', type: F, db: 'fc2.temperature' },
    { ros: '/fc2/weather/humidity', type: F, db: 'fc2.humidity' },
    { ros: '/fc2/weather/wind', type: F, db: 'fc2.wind' },
    { ros: '/fc2/weather/precipitation', type: F, db: 'fc2.precipitation' },
    { ros: '/fc2/weather/et0', type: F, db: 'fc2.et0' },
    { ros: '/fc2/weather/age_sec', type: F, db: 'fc2.weather_age_sec' },
    // One JSON record per finished button run; stored whole in fc2_manual_runs,
    // and its length as fc2.manual_sec so charts can plot it beside duty.
    { ros: '/fc2/manual_run', type: 'std_msgs/msg/String', db: 'fc2.manual_sec', manualRun: true },
];
const FC2_DB_TOPICS = FC2_TOPICS.map(t => t.db);

function parseManualRun(text) {
    try {
        const rec = JSON.parse(text);
        return rec && Number.isFinite(rec.duration_sec) ? rec : null;
    } catch (e) {
        return null;
    }
}

function subscribeFc2(node, { insertTelemetry, insertManualRun, broadcast, transientLocalQos, now = Date.now }) {
    for (const t of FC2_TOPICS) {
        const handler = async (msg) => {
            let value = t.type === 'std_msgs/msg/Bool' ? (msg.data ? 1 : 0) : msg.data;
            const ts = now();
            if (t.manualRun) {
                const rec = parseManualRun(msg.data);
                if (!rec) {
                    console.warn('[fc2] dropped malformed manual run:', msg.data);
                    return;
                }
                value = rec.duration_sec;
                try {
                    await insertManualRun(rec, ts);
                } catch (e) {
                    console.warn('[bridge] fc2_manual_runs insert failed:', e.message);
                }
            }
            try {
                await insertTelemetry(t.db, value, ts, ts * 1e6);
            } catch (e) {
                console.warn(`[bridge] ${t.db} insert failed:`, e.message);
            }
            broadcast({ [t.db]: value, timestamp: ts });
        };
        try {
            if (t.latched) node.createSubscription(t.type, t.ros, { qos: transientLocalQos }, handler);
            else node.createSubscription(t.type, t.ros, handler);
        } catch (e) {
            console.warn(`[fc2] subscribe failed for ${t.ros}: ${e.message}`);
        }
    }
}

async function migrateFc2Schema(pool) {
    await pool.query(`
        CREATE TABLE IF NOT EXISTS fc2_manual_runs (
            started_at             TIMESTAMPTZ      NOT NULL,
            ended_at               TIMESTAMPTZ      NOT NULL,
            duration_sec           DOUBLE PRECISION NOT NULL,
            presses                INTEGER          NOT NULL,
            ended_by               TEXT             NOT NULL,
            joined_scheduled_burst BOOLEAN          NOT NULL,
            mode                   TEXT,
            bursts_per_hour        DOUBLE PRECISION,
            since_last_burst_sec   DOUBLE PRECISION
        )
    `);
}

// The Pi has no RTC, so times come from the bridge clock at receipt:
// ended_at = now, started_at = now - duration.
async function insertManualRun(pool, rec, tsMs) {
    const end = tsMs / 1000;
    await pool.query(
        `INSERT INTO fc2_manual_runs (started_at, ended_at, duration_sec, presses, ended_by,
            joined_scheduled_burst, mode, bursts_per_hour, since_last_burst_sec)
         VALUES (to_timestamp($1), to_timestamp($2), $3, $4, $5, $6, $7, $8, $9)`,
        [end - rec.duration_sec, end, rec.duration_sec, rec.presses, rec.ended_by,
            rec.joined_scheduled_burst, rec.mode ?? null, rec.bursts_per_hour ?? null,
            rec.since_last_burst_sec ?? null]);
}

module.exports = { FC2_TOPICS, FC2_DB_TOPICS, subscribeFc2, migrateFc2Schema, insertManualRun };
