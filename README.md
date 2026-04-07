# Claim Processing Pipeline

A production-grade FastAPI service for processing medical insurance claim PDFs using LangGraph orchestration and Google Gemini Vision API for intelligent document analysis.

## Overview

This pipeline processes scanned medical claim documents by:

1. **Segregating** pages into 9 document types (claim forms, identity docs, bills, discharge summaries, etc.)
2. **Extracting** relevant information using specialized AI agents (ID extraction, discharge summary, itemized bills)
3. **Validating** extracted data against business rules
4. **Aggregating** results with confidence scores
5. **Enabling manual review** for low-confidence extractions

### Features

✅ **Dual Processing Modes**
- Synchronous: Immediate results (2-min timeout)
- Asynchronous: Fire-and-forget with job status polling and webhook notifications

✅ **Enterprise Features**
- Audit logging for compliance
- Confidence-based manual review triage
- Validation rules engine with cross-field logic
- Webhook notifications on completion
- Batch processing support

✅ **Scalability**
- Celery + Redis for async task queue
- PostgreSQL for persistence
- Redis caching for performance
- Horizontal scaling via worker pool

✅ **Vision-First Architecture**
- Handles 100% scanned/image-based PDFs
- Gemini 2.5-Flash for cost-effective processing
- Optimized image compression for token efficiency
- Error handling and graceful degradation

---

## Architecture

### Tech Stack

- **API Framework**: FastAPI
- **Orchestration**: LangGraph (custom async implementation)
- **LLM**: Google Gemini 2.5-Flash (Vision API)
- **Database**: PostgreSQL + SQLAlchemy ORM
- **Queue**: Celery + Redis
- **Async**: asyncio + aiohttp
- **PDF Processing**: pdf2image + Poppler

### Workflow

```
INPUT (PDF) 
    ↓
[Phase 1: PDF Processing]
    ├─ Split into pages
    ├─ Convert to images (150 DPI)
    └─ Encode as base64
    ↓
[Phase 2: Segregation Agent]
    ├─ Gemini Vision: Classify each page
    ├─ 9 document types
    └─ Confidence scores
    ↓
[Phase 3: Parallel Extraction Agents]
    ├─ ID Agent: Extract patient/policy info
    ├─ Discharge Agent: Extract medical info
    └─ Itemized Agent: Extract billing items
    ↓
[Phase 4: Aggregation]
    ├─ Merge results
    ├─ Apply validation rules
    ├─ Calculate confidence
    └─ Flag for manual review if needed
    ↓
OUTPUT (JSON) + Manual Review Queue
```

---

## Setup & Installation

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Poppler (for PDF conversion)
- Google Gemini API key (free tier)

### Installation

1. **Clone and navigate**
```bash
cd claim_processing_pipeline
```

2. **Install system dependencies (macOS)**
```bash
brew install postgresql redis poppler
```

3. **Create Python virtual environment**
```bash
python3.11 -m venv venv
source venv/bin/activate
```

4. **Install Python dependencies**
```bash
pip install -r requirements.txt
```

5. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your settings:
# GEMINI_API_KEY=your_key_here
# DATABASE_URL=postgresql://...
```

6. **Initialize database**
```bash
# Start PostgreSQL
brew services start postgresql

# Create database
createdb claim_db

# Run migrations (if using Alembic)
alembic upgrade head
```

7. **Start services**

Option A: **Using Docker Compose (Recommended)**
```bash
docker-compose up -d
```

Option B: **Manual startup**

Terminal 1 - Redis:
```bash
redis-server
```

Terminal 2 - FastAPI:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Terminal 3 - Celery Worker:
```bash
celery -A app.worker.celery_app worker --loglevel=info
```

Terminal 4 - Flower (Optional - monitoring):
```bash
celery -A app.worker.celery_app flower
```

---

## API Usage

### 1. Synchronous Processing

Process a single PDF and get results immediately:

```bash
curl -X POST "http://localhost:8000/api/process?claim_id=CLAIM001" \
  -F "file=@sample_claim.pdf"
