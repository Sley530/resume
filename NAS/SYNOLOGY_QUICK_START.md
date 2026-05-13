# Synology NAS Quick Setup

Quick reference for setting up Docker on your Synology NAS DS925+.

## Enable Docker on Synology

1. **Open DSM** (web interface)
2. **Package Center** → Search "Docker"
3. **Install Docker**
4. **Wait for installation** (1-2 minutes)

## Enable SSH

1. **Control Panel** → **Terminal & SNMP**
2. **Enable SSH service**
3. **Note the port** (usually 22)

## Get Your NAS IP

```bash
# From your computer
ping synology
# Or check DSM Control Panel → Network → Status
```

## Copy Files to Synology

```bash
# From your computer (Linux/Mac)
scp -r /path/to/resume admin@192.168.1.100:/volume1/
```

## Start Docker Containers

```bash
# SSH into Synology
ssh admin@192.168.1.100

# Go to project directory
cd /volume1/resume

# Start everything
docker-compose up -d

# Check status
docker-compose ps
```

## Access Your Site

- **Local**: http://192.168.1.100
- **With domain**: https://yourdomain.com (after Cloudflare setup)

## Backup Database

```bash
# Backup to your local computer
docker cp resume-api:/data/resume.db ~/resume_backup.db

# Full backup
tar -czf ~/resume_backup_$(date +%Y%m%d).tar.gz \
  -C /volume1 resume
```

## View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
```

## Restart Services

```bash
# After code changes
docker-compose down
docker-compose build
docker-compose up -d
```

---

**For detailed setup**: See [README.md](README.md) and [CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md)
