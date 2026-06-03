# Cloud Resume Challenge — Self-Hosted on Synology NAS

This repository documents my Cloud Resume Challenge project, now migrated to a **self-hosted setup on Synology NAS DS925+**.

Previously hosted on Google Cloud Platform (GCP), this project demonstrates cloud and DevOps skills: containerization, infrastructure-as-code concepts, CI/CD practices, and self-hosting.

## What's implemented

- **Frontend**: Professional US-style resume in semantic HTML + responsive CSS
  - Dark mode support with translucent cards
  - Print-to-PDF functionality (US Letter format)
  - Structured data (JSON-LD Person) for SEO/ATS

- **Backend API**: Flask-based visitor counter and interaction tracker
  - SQLite database (simple, file-based)
  - REST endpoints for site visits, blog views, downloads, interactions
  - CORS support for frontend-backend communication

- **Deployment**: Docker containerization for Synology NAS
  - Docker containers for frontend (Nginx) and backend (Flask/Gunicorn)
  - Docker Compose for easy orchestration
  - Persistent SQLite database via Docker volumes
  - Health checks and auto-restart policies

## Architecture (Current)

```
+------------------------------------------+
|     Synology NAS                  |
|                                          |
|  +-----------------------------+         |
|  |   Docker Containers         |         |
|  |                             |         |
|  | +---------------------+     |         |
|  | | Nginx (Port 80/443) |     |         |
|  | | - Static Files      |     |         |
|  | | - API Proxy         |     |         |
|  | +---------------------+     |         |
|  |         |                   |         |
|  |         v                   |         |
|  | +---------------------+     |         |
|  | | Flask/Gunicorn      |     |         |
|  | | (Port 5000)         |     |         |
|  | | - API Routes        |     |         |
|  | +---------------------+     |         |
|  |         |                   |         |
|  |         v                   |         |
|  | +---------------------+     |         |
|  | | SQLite Database     |     |         |
|  | | (/data/resume.db)   |     |         |
|  | +---------------------+     |         |
|  |                             |         |
|  +-----------------------------+         |
|                                          |
+------------------------------------------+
```

