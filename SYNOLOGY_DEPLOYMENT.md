# Migration Guide: Google Cloud to Synology NAS DS925+

This guide explains how to deploy your Cloud Resume Challenge project on a Synology NAS DS925+ using Docker containers.

## What Changed

### Before (Google Cloud)
- **Frontend**: Static files on Google Cloud Storage (GCS)
- **Backend API**: Google Cloud Functions (2nd gen)
- **Database**: Firestore (NoSQL)
- **DNS/CDN**: CloudFront + Route 53
- **IaC**: Terraform (GCP provider)

### After (Synology NAS)
- **Frontend**: Nginx web server
- **Backend API**: Flask application with Gunicorn
- **Database**: SQLite (lightweight, file-based)
- **Deployment**: Docker containers (via docker-compose)
- **Architecture**: Self-contained, all-in-one

## Prerequisites

1. **Synology NAS DS925+** with DSM 7.0 or later
2. **Docker** installed on your Synology (via Package Center)
3. **Git** (optional, for deployment via terminal)
4. SSH access enabled (Settings → Terminal & SNMP)
5. Sufficient storage (at least 1GB free)

## Deployment Steps

### Step 1: Enable Docker & SSH on Synology

1. Open **DSM Control Panel**
2. Go to **Package Center**
3. Search for and install **Docker**
4. Go to **Settings → Terminal & SNMP**
5. Enable **SSH service**
6. Note your Synology IP address (e.g., `192.168.1.100`)

### Step 2: Copy Project Files to Synology

**Option A: Using SCP (Command Line)**

```bash
# From your local machine
scp -r /path/to/resume admin@192.168.1.100:/volume1/docker/resume
```

**Option B: Using Synology File Station**

1. Open **File Station** in DSM
2. Navigate to `/volume1/docker/`
3. Create a new folder: `resume`
4. Upload your project files (drag & drop)

### Step 3: Build and Run Docker Containers

SSH into your Synology:

```bash
ssh admin@192.168.1.100
```

Navigate to the project directory and start the containers:

```bash
cd /volume1/docker/resume

# Build images and start containers
docker-compose up -d

# Check status
docker-compose ps

# View backend logs
docker-compose logs -f backend

# View frontend logs
docker-compose logs -f frontend
```

### Step 4: Access Your Resume Site

Once running, visit:
- **Frontend**: `http://192.168.1.100`
- **Backend Health Check**: `http://192.168.1.100/health`

## Configuration

### Environment Variables

Edit `docker-compose.yml` to customize:

```yaml
environment:
  FLASK_ENV: production  # or 'development' for debug mode
  PORT: 5000
  DB_PATH: /data/resume.db
```

### Ports

- **Port 80** (HTTP Frontend) - Nginx
- **Port 443** (HTTPS) - Configure SSL certificate (see below)
- **Port 5000** (Backend API) - Internal only (proxied through Nginx)

### Database Persistence

The database file is stored in a Docker volume:
```bash
# Backup database
docker cp resume-api:/data/resume.db ~/resume_backup.db

# Restore database
docker cp ~/resume_backup.db resume-api:/data/resume.db

# List volumes
docker volume ls | grep resume_data
```

## SSL/HTTPS Setup (Optional but Recommended)

### Using Let's Encrypt (Recommended)

1. Install **Acme** via Synology Package Center
2. Or use Certbot directly on Synology:

```bash
# Install certbot
sudo apt-get update
sudo apt-get install certbot

# Get certificate (replace example.com with your domain)
sudo certbot certonly --standalone -d example.com

# Copy certificate to nginx config directory
sudo docker exec resume-frontend cp /etc/letsencrypt/live/example.com/fullchain.pem /etc/nginx/ssl/
sudo docker exec resume-frontend cp /etc/letsencrypt/live/example.com/privkey.pem /etc/nginx/ssl/
```

3. Update `nginx.conf` to use SSL:

```nginx
server {
    listen 80;
    listen 443 ssl;
    server_name example.com;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;

    # Redirect HTTP to HTTPS
    if ($scheme != "https") {
        return 301 https://$server_name$request_uri;
    }

    # ... rest of config
}
```

4. Restart containers:
```bash
docker-compose restart frontend
```

## Managing Containers

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend

