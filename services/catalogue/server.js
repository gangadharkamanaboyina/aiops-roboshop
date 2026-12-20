const instana = require('@instana/collector');
// init tracing
// MUST be done before loading anything else!
instana({
    tracing: {
        enabled: true
    }
});

const { MongoClient, ObjectId } = require('mongodb');
const bodyParser = require('body-parser');
const express = require('express');
const pino = require('pino');
const expPino = require('express-pino-logger');

const logger = pino({
    level: 'info',
    prettyPrint: false,
    useLevelLabels: true
});
const expLogger = expPino({
    logger: logger
});

// MongoDB
let db;
let collection;
let mongoConnected = false;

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
    var stat = {
        app: 'OK',
        mongo: mongoConnected
    };
    res.json(stat);
});

// all products
app.get('/products', (req, res) => {
    if (mongoConnected) {
        collection.find({}).toArray().then((products) => {
            res.json(products);
        }).catch((e) => {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        });
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// product by SKU
app.get('/product/:sku', (req, res) => {
    if (mongoConnected) {
        // optionally slow this down
        const delay = process.env.GO_SLOW || 0;
        setTimeout(() => {
            collection.findOne({ sku: req.params.sku }).then((product) => {
                req.log.info('product', product);
                if (product) {
                    res.json(product);
                } else {
                    res.status(404).send('SKU not found');
                }
            }).catch((e) => {
                req.log.error('ERROR', e);
                res.status(500).send(e);
            });
        }, delay);
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// products in a category
app.get('/products/:cat', (req, res) => {
    if (mongoConnected) {
        collection.find({ categories: req.params.cat }).sort({ name: 1 }).toArray().then((products) => {
            if (products) {
                res.json(products);
            } else {
                res.status(404).send('No products for ' + req.params.cat);
            }
        }).catch((e) => {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        });
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// all categories
app.get('/categories', (req, res) => {
    if (mongoConnected) {
        collection.distinct('categories').then((categories) => {
            res.json(categories);
        }).catch((e) => {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        });
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// search name and description
app.get('/search/:text', (req, res) => {
    if (mongoConnected) {
        collection.find({ '$text': { '$search': req.params.text } }).toArray().then((hits) => {
            res.json(hits);
        }).catch((e) => {
            req.log.error('ERROR', e);
            res.status(500).send(e);
        });
    } else {
        req.log.error('database not available');
        res.status(500).send('database not available');
    }
});

// set up Mongo
async function mongoConnect() {
    try {
        const mongoURL = process.env.MONGO_URL || 'mongodb://mongodb:27017/catalogue';
        const client = await MongoClient.connect(mongoURL, { useNewUrlParser: true, useUnifiedTopology: true });
        db = client.db('catalogue');
        collection = db.collection('products');
        mongoConnected = true;
        logger.info('MongoDB connected');
    } catch (error) {
        mongoConnected = false;
        logger.error('ERROR', error);
        setTimeout(mongoLoop, 2000);
    }
}

// mongodb connection retry loop
function mongoLoop() {
    mongoConnect().catch((e) => {
        logger.error('ERROR', e);
        setTimeout(mongoLoop, 2000);
    });
}

mongoLoop();

// fire it up!
const port = process.env.CATALOGUE_SERVER_PORT || '8080';
app.listen(port, () => {
    logger.info('Started on port', port);
});