- **Frontend**: Static files served by Nginx
- **Backend API**: Flask application with Gunicorn
- **Database**: SQLite (file-based, no external dependencies)
- **Data Persistence**: Docker volumes
- **Access**: Via Synology IP (e.g., http://192.168.1.100)

## Project Structure

```
.
├── docker-compose.yml       # Docker Compose configuration
├── nginx.conf              # Nginx web server config
├── SYNOLOGY_DEPLOYMENT.md  # Detailed deployment guide
├── README.md               # This file
│
├── frontend/               # Static website files
│   ├── index.html          # Main resume page
│   ├── blog.html           # Blog page (optional)
│   ├── resume.html         # Resume-only page (optional)
│   ├── css/                # Stylesheets
│   ├── js/                 # JavaScript (counters, PDF export)
│   └── Certs/              # Certificates directory
│
├── backend/                # Flask API application
│   ├── Dockerfile          # Container image definition
│   ├── api/
│   │   ├── main.py         # Flask application
│   │   └── requirements.txt # Python dependencies
│   ├── tests/
│   │   └── test_main.py    # Unit tests
│   └── README.md           # Backend documentation
│
└── NAS/                    # Synology NAS deployment
    ├── README.md           # NAS deployment overview
    ├── CLOUDFLARE_SETUP.md # Free DNS, HTTPS, CDN
    ├── bin/                # Legacy scripts (archived)
    └── playbooks/          # Legacy Ansible (archived)
```

## Quick Start

### Requirements

- **Synology NAS DS925+** (or compatible model) with Docker installed
- OR: Any Linux/Mac/Windows system with Docker and Docker Compose

### Deploy on Synology

```bash
# 1. Copy project to Synology
scp -r . admin@192.168.1.100:/volume2/docker/resume

# 2. SSH into Synology
ssh admin@192.168.1.100

# 3. Navigate and deploy
cd /volume2/docker/resume
docker compose up -d

# 4. Visit your resume
# Open: http://192.168.1.100
```

If you are using Cloudflare Tunnel, add `CLOUDFLARE_TUNNEL_TOKEN` to `.env` before running the Compose command.

**See [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md) for detailed instructions.**

### Set Up Cloudflare (Free DNS, HTTPS, CDN)

Cloudflare is **completely free** and provides excellent benefits:

```bash
# 1. Create free Cloudflare account
# Visit: https://dash.cloudflare.com/signup

# 2. Add your domain and update nameservers
# Cloudflare will guide you through this

# 3. Configure DNS record pointing to your Synology
# See NAS/CLOUDFLARE_SETUP.md for detailed setup
```

**Benefits:**
- ✅ **Free HTTPS/SSL** - Auto-renewing certificates
- ✅ **Global CDN** - Caches your site worldwide
- ✅ **DDoS Protection** - Built-in security
- ✅ **Free DNS** - No Route 53 charges
- ✅ **Email Forwarding** - Route emails to your inbox
- ✅ **Page Rules** - Cache control and redirects

**See [NAS/CLOUDFLARE_SETUP.md](NAS/CLOUDFLARE_SETUP.md) for complete setup guide.**

### Run Locally (Development)

```bash
# Both frontend and backend with Docker Compose
docker-compose up -d
# Frontend: http://localhost
# API: http://localhost:5000/health

# OR Frontend only (HTTP server)
cd frontend
python -m http.server 8000

# OR Backend only
cd backend/api
pip install -r requirements.txt
python main.py
```

## Features

### Visitor Counter
- Tracks total site visitors (incremented once per session)
- Counts blog page views
- Tracks PDF download count
- All counts persisted in SQLite

### Blog Interactions
- Like/react to blog posts
- Reaction counts tracked per post
- User-specific state saved in browser localStorage
- Synced with server database

### Frontend
- Responsive design (desktop/mobile/tablet)
- Dark mode with translucent cards
- Print-to-PDF with proper formatting
- SEO-friendly structured data
- Fast load times with asset caching

### Backend API
- Health check endpoint (`/health`)
- RESTful design with GET/POST methods
- CORS handling for frontend requests
- Efficient SQLite queries
- Error handling and validation

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Get site visitor count |
| POST | `/` | Increment site visitor count |
| GET | `/blog` | Get blog page views |
| POST | `/blog` | Increment blog views |
| GET | `/downloads` | Get PDF download count |
| POST | `/downloads` | Increment downloads |
| GET | `/interactions` | Get all blog post reactions |
| POST | `/interactions` | Toggle post reaction (like, etc.) |
| GET | `/health` | Health check |

## Database Management

### Backup Database

```bash
# SSH to Synology
docker exec resume-api cp /data/resume.db /data/resume_backup.db
docker cp resume-api:/data/resume_backup.db ~/resume_backup.db
```

### Reset Database

```bash
docker-compose stop backend
docker volume rm resume_data
docker-compose up -d backend
```

## Migration from Google Cloud

This project was previously hosted on GCP with:
- **Frontend**: Google Cloud Storage (GCS)
- **Backend**: Google Cloud Functions
- **Database**: Firestore (NoSQL)

**Key changes for Synology:**
- Replaced Cloud Functions with Flask + Gunicorn
- Replaced Firestore with SQLite
- Replaced GCS hosting with Nginx
- Containerized everything with Docker
- Removed all GCP dependencies

## Troubleshooting

### Containers won't start

```bash
# Check logs
docker-compose logs backend
docker-compose logs frontend

# Rebuild images
docker-compose down
docker-compose build
docker-compose up -d
```

### API not accessible

```bash
# Verify backend is running
docker ps | grep resume

# Test health endpoint
curl http://localhost/health

# Check Nginx logs
docker-compose logs frontend
```

### Database issues

```bash
# Check database exists
docker exec resume-api ls -la /data/

# Clear and reinitialize
docker-compose restart backend
```

See [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md) for more detailed troubleshooting.

## Security Considerations

Current setup:
- HTTP only (no HTTPS by default)
- CORS allows all origins
- Database is local (no network exposure)

Recommendations:
- Set up SSL/HTTPS with Let's Encrypt
- Restrict CORS to specific domains
- Keep Docker images updated
- Use strong NAS admin passwords

See [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md) for HTTPS setup.

## Next Steps

1. **Custom Domain**: Point your domain to Synology IP with DNS
2. **SSL/HTTPS**: Set up Let's Encrypt certificate
3. **Backup Strategy**: Implement automated database backups
4. **Monitoring**: Add uptime monitoring (UptimeRobot, etc.)
5. **Analytics**: Consider adding page view analytics

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Frontend | HTML5, CSS3, JavaScript |
| Frontend Server | Nginx 1.25 (Alpine) |
| Backend Framework | Flask 3.0 |
| Backend Server | Gunicorn 21.2 |
| Database | SQLite 3 |
| Containerization | Docker, Docker Compose |
| Platform | Synology DSM 7+ |

## Development

### Run Tests

```bash
cd backend
python -m pytest tests/ -v
```

### Make Code Changes

```bash
# Edit files locally, then rebuild
docker-compose down
docker-compose build
docker-compose up -d
```

### View Logs

```bash
docker-compose logs -f backend   # Backend
docker-compose logs -f frontend  # Frontend
docker-compose logs -f           # All services
```

## Support & Resources

**Deployment & Setup**:
- **Quick Start**: [NAS/SYNOLOGY_QUICK_START.md](NAS/SYNOLOGY_QUICK_START.md)
- **Detailed Setup**: [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md)
- **Cloudflare Setup**: [NAS/CLOUDFLARE_SETUP.md](NAS/CLOUDFLARE_SETUP.md)
- **Quick Ref**: [QUICK_REFERENCE.md](QUICK_REFERENCE.md)

**Documentation**:
- **Backend API**: [backend/README.md](backend/README.md)
- **Migration Notes**: [MIGRATION_NOTES.md](MIGRATION_NOTES.md)
- **NAS Overview**: [NAS/README.md](NAS/README.md)

**External Resources**:
- **Docker Docs**: https://docs.docker.com/
- **Synology Docker**: https://www.synology.com/en-us/dsm/docker
- **Cloudflare Docs**: https://support.cloudflare.com
- **Flask Documentation**: https://flask.palletsprojects.com/

## Cloudflare Integration ✨

This project now uses **Cloudflare** (free tier) for:
- **Global CDN** - Your content served from edge locations worldwide
- **Free HTTPS/SSL** - Automatic certificate management, no Let's Encrypt needed
- **DNS Management** - Replace Route 53, it's free!
- **DDoS Protection** - Built-in security and rate limiting
- **Always-On** - Serves cached pages if your server goes down
- **Analytics** - Track visitors and traffic patterns

**Cost**: **$0/month** ✓
**Setup Time**: 15-20 minutes
**Required**: Domain name (available starting at $10/year)

See **[NAS/CLOUDFLARE_SETUP.md](NAS/CLOUDFLARE_SETUP.md)** for complete setup instructions.

## License

This project is open source. Feel free to use it as a template.

---

**Last Updated**: May 2026
**Current Deployment**: Synology NAS DS925+
**Previous Platform**: Google Cloud Platform (GCP)
