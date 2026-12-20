const instana = require('@instana/collector');
// init tracing
// MUST be done before loading anything else!
instana({
    tracing: {
        enabled: true
    }
});

const crypto = require('crypto');
const { MongoClient, ObjectId } = require('mongodb');
const { createClient } = require('redis');
const bodyParser = require('body-parser');
const express = require('express');
const pino = require('pino');
const expPino = require('express-pino-logger');

function hashPassword(password) {
    const salt = crypto.randomBytes(16).toString('hex');
    const derived = crypto.scryptSync(password, salt, 64).toString('hex');
    return `scrypt$${salt}$${derived}`;
}

function verifyPassword(password, stored) {
    if (typeof stored !== 'string') {
        return false;
    }
    if (stored.startsWith('scrypt$')) {
        const parts = stored.split('$');
        if (parts.length !== 3) {
            return false;
        }
        const expected = Buffer.from(parts[2], 'hex');
        const actual = crypto.scryptSync(password, parts[1], expected.length);
        return expected.length === actual.length && crypto.timingSafeEqual(expected, actual);
    }
    return false;
}

// MongoDB
let db;
let usersCollection;
let ordersCollection;
let mongoConnected = false;

const logger = pino({
    level: 'info',
    prettyPrint: false,
    useLevelLabels: true
});
const expLogger = expPino({
    logger: logger
});

const app = express();

app.use(expLogger);

app.use((req, res, next) => {
    res.set('Timing-Allow-Origin', '*');
    res.set('Access-Control-Allow-Origin', '*');
    next();
});

app.use((req, res, next) => {
    let dcs = [
        "asia-northeast2",
        "asia-south1",
        "europe-west3",
        "us-east1",
        "us-west1"
    ];
    let span = instana.currentSpan();
    span.annotate('custom.sdk.tags.datacenter', dcs[Math.floor(Math.random() * dcs.length)]);

    next();
});

app.use(bodyParser.urlencoded({ extended: true }));
app.use(bodyParser.json());

// Lightweight zero-dependency Prometheus metrics
const latencyBuckets = [0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0];
const httpReqCounts = Object.create(null);
const durationBuckets = latencyBuckets.map(() => 0);
let durationCount = 0;
let durationSum = 0;

app.use((req, res, next) => {
    if (req.path === '/metrics') {
        return next();
    }
    const start = process.hrtime.bigint();
    res.on('finish', () => {
        const seconds = Number(process.hrtime.bigint() - start) / 1e9;
        const routePath = (req.route && req.route.path) ? req.route.path : req.path;
        const key = `${req.method}|${routePath}|${res.statusCode}`;
        httpReqCounts[key] = (httpReqCounts[key] || 0) + 1;
        durationCount += 1;
        durationSum += seconds;
        latencyBuckets.forEach((b, i) => {
            if (seconds <= b) {
                durationBuckets[i] += 1;
            }
        });
    });
    next();
});

app.get('/metrics', (req, res) => {
    const lines = [
        '# HELP process_resident_memory_bytes Resident memory size in bytes.',
        '# TYPE process_resident_memory_bytes gauge',
        `process_resident_memory_bytes ${process.memoryUsage().rss}`,
        '# HELP http_requests_total Total HTTP requests by method, path, and status',
        '# TYPE http_requests_total counter',
    ];
    Object.keys(httpReqCounts).sort().forEach((k) => {
        const [method, path, status] = k.split('|');
        const safePath = String(path).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
        lines.push(`http_requests_total{method="${method}",path="${safePath}",status="${status}"} ${httpReqCounts[k]}`);
    });
    lines.push('# HELP http_request_duration_seconds HTTP request latency in seconds');
    lines.push('# TYPE http_request_duration_seconds histogram');
    latencyBuckets.forEach((b, i) => {
        lines.push(`http_request_duration_seconds_bucket{le="${b}"} ${durationBuckets[i]}`);
    });
    lines.push(`http_request_duration_seconds_bucket{le="+Inf"} ${durationCount}`);
    lines.push(`http_request_duration_seconds_sum ${durationSum.toFixed(6)}`);
    lines.push(`http_request_duration_seconds_count ${durationCount}`);
    res.set('Content-Type', 'text/plain; version=0.0.4');
    res.send(lines.join('\n') + '\n');
});

app.get('/health', (req, res) => {
    const stat = {
        app: 'OK',
        mongo: mongoConnected
    };
    res.json(stat);
});

// use REDIS INCR to track anonymous users
app.get('/uniqueid', async (req, res) => {
    try {
        const r = await redisClient.incr('anonymous-counter');
        res.json({
            uuid: 'anonymous-' + r
        });
    } catch (err) {
        req.log.error('ERROR', err);
        res.status(500).send(err);
    }
});

