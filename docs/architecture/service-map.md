# Roboshop Service & Dependency Map

Verified from `roboshop-docs` and the copied source code in `services/`.

| Service | Runtime / Base | Port | Upstream / Data Dependencies | Notes |
| :--- | :--- | ---: | :--- | :--- |
| `frontend` | Nginx + static HTML/JS | 80 | `catalogue`, `user`, `cart`, `shipping`, `payment` | Reverse proxies `/api/<service>/` |
| `catalogue` | Node.js 20 (`server.js`) | 8080 | `mongodb` (`catalogue` DB) | Product catalog API |
| `user` | Node.js 20 (`server.js`) | 8080 | `mongodb` (`users` DB), `redis` | Auth, registration, session tracking |
| `cart` | Node.js 20 (`server.js`) | 8080 | `redis`, `catalogue` | Shopping cart management |
| `shipping` | Java 17 / Spring Boot | 8080 | `cart`, `mysql` (`cities` DB) | Distance & shipping calculation |
| `payment` | Python 3.9 / uWSGI | 8080 | `cart`, `user`, `rabbitmq` | Checkout & order publishing |
| `dispatch` | Go (AMQP consumer) | — | `rabbitmq` | **Not yet copied** — fetch `dispatch-v3.zip` per `roboshop-docs/11-dispatch.MD` |
| `mongodb` | MongoDB 7.0 | 27017 | Persistent volume `/data/db` | Seeded with `master-data.js` |
| `redis` | Redis 7 | 6379 | Persistent volume `/data` | Anonymous ID & cart cache |
| `mysql` | MySQL 8.0 | 3306 | Persistent volume `/var/lib/mysql` | `cities` DB; `app-user.sql` creates `shipping` user |
| `rabbitmq` | RabbitMQ 3.13 | 5672 | Persistent volume `/var/lib/rabbitmq` | Order dispatch queue |
| `aiops` | Python 3.9+ / FastAPI | 8090 | `prometheus` (optional live scrape) | Anomaly detection, correlation, RCA |

## Key Known Caveat

`services/mysql/db/app-user.sql` and `services/shipping/src/main/java/com/instana/robotshop/shipping/JpaConfig.java` currently expect database `cities` and user `shipping` with matching password. Refactoring `JpaConfig.java` to read `DB_USER` / `DB_PASSWORD` from environment variables is recommended before any production deployment.
