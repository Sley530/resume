# Backend — Visitor Counter API

A simple visitor counter API for the Cloud Resume Challenge, built with **Flask** and **SQLite**. Designed for self-hosted deployment on Synology NAS, local servers, or cloud VMs.

## Architecture

```
┌──────────────┐   POST /   ┌──────────────────┐   read/write   ┌──────────────┐
│   Frontend   │ ─────────► │  Flask API       │ ─────────────► │ SQLite DB    │
│  (Nginx)     │ ◄───────── │  (Gunicorn)      │ ◄───────────── │ (/data/...)  │
└──────────────┘  { count } └──────────────────┘                └──────────────┘
```

### Endpoints

- **GET /**  — Returns the current visitor count (`{"count": N}`)
- **POST /** — Increments the count by 1 and returns the new value (`{"count": N+1}`)
- **GET /blog** — Blog page view counter (GET = read, POST = increment)
- **GET /downloads** — PDF download counter (GET = read, POST = increment)
- **GET /interactions** — Blog post reactions (GET = read all, POST = toggle)
- **GET /health** — Health check endpoint

## Project Structure

```
backend/
├── api/
│   ├── main.py              # Flask application
│   └── requirements.txt     # Python dependencies
├── tests/
│   └── test_main.py         # Unit tests
├── Dockerfile              # Container image definition
└── README.md              # ← you are here
```

## Local Development

### Prerequisites

- Python 3.10+ installed locally
- pip (Python package manager)

### Setup

```bash
cd backend/api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Run Locally

```bash
cd backend/api
python main.py
```

Server will start at `http://localhost:5000`

Test the API:
```bash
# Get visitor count
curl http://localhost:5000/

# Increment visitor count
curl -X POST http://localhost:5000/

# Health check
curl http://localhost:5000/health
```

### Database

The SQLite database is automatically created at:
- **Local dev**: Current working directory (`resume.db`)
- **Docker**: `/data/resume.db` (mounted as a volume)

Reset the database:
```bash
# Delete the file
rm resume.db

# It will be recreated on next app start
```

## Docker Deployment

### Build Image

```bash
cd /path/to/project/backend
docker build -t resume-api:latest .
```

### Run Container

```bash
# Create data volume
docker volume create resume_data

# Run container
docker run -d \
  --name resume-api \
  -p 5000:5000 \
  -v resume_data:/data \
  -e DB_PATH=/data/resume.db \
  resume-api:latest
```

### With Docker Compose

See the root-level `docker-compose.yml` to run both frontend and backend together.

```bash
cd /volume2/docker/resume
docker-compose up -d backend
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_ENV` | `production` | Set to `development` for debug mode |
| `PORT` | `5000` | Port to run the Flask app |
| `DB_PATH` | `/data/resume.db` | Path to SQLite database file |

## Testing

### Run Unit Tests

```bash
cd backend
python -m pytest tests/ -v
```

### Test Endpoints

```bash
# GET /
curl -X GET http://localhost:5000/

# POST /
curl -X POST http://localhost:5000/

# POST /blog
curl -X POST http://localhost:5000/blog

# POST /interactions
curl -X POST http://localhost:5000/interactions \
  -H "Content-Type: application/json" \
  -d '{"postId": "post-1", "type": "like", "action": "add"}'

# GET /interactions
curl http://localhost:5000/interactions

# Health check
curl http://localhost:5000/health
```

## Database Schema

### Counters Table

```sql
CREATE TABLE counters (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Counter names:
- `visitor_count` — Site visitor counter
- `blog_views` — Blog page views
- `pdf_downloads` — Resume PDF downloads

### Interactions Table

```sql
CREATE TABLE interactions (
    id INTEGER PRIMARY KEY,
    post_id TEXT NOT NULL,
    reaction_type TEXT NOT NULL,
    count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(post_id, reaction_type)
);
```

Example reactions:
- `like` — Post like
- `thumbs-up` — Thumbs up
- Custom reactions as needed

## CORS Handling

The API automatically handles CORS (Cross-Origin Resource Sharing):

- **Origin**: `*` (all origins allowed)
- **Methods**: `GET, POST, OPTIONS`
- **Headers**: `Content-Type`

For production, modify in `main.py`:

```python
@app.after_request
def after_request(response):
    response.headers['Access-Control-Allow-Origin'] = 'https://yourdomain.com'
    # ... other headers
    return response
```

## Performance

### Database Optimization

Vacuum database to optimize storage:
```bash
docker exec resume-api python -c "import sqlite3; conn=sqlite3.connect('/data/resume.db'); conn.execute('VACUUM'); conn.close()"
```

### Production Settings

- **Workers**: 2 (in Gunicorn)
- **Timeout**: 30 seconds
- **Keep-alive**: Enabled

For high traffic, increase workers:
```bash
docker exec resume-api gunicorn --bind 0.0.0.0:5000 --workers 4 main:app
```

## Deployment

### Synology NAS DS925+

See [SYNOLOGY_DEPLOYMENT.md](../SYNOLOGY_DEPLOYMENT.md) for full setup instructions.

Quick start:
```bash
cd /volume2/docker/resume
docker-compose up -d backend
```

### Other Platforms

#### Linux VPS / Server

```bash
# Clone repository
git clone <repo-url> resume
cd resume

# Deploy with docker-compose
docker-compose up -d

# Or install manually
cd backend/api
pip install -r requirements.txt
gunicorn --bind 0.0.0.0:5000 --workers 4 main:app
```

#### Windows / macOS (Local)

```bash
cd backend/api
python -m venv venv
source venv/bin/activate  # Or: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Troubleshooting

### "Address already in use"

Port 5000 is already in use. Either:
```bash
# Use a different port
python main.py  # then set PORT=5001

# Or kill the process using port 5000
lsof -i :5000
kill -9 <PID>
```

### Database locked errors

```bash
# Stop the container
docker-compose stop backend

# Remove the database
docker-compose exec -T backend rm /data/resume.db

# Restart
docker-compose up -d backend
```

### Performance issues

Check container resource usage:
```bash
docker stats resume-api
```

Increase workers if CPU is low:
Edit `Dockerfile` CMD line to increase `--workers` value

### API returns 500 error

Check logs:
```bash
docker-compose logs backend
# or
tail -f app.log  # if running locally
```

Common causes:
- Database file missing (will auto-create)
- Permission issues on `/data` directory
- Out of disk space

## Migration from Google Cloud

This version replaces the original GCP Cloud Functions + Firestore setup.

**Key differences:**
- SQLite instead of Firestore
- Flask instead of Cloud Functions
- No GCP dependencies required
- Can run anywhere (local, Synology, VPS, etc.)

**Database Migration:**
If you have data from the GCP version, you'll need to manually migrate from Firestore to SQLite.

---

**Need help?** Check [SYNOLOGY_DEPLOYMENT.md](../SYNOLOGY_DEPLOYMENT.md) for detailed setup and troubleshooting.


### 2. Run the function locally

```bash
# Using the Functions Framework
pip install functions-framework
functions-framework --target visitor_counter --debug --port 8080
```

Then test with:

```bash
# Get current count
curl http://localhost:8080

# Increment count
curl -X POST http://localhost:8080
```

> **Note:** Running locally requires either a Firestore emulator or
> `GOOGLE_APPLICATION_CREDENTIALS` pointing to a service account key.

### 3. Run with the Firestore emulator (optional)

```bash
# Install the emulator (requires gcloud CLI)
gcloud components install cloud-firestore-emulator

# Start the emulator
gcloud emulators firestore start --host-port=localhost:8081

# In another terminal, point the app to the emulator
export FIRESTORE_EMULATOR_HOST=localhost:8081
functions-framework --target visitor_counter --debug --port 8080
```

## Running Tests

```bash
cd backend
python -m pytest tests/ -v
```

Tests mock Firestore so no GCP credentials are needed:

| Test | What it verifies |
|------|-----------------|
| `test_get_returns_current_count` | GET returns the stored count |
| `test_post_increments_count` | POST increments by 1 |
| `test_options_returns_204` | CORS preflight is handled correctly |
| `test_get_creates_counter_if_missing` | First-ever GET initializes count to 0 |

## Deployment

The backend is deployed automatically by Terraform (from the `gcp/` directory). When you run `./bin/deploy`, Terraform will:

1. Enable the required GCP APIs (Firestore, Cloud Functions, Cloud Build, Cloud Run, Artifact Registry)
2. Create or update the Firestore database in Native mode
3. Zip the `backend/api/` source and upload it to a GCS bucket
4. Deploy the Cloud Function (2nd gen) with public invocation enabled
5. Output the Cloud Function URL

### Manual deployment (without Terraform)

```bash
cd backend/api

gcloud functions deploy visitor-counter \
  --gen2 \
  --runtime python312 \
  --region us-east1 \
  --trigger-http \
  --allow-unauthenticated \
  --entry-point visitor_counter \
  --memory 256MB \
  --max-instances 5 \
  --source .
```

## Connecting the Frontend

After deployment, get the Cloud Function URL:

```bash
cd gcp
terraform output visitor_counter_url
```

Then update the `API_URL` constant in `frontend/js/counters.js`:

```javascript
const API_URL = "https://us-east1-cloud-resume-challenge-486522.cloudfunctions.net/visitor-counter";
```

Re-deploy the frontend (or just run `./bin/deploy` again) to upload the updated file.

## Service Account Roles

If your existing service account doesn't have the required permissions for the backend, add them:

```bash
SA="terraform-access@cloud-resume-challenge-486522.iam.gserviceaccount.com"
PROJECT="cloud-resume-challenge-486522"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA" \
  --role="roles/cloudfunctions.admin"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA" \
  --role="roles/datastore.user"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA" \
  --role="roles/iam.serviceAccountUser"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA" \
  --role="roles/artifactregistry.admin"
```

## Firestore Data Model

```
counters (collection)
  └── visitor_count (document)
        └── count: <integer>
```

The document is auto-created on the first request with `count: 0`.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `403 Permission Denied` on deploy | Add `roles/cloudfunctions.admin` and `roles/run.admin` to the service account |
| `404 NOT_FOUND` Firestore | Ensure the Firestore database has been created (Terraform handles this) |
| Function deploys but returns 500 | Check Cloud Function logs: `gcloud functions logs read visitor-counter --gen2 --region us-east1` |
| CORS errors in the browser | The function includes CORS headers for all origins; check the browser console for the actual error |
