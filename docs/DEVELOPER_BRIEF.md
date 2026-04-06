# Botwave Developer Brief
## Weakness Assessment & Build Instructions

**Date:** April 2026
**Prepared for:** Botwave Development Team
**Scope:** Critical improvements, security hardening, revenue optimization

---

## 🔴 CRITICAL PRIORITY

### 1. Credential Security (IMMEDIATE)

**Problem Found:**
- API keys scattered across 17+ locations
- Credentials in plain text files on Desktop
- No centralized secret management
- Multiple GitHub tokens (some may be exposed)
- API keys committed in various repos

**Developer Tasks:**

```python
# Build: Centralized Secrets Manager
# File: src/core/secrets_manager.py

class SecretsManager:
    """
    Enterprise-grade secret management
    - Encrypted at rest (AES-256)
    - Key rotation automation
    - Audit logging
    - Environment-specific configs
    """

    def __init__(self, master_key_path: str):
        self.vault_path = Path.home() / ".botwave_vault"
        self.cipher = self._initialize_encryption(master_key_path)

    def get_api_key(self, service: str, rotate_if_needed: bool = True) -> str:
        """Retrieve API key with automatic rotation"""
        pass

    def rotate_key(self, service: str) -> bool:
        """Rotate API key and update all services"""
        pass

    def audit_access(self, service: str, timestamp: datetime) -> None:
        """Log all secret access"""
        pass
```

**Implementation:**
1. Create `~/.botwave_vault/` directory (chmod 700)
2. Use Fernet encryption from `cryptography` library
3. Master password prompt on first run
4. Auto-rotate keys every 90 days
5. Alert when keys are older than 60 days

**Files to Build:**
- `src/core/secrets_manager.py`
- `scripts/rotate_api_keys.py`
- `scripts/audit_credentials.py`

---

### 2. API Key Health Monitor (HIGH)

**Problem Found:**
- "A lot of those APIs don't work"
- No validation of API keys before use
- No fallback when primary API fails
- No monitoring of API rate limits

**Developer Tasks:**

```python
# Build: API Health Monitor
# File: src/core/api_monitor.py

class APIHealthMonitor:
    """
    Monitor all API keys and validate they're working
    """

    SUPPORTED_APIS = [
        'openrouter',
        'gemini',
        'xai',
        'groq',
        'brave',
        'telegram',
        'discord'
    ]

    def validate_all_keys(self) -> Dict[str, bool]:
        """Test all API keys and return status"""
        results = {}
        for api in self.SUPPORTED_APIS:
            results[api] = self.test_api(api)
        return results

    def test_api(self, api_name: str) -> bool:
        """Test specific API key with minimal call"""
        # Make test request, return True/False
        pass

    def get_healthy_api(self, service_type: str) -> Optional[str]:
        """Return first working API for service type"""
        # Fallback system
        pass
```

**Build Features:**
1. Daily health check of all APIs
2. Dashboard showing API status
3. Auto-failover to backup APIs
4. Alert when APIs are down
5. Cost tracking per API

---

## 🟡 HIGH PRIORITY

### 3. Configuration Consolidation

**Problem Found:**
- Configs in 10+ different formats
- `.env` files scattered everywhere
- `subscription_tiers.json` duplicated
- `trade_configs.yaml` not versioned
- No environment separation (dev/staging/prod)

**Developer Tasks:**

```python
# Build: Unified Config System
# File: src/core/config_manager.py

class ConfigManager:
    """
    Single source of truth for all Botwave configuration
    """

    ENVIRONMENTS = ['development', 'staging', 'production']

    def __init__(self, environment: str = 'development'):
        self.env = environment
        self.config_path = Path(f"config/{environment}")
        self.configs = self._load_all()

    def _load_all(self) -> dict:
        """Load all config files into unified dict"""
        return {
            'trade': self._load_yaml('trade_configs.yaml'),
            'tiers': self._load_json('subscription_tiers.json'),
            'security': self._load_yaml('security.yaml'),
            'integrations': self._load_json('integrations.json')
        }

    def get_trade_config(self, trade: str) -> dict:
        """Get trade-specific config with validation"""
        pass

    def validate_configs(self) -> List[str]:
        """Validate all configs, return list of errors"""
        pass
```

**Structure to Build:**
```
config/
├── development/
│   ├── trade_configs.yaml
│   ├── subscription_tiers.json
│   └── .env (gitignored)
├── staging/
│   ├── trade_configs.yaml
│   ├── subscription_tiers.json
│   └── .env (gitignored)
└── production/
    ├── trade_configs.yaml
    ├── subscription_tiers.json
    └── .env (gitignored)
```

