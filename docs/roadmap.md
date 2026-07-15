# Roadmap

## Current Release (v0.2.0)

- ✅ Event Sourcing with immutable event store
- ✅ CQRS with separate read/write paths
- ✅ Replay Engine with version and timestamp queries
- ✅ Snapshot Engine for replay optimization
- ✅ Rollback Engine with preview and execute
- ✅ Diff Engine for state comparison
- ✅ Transactional Outbox Pattern
- ✅ JWT Authentication + RBAC (Admin, Auditor, Viewer)
- ✅ Circuit Breakers for resilience
- ✅ Rate Limiting
- ✅ Prometheus + Grafana observability
- ✅ OpenTelemetry distributed tracing
- ✅ WebSocket real-time dashboard
- ✅ Redis cache layer
- ✅ Comprehensive test suite (416 tests)
- ✅ Docker Compose one-command startup

## Next Release (v0.3.0)

### Multi-Aggregate Support
- [ ] Order events and read models
- [ ] User management with registration
- [ ] Payment event processing
- [ ] Inventory management across products

### Event Schema Evolution
- [ ] Schema registry with versioned event schemas
- [ ] Backward-compatible schema migrations
- [ ] Event upcasting for old event formats
- [ ] Schema validation on publish/consume

### Enhanced Developer Experience
- [ ] GraphQL API (Strawberry or Ariadne)
- [ ] Admin CLI for common operations
- [ ] Web-based event viewer and editor
- [ ] Auto-generated client SDKs

## Future Releases (v0.4.0+)

### Multi-Tenancy
- [ ] Tenant isolation at the database level
- [ ] Tenant-aware RBAC
- [ ] Per-tenant event retention policies
- [ ] Tenant migration tools

### Performance & Scale
- [ ] MongoDB replica set for high availability
- [ ] Kafka partition scaling and rebalancing
- [ ] Read replica support for event store queries
- [ ] Connection pooling optimization
- [ ] gRPC API for inter-service communication

### Infrastructure
- [ ] Kubernetes Helm chart
- [ ] Terraform modules for cloud deployment
- [ ] Multi-region active-passive deployment
- [ ] Blue-green deployment strategy

### EventStoreDB Integration
- [ ] EventStoreDB as an alternative event store backend
- [ ] Subscription-based event processing
- [ ] Projections API

### AI/ML Integration
- [ ] Anomaly detection on event streams
- [ ] Predictive state reconstruction
- [ ] Automated rollback recommendations

### Long-Term Vision

#### Event Mesh
- [ ] Cross-service event routing
- [ ] Event contracts and governance
- [ ] SLA-based delivery guarantees

#### Compliance & Auditing
- [ ] GDPR compliance tools
- [ ] Data retention and purging
- [ ] Immutable audit logs with cryptographic verification
- [ ] Compliance report generation

#### Platform Features
- [ ] Event replay scheduler
- [ ] Batch event import/export
- [ ] Event schema visualization
- [ ] Rate limit management UI
- [ ] User session management