# Last 50 lines
docker-compose logs --tail=50 backend
```

### Stop Services

```bash
# Stop all containers
docker-compose stop

# Stop specific container
docker-compose stop backend

# Remove stopped containers
docker-compose rm
```

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart backend

# Full rebuild
docker-compose down
docker-compose up -d
```

### Update Application

After making code changes:

```bash
cd /volume1/docker/resume

# Rebuild images
docker-compose down
docker-compose build
docker-compose up -d

# Or if only backend changed
docker-compose build backend
docker-compose up -d backend
```

## Backup and Restore

### Backup Everything

```bash
# Create backup directory
mkdir -p ~/resume_backups

# Backup database
docker-compose exec -T backend cp /data/resume.db /data/resume_$(date +%Y%m%d).db

# Copy all files
cp -r /volume1/docker/resume ~/resume_backups/resume_$(date +%Y%m%d)/
```

### Restore from Backup

```bash
# Copy backup files
cp ~/resume_backups/resume_YYYYMMDD/* /volume1/docker/resume/

# Restart containers
cd /volume1/docker/resume
docker-compose down
docker-compose up -d
```

## Troubleshooting

### Container won't start

```bash
# Check logs
docker-compose logs backend
docker-compose logs frontend

# Common issues:
# 1. Port already in use
docker ps -a  # Check what's using ports 80, 443, 5000

# 2. Permission issues
sudo chown -R admin:administrators /volume1/docker/resume

# 3. Disk space
df -h  # Check available space
```

### API not responding

```bash
# Test backend health
curl http://192.168.1.100/health

# Check backend container logs
docker-compose logs backend

# Verify database exists
docker exec resume-api ls -la /data/
```

### Frontend loads but API requests fail

1. Check Nginx logs:
```bash
docker-compose logs frontend
```

2. Verify backend is running:
```bash
docker-compose ps backend
```

3. Test API directly:
```bash
curl http://192.168.1.100:5000/health
```

### Database Locked Errors

```bash
# Stop all containers
docker-compose stop

# Remove old database (WARNING: loses data)
docker volume prune

# Restart
docker-compose up -d
```

## Performance Optimization

1. **Enable Gzip Compression** (already in nginx.conf)
2. **Browser Caching** - Static assets cached for 30 days
3. **Database Optimization** - Regular vacuuming:

```bash
docker exec resume-api python -c "import sqlite3; conn=sqlite3.connect('/data/resume.db'); conn.execute('VACUUM'); conn.close()"
```

## Monitoring

### View Resource Usage

```bash
# CPU, Memory, Network
docker stats resume-api resume-frontend

# Detailed container info
docker inspect resume-api

# Check disk usage
du -sh /volume1/docker/resume
docker volume ls -vf name=resume_data
```

### Check for Issues

```bash
# Failed containers
docker ps -a | grep -v "Up"

# Error logs (last 100 lines)
docker-compose logs --tail=100 backend | grep -i error
```

## Uninstalling

```bash
cd /volume1/docker/resume

# Stop and remove all containers
docker-compose down

# Remove Docker images
docker-compose down --images all

# Remove volumes (WARNING: deletes database!)
docker-compose down -v

# Clean up
rm -rf /volume1/docker/resume
```

## Advanced: Auto-restart on Synology Reboot

The `docker-compose.yml` includes `restart: unless-stopped` policy, so containers will auto-start when Synology boots.

To verify or set automation in DSM:

1. Open **Docker** app in Synology DSM
2. Go to **Container** tab
3. Select your containers
4. Check **Auto-restart** option

## Support & Troubleshooting Resources

- **Docker Logs**: `docker-compose logs [service]`
- **Synology SSH**: Connect and debug directly
- **Flask Debugging**: Set `FLASK_ENV=development` for more verbose output
- **Nginx Debugging**: Check `/var/log/nginx/error.log` inside container

## Next Steps

1. **Custom Domain**: Set up DNS to point to your Synology IP
2. **SSL Certificate**: Implement HTTPS using Let's Encrypt
3. **Backup Strategy**: Schedule automated backups
4. **Monitoring**: Set up uptime monitoring (e.g., UptimeRobot)

---

**Questions or issues?** SSH into your Synology and check logs with `docker-compose logs -f`