---

### 4. Logging & Observability

**Problem Found:**
- No centralized logging
- `print()` statements instead of proper logging
- No error tracking
- No performance metrics
- No way to debug customer issues

**Developer Tasks:**

```python
# Build: Structured Logging System
# File: src/core/logger.py

import structlog
from datetime import datetime

class BotwaveLogger:
    """
    Enterprise logging with correlation IDs
    """

    def __init__(self, service_name: str):
        self.service = service_name
        self.logger = structlog.get_logger(service_name)

    def info(self, message: str, **kwargs):
        self.logger.info(message, service=self.service, **kwargs)

    def error(self, message: str, exception: Exception = None, **kwargs):
        # Send to error tracking service
        self.logger.error(
            message,
            service=self.service,
            error=str(exception),
            **kwargs
        )
```

**Features to Build:**
1. Structured JSON logging
2. Correlation IDs for request tracing
3. Automatic error reporting (Sentry integration)
4. Performance metrics collection
5. Log rotation (keep 30 days)

---

## 🟢 MEDIUM PRIORITY

### 5. Database Layer (Missing)

**Problem Found:**
- No proper database abstraction
- SQLite scattered in multiple locations
- No migrations
- No backup strategy
- No data retention policies

**Developer Tasks:**

```python
# Build: Database Abstraction Layer
# File: src/core/database.py

from sqlalchemy import create_engine, Column, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Client(Base):
    __tablename__ = 'clients'

    id = Column(String, primary_key=True)
    email = Column(String, unique=True)
    trade = Column(String)
    subscription_tier = Column(String)
    config = Column(JSON)
    created_at = Column(DateTime)
    last_active = Column(DateTime)

class Database:
    """
    Unified database interface
    """

    def __init__(self, connection_string: str):
        self.engine = create_engine(connection_string)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
```

**Build:**
1. SQLAlchemy models for all entities
2. Alembic migrations
3. Backup script (daily)
4. Data retention cleaner
5. Connection pooling

---

### 6. Testing Infrastructure (CRITICAL GAP)

**Problem Found:**
- No unit tests found
- No integration tests
- No CI/CD pipelines actually running
- Deployments are manual and risky

**Developer Tasks:**

```python
# Build: Test Suite
# File: tests/test_engine.py

import pytest
from src.core.botwave_engine import BotwaveEngine

class TestBotwaveEngine:
    """
    Comprehensive engine tests
    """

    @pytest.fixture
    def engine(self):
        return BotwaveEngine(trade='plumbing_v1')

    def test_engine_initialization(self, engine):
        assert engine.trade == 'plumbing_v1'
        assert engine.gatekeeper is not None

    def test_dispatch_with_valid_task(self, engine):
        task = {'type': 'quote', 'service': 'drain_cleaning'}
        result = engine.dispatch(task)
        assert result['status'] == 'success'

    def test_dispatch_requires_subscription(self, engine):
        # Test that gatekeeper blocks unauthorized tasks
        pass

    def test_error_handling(self, engine):
        # Test error propagation
        pass
```

**Test Coverage Needed:**
- Unit tests: 80%+ coverage
- Integration tests: API endpoints
- E2E tests: Full workflow
- Security tests: Auth, injection
- Performance tests: Load testing

---

### 7. Deployment Automation

**Problem Found:**
- Multiple `deploy.sh` scripts (final1, final2, etc.)
- No standardized deployment process
- No rollback capability
- No deployment logs
- Manual GitHub releases

**Developer Tasks:**

```yaml
# Build: GitHub Actions Workflows
# File: .github/workflows/deploy.yml

name: Deploy to Production

on:
  push:
    tags:
      - 'v*'

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run tests
        run: pytest tests/ -v --cov=src --cov-report=xml
      - name: Security scan
        run: bandit -r src/

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to server
        run: |
          ssh ${{ secrets.SERVER }} "cd /opt/botwave && git pull && ./scripts/deploy.sh"
      - name: Health check
        run: curl -f https://botwave.app/health || exit 1
```

**Build:**
1. Docker Compose for local dev
2. Kubernetes manifests for production
3. Terraform for infrastructure
4. Automated rollback on failure
5. Deployment notifications (Discord/Slack)

---

## 💰 REVENUE OPTIMIZATION

### 8. Analytics & Business Intelligence

**Current State:** No tracking of:
- Customer usage
- Feature adoption
- Revenue metrics
- Churn prediction