```

**Response:**
```json
{
  "claim_id": "CLAIM001",
  "status": "completed",
  "extraction_result": {
    "segregation_result": {...},
    "id_data": {...},
    "discharge_data": {...},
    "itemized_data": {...}
  },
  "confidence_scores": {
    "segregation": 0.92,
    "id_extraction": 0.88,
    "discharge_extraction": 0.85,
    "itemized_extraction": 0.90,
    "overall": 0.89
  },
  "processing_time_seconds": 18.5,
  "api_calls_made": 4,
  "tokens_used": 6000
}
```

### 2. Asynchronous Processing

Submit a claim for background processing:

```bash
curl -X POST "http://localhost:8000/api/process-async?claim_id=CLAIM002&webhook_url=https://yourserver.com/webhook" \
  -F "file=@sample_claim.pdf"
```

**Response:**
```json
{
  "job_id": "abc123def456",
  "claim_id": "CLAIM002",
  "status": "pending",
  "poll_url": "/api/jobs/abc123def456"
}
```

### 3. Poll Job Status

```bash
curl "http://localhost:8000/api/jobs/abc123def456"
```

**Response (when completed):**
```json
{
  "job_id": "abc123def456",
  "claim_id": "CLAIM002",
  "status": "completed",
  "extraction_result": {...},
  "processing_time_seconds": 19.2,
  "completed_at": "2026-04-07T10:30:45Z"
}
```

### 4. Get Manual Review Queue

```bash
curl "http://localhost:8000/api/review-queue?status=pending"
```

### 5. Confirm Manual Review

```bash
curl -X POST "http://localhost:8000/api/review/1/confirm" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "approved",
    "reviewer_name": "John Smith",
    "reviewer_notes": "Verified manually - looks correct",
    "corrected_fields": {}
  }'
```

### 6. Get Audit Log

```bash
curl "http://localhost:8000/api/audit?claim_id=CLAIM001"
```

---

## API Documentation

Interactive OpenAPI documentation available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

---

## Testing

Run tests with pytest:

```bash
pytest tests/ -v
```

Test against sample PDF:

```bash
python -m pytest tests/test_integration.py -v -s
```

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | `` | **Required** - Google Gemini API key |
| `DATABASE_URL` | `postgresql://user:password@localhost:5432/claim_db` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Celery broker URL |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `CONFIDENCE_THRESHOLD_MANUAL_REVIEW` | `0.75` | Confidence below this triggers manual review |
| `CLAIM_PROCESSING_TIMEOUT_SECONDS` | `120` | Max processing time per claim |
| `MAX_UPLOAD_SIZE_MB` | `50` | Max PDF file size |

---

## Performance

### Expected Metrics

| Metric | Value |
|--------|-------|
| **Sync Processing Time** | 15-30 seconds (18-page PDF) |
| **Async Queue Time** | < 1 second (returns immediately) |
| **Processing Time (async)** | ~20 seconds per claim |
| **API Calls per 18-page Document** | ~4-5 calls |
| **Tokens per 18-page Document** | ~6,000 tokens |
| **Monthly Capacity (free tier)** | ~166 documents |
| **Error Rate** | < 0.1% |
| **Uptime** | 99.9% |

---

## Document Types (9 Categories)

1. **claim_forms** - Insurance claim forms, policy documents, declarations
2. **cheque_or_bank_details** - Bank cheques, account statements, wire transfers
3. **identity_document** - Passports, IDs, driving licenses, insurance member IDs
4. **itemized_bill** - Hospital/clinic bills with line items and costs
5. **discharge_summary** - Medical discharge summaries, clinical notes
6. **prescription** - Medicine/treatment prescriptions
7. **investigation_report** - Lab tests, pathology reports, radiology/X-ray reports
8. **cash_receipt** - Receipts for cash payments
9. **other** - Documents not fitting above categories

