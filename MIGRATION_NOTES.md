# Migration Notes: GCP to Synology NAS

This document explains the changes made during the migration from Google Cloud Platform (GCP) to self-hosted deployment on Synology NAS DS925+.

## What Changed

### Frontend (Minimal Changes)
- **Updated**: `frontend/js/counters.js`
  - Changed API URL from hardcoded GCP Cloud Function URL to relative URL using `window.location.origin`
  - Now automatically adjusts to work with any host (localhost, Synology IP, custom domain)
  - No other frontend changes needed

### Backend (Major Refactor)
- **Replaced**: `backend/api/main.py`
  - Was: Google Cloud Function using `functions_framework` + Firestore
  - Now: Flask application using SQLite database
  - Endpoints remain identical for frontend compatibility
  - CORS handling built-in (no framework needed)
  - Much simpler and more portable

- **Updated**: `backend/api/requirements.txt`
  - Removed: `functions-framework`, `google-cloud-firestore`
  - Added: `Flask`, `Flask-CORS`, `Werkzeug`, `gunicorn`

- **Added**: `backend/Dockerfile`
  - Multi-stage build for optimized image size
  - Includes Python 3.12 slim base
  - Running Flask app via Gunicorn
  - Health check included

### Infrastructure
- **Added**: `docker-compose.yml`
  - Orchestrates frontend (Nginx) and backend (Flask) containers
  - Manages volume for persistent SQLite database
  - Auto-restart policies and health checks

- **Added**: `nginx.conf`
  - Serves static frontend files
  - Proxies API requests to backend
  - Includes gzip compression
  - CORS preflight handling

- **Added**: `SYNOLOGY_DEPLOYMENT.md`
  - Complete guide for deployment to Synology NAS
  - Steps for other platforms (VPS, local, etc.)
  - Troubleshooting and management commands
  - SSL/HTTPS setup instructions
  - Backup strategy

- **Deprecated**: GCP files (archived but kept for reference)
  - `gcp/main.tf` - Terraform GCP configuration
  - `gcp/variables.tf` - Terraform variables
  - `gcp/playbooks/deploy.yml` - Ansible deployment
  - `gcp/bin/deploy` - Updated to show deprecation message
  - These are no longer needed and can be deleted

### Configuration
- **Added**: `.env.example`
  - Environment variable template
  - Users can copy to `.env` and customize

- **Added**: `.dockerignore`
  - Excludes unnecessary files from Docker build

- **Updated**: `.gitignore`
  - Excludes GCP credentials and Terraform files
  - Excludes Docker Compose overrides

### Documentation
- **Updated**: `README.md`
  - New architecture diagram for Synology setup
  - Quick start instructions
  - Feature list and API endpoints
  - Troubleshooting guides
  - Tech stack updated

- **Updated**: `backend/README.md`
  - Reflects Flask/SQLite instead of Cloud Functions/Firestore
  - Local development instructions
  - Docker deployment guidance
  - Database schema documentation

## Database Migration

If you had existing Firestore data, it needs to be manually migrated:

### Firestore → SQLite

1. **Export from Firestore**:
   ```bash
   # Using GCP Cloud Console or gsutil to download collections
   # Save as JSON with structure: { name, count }
   ```

2. **Create SQLite entries**:
   ```python
   import sqlite3
   import json

   conn = sqlite3.connect('resume.db')
   c = conn.cursor()

   # Create tables
   c.execute('''
       CREATE TABLE counters (
           id INTEGER PRIMARY KEY,
           name TEXT UNIQUE,
           count INTEGER
       )
   ''')

   # Load data from Firestore export
   with open('firestore_export.json') as f:
       data = json.load(f)
       for item in data:
           c.execute('INSERT INTO counters (name, count) VALUES (?, ?)',
                    (item['name'], item['count']))

   conn.commit()
   conn.close()
   ```

3. **Move to Synology**:
   ```bash
   # Copy resume.db to Docker volume
   docker cp resume.db resume-api:/data/resume.db
   ```

## API Compatibility

Good news: **Frontend doesn't need changes!**

- All API endpoints remain identical
- Request/response formats unchanged
- Only the server implementation changed from Cloud Functions to Flask

Example endpoints (same as before):
```
GET  / → { "count": 123 }
POST / → { "count": 124 }
GET  /interactions → { "post-1_like": 5, "post-2_like": 2 }
POST /interactions → { "postId": "post-1", "type": "like", "count": 6 }
```

## Performance Comparison

| Metric | GCP | Synology |
|--------|-----|----------|
| **Latency** | 100-200ms (cold start) | 5-20ms (no cold start) |
| **Cost** | $0-100/month | ~$0 (one-time hardware) |
| **Scaling** | Automatic (serverless) | Manual (container config) |
| **Maintenance** | Managed by Google | DIY on NAS |
| **Storage** | Firestore (NoSQL) | SQLite (file-based) |
| **Data Locality** | Google's servers | Your NAS (local) |

## What Works Better on Synology

✅ **Advantages**:
- No cold start delays
- Full control over data
- No vendor lock-in
- Lower cost for always-on usage
- All data stays local

❌ **Trade-offs**:
- You manage backups
- You manage updates
- Limited scalability
- Requires local infrastructure

## Migration Checklist

- [x] Backend refactored (Flask/SQLite)
- [x] Frontend updated (dynamic API URL)
- [x] Docker containerization complete
- [x] Nginx proxy configured
- [x] Local development setup tested
- [x] Deployment guide created
- [x] Troubleshooting documented
- [ ] GCP resources decommissioned (when ready)
- [ ] Custom domain DNS updated (optional)
- [ ] SSL certificate installed (optional)

## Rollback (if needed)

If you want to revert to GCP:

1. Keep old branch or tag with GCP code
2. Redeploy from `gcp/` Terraform files
3. Restore Firestore from backup

But we think you'll be happy on Synology!

## Questions?

Refer to:
- [README.md](README.md) - Overview
- [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md) - Detailed setup
- [backend/README.md](backend/README.md) - Backend API docs

---

**Migration Date**: May 2026
**Previous Platform**: Google Cloud Platform
**New Platform**: Synology NAS DS925+