**Developer Tasks:**

```python
# Build: Analytics Engine
# File: src/core/analytics.py

class BotwaveAnalytics:
    """
    Track business metrics
    """

    def track_event(self, user_id: str, event: str, metadata: dict):
        """Track user actions"""
        pass

    def calculate_mrr(self) -> float:
        """Monthly Recurring Revenue"""
        pass

    def predict_churn(self, user_id: str) -> float:
        """ML model to predict churn risk"""
        pass

    def generate_report(self, period: str) -> dict:
        """Business metrics report"""
        pass
```

---

### 9. Multi-Tenant Architecture

**Current State:** Single-tenant (each customer = new instance)

**Target:** Multi-tenant SaaS

**Developer Tasks:**
- Tenant isolation middleware
- Shared database with row-level security
- Tenant-specific configurations
- White-label support
- Usage-based billing

---

### 10. API for Integrations

**Current State:** No external API

**Build:**
```python
# FastAPI application
# File: src/api/main.py

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer

app = FastAPI(title="Botwave API", version="1.0.0")

@app.post("/v1/quotes")
async def create_quote(
    request: QuoteRequest,
    user: User = Depends(get_current_user)
):
    """Create quote via API"""
    pass

@app.get("/v1/appointments")
async def list_appointments(user: User = Depends(get_current_user)):
    """List appointments"""
    pass
```

---

## 🛡️ SECURITY HARDENING

### 11. Security Checklist

**Build These:**
1. **Input Validation** - All user inputs sanitized
2. **SQL Injection Prevention** - Use ORM, no raw queries
3. **XSS Protection** - Escape all output
4. **CSRF Tokens** - For all forms
5. **Rate Limiting** - Prevent brute force
6. **CORS Configuration** - Strict origin policy
7. **Security Headers** - HSTS, CSP, X-Frame-Options
8. **Dependency Scanning** - Snyk or similar
9. **Penetration Testing** - Quarterly
10. **Security Audit Log** - All access logged

---

## 📋 DEVELOPER TASK BOARD

### Sprint 1 (Week 1-2): Foundation
- [ ] Secrets Manager implementation
- [ ] API Health Monitor
- [ ] Config consolidation
- [ ] Security audit

### Sprint 2 (Week 3-4): Infrastructure
- [ ] Database layer
- [ ] Logging system
- [ ] Testing framework setup
- [ ] CI/CD pipelines

### Sprint 3 (Week 5-6): Features
- [ ] Analytics engine
- [ ] API endpoints
- [ ] Multi-tenant setup
- [ ] Dashboard improvements

### Sprint 4 (Week 7-8): Polish
- [ ] Performance optimization
- [ ] Documentation
- [ ] Security hardening
- [ ] Monitoring setup

---

## 🎯 SUCCESS METRICS

**Track These:**
1. **Security:** 0 exposed credentials, all APIs use vault
2. **Reliability:** 99.9% uptime, automated rollbacks
3. **Performance:** <100ms API response time
4. **Quality:** 80%+ test coverage
5. **Business:** $10K MRR, <5% churn

---

## 📝 ARCHITECTURE DECISIONS

### Technology Stack Recommendations:

**Backend:**
- Python 3.11+
- FastAPI (replace Flask)
- SQLAlchemy + PostgreSQL
- Redis for caching
- Celery for background tasks

**Frontend:**
- React + TypeScript
- Tailwind CSS
- Next.js (for SEO)

**Infrastructure:**
- Docker + Kubernetes
- AWS/GCP (not self-hosted)
- Terraform for IaC
- Prometheus + Grafana for monitoring

**Security:**
- Vault by HashiCorp (enterprise secrets)
- OAuth 2.0 / OIDC
- Let's Encrypt SSL

---

## 🔗 RESOURCES

**Documentation:**
- `docs/ARCHITECTURE.md` - System design
- `docs/API.md` - API reference
- `docs/DEPLOYMENT.md` - Deployment guide
- `docs/SECURITY.md` - Security practices

**Scripts:**
- `scripts/setup.sh` - One-command setup
- `scripts/test.sh` - Run all tests
- `scripts/deploy.sh` - Production deployment
- `scripts/backup.sh` - Database backup

**Monitoring:**
- `src/core/monitoring.py` - Health checks
- `src/core/analytics.py` - Business metrics
- `src/core/alerting.py` - Notifications

---

**Questions?** Contact the Botwave technical lead.

**Version:** 1.0
**Next Review:** Monthly