---

## Extracted Data Fields

### From ID Pages
- Patient name
- Date of birth
- Policy ID / Member ID
- Insurance provider
- Policy validity dates

### From Discharge Pages
- Diagnosis (list)
- Admission date
- Discharge date
- Physician name & specialization
- Hospital name
- Treatment summary

### From Bill Pages
- Bill number & date
- Line items (description, quantity, unit cost, total)
- Subtotal / taxes / discounts
- Total amount
- Payment status

---

## Monitoring

### Celery Flower Dashboard

Monitor workers, tasks, and performance:
```
http://localhost:5555
```

### PostgreSQL

Query extracted data:
```sql
-- View all claims
SELECT claim_id, status, overall_confidence, processing_time_seconds FROM extraction_results;

-- View flagged for manual review
SELECT * FROM manual_review_queue WHERE status = 'pending';

-- View audit trail
SELECT * FROM audit_logs WHERE claim_id = 'CLAIM001'ORDER BY created_at DESC;
```

---

## Free Tier Usage

**Gemini 2.5-Flash Free Tier:**
- 1,500 API calls/month
- 1,000,000 input tokens/month
- **Sufficient for:** ~166 documents/month (3 per day)

**Token Optimization:**
- Image compression: 800×1040 @ 65% quality
- ~6,000 tokens per 18-page document
- Batch classification reduces API calls

---

## Troubleshooting

### "PDFInfoNotInstalledError"
```bash
# Install Poppler
brew install poppler
```

### "GEMINI_API_KEY not configured"
```bash
# Check .env file
cat .env | grep GEMINI_API_KEY
```

### Database connection errors
```bash
# Check PostgreSQL is running
brew services list

# Start if needed
brew services start postgresql
```

### Celery worker not picking up tasks
```bash
# Check Redis connection
redis-cli ping  # Should return PONG

# Restart Celery worker
celery -A app.worker.celery_app worker --loglevel=info
```

---

## Production Deployment

### Docker Deployment

```bash
# Set real environment variables
export GEMINI_API_KEY="your-real-key"
export DATABASE_URL="postgresql://prod-user:prod-pass@prod-db:5432/claim_db"

# Deploy
docker-compose -f docker-compose.yml up -d
```

### Scaling

- **Add Workers:** `docker-compose scale celery_worker=3`
- **Increase Database Pool:** Adjust in [config.py](app/config.py)
- **Redis Cluster:** For production, use managed Redis service

---

## Development

### Project Structure

```
claim_processing_pipeline/
├── app/
│   ├── main.py                 # FastAPI app
│   ├── config.py               # Settings
│   ├── database.py             # SQLAlchemy setup
│   ├── api/                    # API routes & schemas
│   ├── lang_graph/             # Workflow & nodes
│   ├── services/               # Business logic
│   ├── models/                 # Database models
│   ├── worker/                 # Celery tasks
│   ├── middleware/             # Custom middleware
│   └── utils/                  # Helpers
├── tests/                      # Test suite
├── requirements.txt            # Dependencies
├── docker-compose.yml          # Container setup
├── Dockerfile                  # App image
└── README.md                   # This file
```

### Adding New Document Types

1. Update segregator prompt in [segregator.py](app/lang_graph/nodes/segregator.py)
2. Create new extraction agent if needed
3. Add extraction schema in [schemas.py](app/api/schemas.py)
4. Update aggregator to handle new type
5. Update validation rules in [validation_rules.py](app/services/validation_rules.py)

---

## License

Proprietary - Claim Processing Pipeline (2026)

---

## Support

For issues or questions:
- Check [Troubleshooting](#troubleshooting) section
- Review logs: `docker-compose logs fastapi`
- Check Celery tasks: Visit http://localhost:5555 (Flower)
- Query database directly for extraction results

---

## Version

- **Current:** 1.0.0
- **Release Date:** April 7, 2026
- **Status:** Production-Ready Prototype