// check user exists
app.get('/check/:id', async (req, res) => {
    if (mongoConnected) {
        try {
            const user = await usersCollection.findOne({ name: req.params.id });
            if (user) {
                res.send('OK');
            } else {
                res.status(404).send('user not found');
            }
        } catch (e) {
            req.log.error(e);
            res.status(500).send(e);
        }
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// return all users for debugging only (disabled by default)
app.get('/users', async (req, res) => {
    if (process.env.ENABLE_DEBUG_ENDPOINTS !== 'true') {
        return res.status(403).send('debug endpoint disabled');
    }
    if (mongoConnected) {
        try {
            const users = await usersCollection.find({}, { projection: { password: 0 } }).toArray();
            res.json(users);
        } catch (e) {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        }
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

app.post('/login', async (req, res) => {
    req.log.info('login', { name: req.body.name });
    if (req.body.name === undefined || req.body.password === undefined) {
        req.log.warn('credentails not complete');
        res.status(400).send('name or passowrd not supplied');
    } else if (mongoConnected) {
        try {
            const user = await usersCollection.findOne({
                name: req.body.name,
            });
            if (user) {
                if (verifyPassword(req.body.password, user.password)) {
                    const safeUser = Object.assign({}, user);
                    delete safeUser.password;
                    res.json(safeUser);
                } else {
                    res.status(404).send('incorrect password');
                }
            } else {
                res.status(404).send('name not found');
            }
        } catch (e) {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        }
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// TODO - validate email address format
app.post('/register', async (req, res) => {
    req.log.info('register', { name: req.body.name, email: req.body.email });
    if (req.body.name === undefined || req.body.password === undefined || req.body.email === undefined) {
        req.log.warn('insufficient data');
        res.status(400).send('insufficient data');
    } else if (mongoConnected) {
        try {
            const user = await usersCollection.findOne({ name: req.body.name });
            if (user) {
                req.log.warn('user already exists');
                res.status(400).send('name already exists');
            } else {
                const r = await usersCollection.insertOne({
                    name: req.body.name,
                    password: hashPassword(req.body.password),
                    email: req.body.email
                });
                req.log.info('inserted', r.insertedId);
                res.send('OK');
            }
        } catch (e) {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        }
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

app.post('/order/:id', async (req, res) => {
    req.log.info('order', req.body);
    if (mongoConnected) {
        try {
            const user = await usersCollection.findOne({
                name: req.params.id
            });
            if (user) {
                const history = await ordersCollection.findOne({
                    name: req.params.id
                });
                if (history) {
                    const list = history.history;
                    list.push(req.body);
                    await ordersCollection.updateOne(
                        { name: req.params.id },
                        { $set: { history: list } }
                    );
                    res.send('OK');
                } else {
                    await ordersCollection.insertOne({
                        name: req.params.id,
                        history: [req.body]
                    });
                    res.send('OK');
                }
            } else {
                res.status(404).send('name not found');
            }
        } catch (e) {
            req.log.error(e);
            res.status(500).send(e);
        }
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

app.get('/history/:id', async (req, res) => {
    if (mongoConnected) {
        try {
            const history = await ordersCollection.findOne({
                name: req.params.id
            });
            if (history) {
                res.json(history);
            } else {
                res.status(404).send('history not found');
            }
        } catch (e) {
            req.log.error(e);
            res.status(500).send(e);
        }
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// connect to Redis
const redisClient = createClient({
    url: process.env.REDIS_URL || 'redis://localhost:6379'
});

redisClient.on('error', (e) => {
    logger.error('Redis ERROR', e);
});
redisClient.on('connect', () => {
    logger.info('Redis connected');
});
redisClient.connect();

// set up Mongo
async function mongoConnect() {
    try {
        const mongoURL = process.env.MONGO_URL || 'mongodb://localhost:27017/users';
        const client = await MongoClient.connect(mongoURL, { useNewUrlParser: true, useUnifiedTopology: true });
        db = client.db('users');
        usersCollection = db.collection('users');
        ordersCollection = db.collection('orders');
        mongoConnected = true;
        logger.info('MongoDB connected');
    } catch (error) {
        mongoConnected = false;
        logger.error('ERROR', error);
        setTimeout(mongoLoop, 2000);
    }
}

function mongoLoop() {
    mongoConnect().catch((e) => {
        logger.error('ERROR', e);
        setTimeout(mongoLoop, 2000);
    });
}

mongoLoop();

// fire it up!
const port = process.env.USER_SERVER_PORT || '8080';
app.listen(port, () => {
    logger.info('Started on port', port);
});
