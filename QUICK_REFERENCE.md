# Quick Reference: Synology NAS Deployment

Quick commands for common deployment tasks.

## Initial Setup

```bash
# SSH into Synology
ssh admin@192.168.1.100

# Navigate to project
cd /volume1/docker/resume

# Start everything
docker-compose up -d

# Verify running
docker-compose ps
```

## Access Your Site

```
http://192.168.1.100        # Frontend (resume site)
http://192.168.1.100/health # Backend health check
```

## Check Status

```bash
# All containers
docker-compose ps

# Container logs
docker-compose logs -f                 # All
docker-compose logs -f backend         # Backend only
docker-compose logs -f frontend        # Frontend only

# Resource usage
docker stats
```

## Updates & Maintenance

```bash
# After code changes
docker-compose down
docker-compose build
docker-compose up -d

# Update just backend
docker-compose build backend
docker-compose up -d backend

# View changes
docker-compose logs -f backend
```

## Database

```bash
# Backup
docker exec resume-api cp /data/resume.db /data/resume_backup.db
docker cp resume-api:/data/resume_backup.db ~/resume_backup.db

# Check size
docker exec resume-api du -sh /data/resume.db

# Reset (WARNING: deletes all data)
docker-compose stop backend
docker volume rm resume_data
docker-compose up -d backend

# Access SQLite directly
docker exec -it resume-api sqlite3 /data/resume.db
  > SELECT * FROM counters;
  > .quit
```

## Testing

```bash
# Health check
curl http://192.168.1.100/health

# Get visitor count
curl http://192.168.1.100/

# Increment visitor count
curl -X POST http://192.168.1.100/

# Get blog views
curl http://192.168.1.100/blog

# Get all interactions
curl http://192.168.1.100/interactions

# Add interaction
curl -X POST http://192.168.1.100/interactions \
  -H "Content-Type: application/json" \
  -d '{"postId":"post-1","type":"like","action":"add"}'
```

## Troubleshooting

```bash
# Container won't start
docker-compose logs backend

# Port in use
lsof -i :80    # or :443, :5000
docker ps -a   # See all containers

# Rebuild everything
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Remove all data and start fresh
docker-compose down -v
docker-compose up -d
```

## Performance

```bash
# Monitor real-time
watch docker stats

# Check disk usage
du -sh /volume1/docker/resume

# Database optimization
docker exec resume-api sqlite3 /data/resume.db "VACUUM;"
```

## Backups

```bash
# Full backup
tar -czf ~/resume_backup_$(date +%Y%m%d).tar.gz -C /volume1/docker resume

# Restore
tar -xzf ~/resume_backup_YYYYMMDD.tar.gz -C /volume1/docker

# Just database
docker cp resume-api:/data/resume.db ~/resume_$(date +%Y%m%d).db
```

## Common Issues

**Containers exit immediately**
```bash
docker-compose logs backend
# Fix issue then: docker-compose up -d
```

**API returns 502 Bad Gateway**
```bash
# Backend not running
docker-compose ps backend

# Restart it
docker-compose restart backend
```

**Database locked**
```bash
docker-compose stop backend
docker volume rm resume_data
docker-compose up -d backend
```

**Frontend loads but API requests fail**
```bash
# Check backend is accessible
curl http://192.168.1.100:5000/health

# Check Nginx logs
docker-compose logs frontend | tail -50
```

## SSL/HTTPS Setup

See detailed guide in [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md#sslhttps-setup-optional-but-recommended)

```bash
# Get Let's Encrypt certificate
sudo certbot certonly --standalone -d yourdomain.com

# Copy to Docker
docker exec resume-frontend mkdir -p /etc/nginx/ssl
docker cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem resume-frontend:/etc/nginx/ssl/
docker cp /etc/letsencrypt/live/yourdomain.com/privkey.pem resume-frontend:/etc/nginx/ssl/

# Update nginx.conf for SSL and restart
docker-compose restart frontend
```

## Development Workflow

```bash
# Local testing
cd frontend && python -m http.server 8000
# Visit http://localhost:8000

# Test backend API
cd backend/api
pip install -r requirements.txt
python main.py
# Visit http://localhost:5000/health

# Run tests
cd backend
python -m pytest tests/ -v

# Deploy to Synology
docker-compose down
docker-compose build
docker-compose up -d
```

## Useful Docker Commands

```bash
# See all containers (running and stopped)
docker ps -a

# Execute command in running container
docker exec resume-api ls /data/

# Interactive shell
docker exec -it resume-api bash

# Copy files
docker cp <container>:/path/to/file /local/path

# View image details
docker images

# Clean up unused images/volumes
docker system prune -a --volumes
```

## Monitoring

```bash
# Container logs (follow mode)
docker-compose logs -f --tail=100

# Specific container
docker-compose logs -f backend --tail=50

# Search logs for errors
docker-compose logs | grep -i error

# Timestamp of last operation
docker-compose logs backend | tail -1
```

## Automation

**Schedule backups** (cron job):
```bash
# Add to crontab: crontab -e
0 2 * * * docker exec resume-api cp /data/resume.db /data/resume_$(date +\%Y\%m\%d).db

# Keep last 30 days of backups
0 2 * * * find /volume1/docker/resume/data -name "resume_*.db" -mtime +30 -delete
```

---

**More help**: See [SYNOLOGY_DEPLOYMENT.md](SYNOLOGY_DEPLOYMENT.md) for detailed instructions
