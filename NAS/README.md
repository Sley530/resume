# NAS Deployment — Synology DS925+ Setup

This directory contains configuration and documentation for deploying your resume site on **Synology NAS DS925+** using **Docker** and **Docker Compose**.

## What's in This Directory

```
NAS/
├── README.md                  # This file (overview)
├── SYNOLOGY_QUICK_START.md    # Quick setup guide
├── CLOUDFLARE_SETUP.md        # Free Cloudflare DNS, HTTPS, CDN
├── bin/
│   └── deploy                # Legacy GCP deployment (deprecated)
├── playbooks/                # Legacy Ansible playbooks (archived)
├── main.tf                   # Legacy Terraform (archived reference)
├── .gitignore               # Git ignore patterns
└── .terraform/              # Terraform state (legacy)
```

## Quick Start

### Prerequisites

- Synology NAS DS925+ (or compatible model)
- Docker installed on NAS (via Package Center)
- SSH enabled on NAS
- Your domain or DDNS hostname

### Deploy in 3 Steps

```bash
# 1. Copy project to Synology
scp -r ../ admin@192.168.1.100:/volume1/docker/resume

# 2. SSH and start services
ssh admin@192.168.1.100
cd /volume1/docker/resume
docker-compose up -d

# 3. Visit your resume
# http://192.168.1.100 (local IP)
# https://yourdomain.com (with Cloudflare)
```

## Key Features

✅ **Fast** - No cold starts, always-on response times
✅ **Free HTTPS** - Cloudflare SSL (no certificates to manage)
✅ **Global CDN** - Cloudflare caches your static content worldwide
✅ **DDoS Protected** - Cloudflare's security shield
✅ **Low Cost** - Docker host runs on your existing hardware
✅ **Full Control** - All data stays on your NAS
✅ **Easy Updates** - Just edit files and rebuild containers

## Setup Documentation

### 1. Quick Start (Fastest Way)
See **[SYNOLOGY_QUICK_START.md](SYNOLOGY_QUICK_START.md)** for:
- Enable Docker on Synology (5 minutes)
- Enable SSH access
- Copy files and start containers
- Access your site

### 2. For Complete Synology Deployment
See main project **[SYNOLOGY_DEPLOYMENT.md](../SYNOLOGY_DEPLOYMENT.md)** for:
- Complete Docker setup on Synology
- SSL/HTTPS with Let's Encrypt
- Database backup strategies
- Troubleshooting guide
- Container management

### 3. For Cloudflare Configuration
See **[CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md)** for:
- Free DNS with dynamic IP support
- Free HTTPS/SSL (no Let's Encrypt needed)
- Global CDN for fast performance
- DDoS protection
- Page Rules for caching
- Email forwarding

## Recommended Setup

```
┌─────────────────────────────┐
│   Your Domain               │
│   (via Cloudflare DNS)      │
└──────────────┬──────────────┘
               │
        [Cloudflare CDN]
        - Global caching
        - Free HTTPS
        - DDoS protection
               │
    ┌──────────┴──────────┐
    │                     │
┌───▼────────┐    ┌──────▼─────┐
│   Cached   │    │  Origin    │
│  Content   │    │  (Your NAS)│
│   (Edge)   │    │            │
└────────────┘    └────────────┘
```

## Architecture

Your resume site runs entirely on your Synology NAS using Docker:

```
┌─────────────────────────────────────┐
│    Synology NAS DS925+              │
│  ┌─────────────────────────────┐   │
│  │   Docker Containers         │   │
│  │                             │   │
│  │  ┌──────────────────────┐   │   │
│  │  │  Nginx               │   │   │
│  │  │  - Static files      │   │   │
│  │  │  - Reverse proxy     │   │   │
│  │  │  (Port 80/443)       │   │   │
│  │  └──────────────────────┘   │   │
│  │           │                 │   │
│  │           ▼                 │   │
│  │  ┌──────────────────────┐   │   │
│  │  │  Flask + Gunicorn    │   │   │
│  │  │  - API endpoints     │   │   │
│  │  │  (Port 5000)         │   │   │
│  │  └──────────────────────┘   │   │
│  │           │                 │   │
│  │           ▼                 │   │
│  │  ┌──────────────────────┐   │   │
│  │  │  SQLite Database     │   │   │
│  │  │  (Persistent volume) │   │   │
│  │  └──────────────────────┘   │   │
│  │                             │   │
│  └─────────────────────────────┘   │
└─────────────────────────────────────┘
```

## Cost Comparison

| Service | GCP (Old) | Synology + Cloudflare (New) |
|---------|-----------|--------------------------|
| Frontend | $0.10/GB + CDN | Free (Cloudflare) |
| Backend | $0.25/GB + cold start | $0 (local) |
| Database | Firestore pricing | Free (SQLite) |
| HTTPS | Free | Free (Cloudflare) |
| DNS | Route 53 ($0.40/mo) | Free (Cloudflare) |
| **Monthly** | **$20-50** | **$0-2** |

## File Reference

### Archived Files (For Reference Only)

These files are from the original GCP deployment and are kept for reference:

- **main.tf** - Terraform configuration (GCP infrastructure)
- **variables.tf** - Terraform variables
- **outputs.tf** - Terraform outputs
- **playbooks/deploy.yml** - Ansible playbook (old deployment)
- **bin/deploy** - Old deployment script

**These are not used with Docker/Synology setup.**

### Active Files (Root Directory)

- **docker-compose.yml** - Container orchestration
- **nginx.conf** - Web server configuration
- **backend/Dockerfile** - Backend container image
- **SYNOLOGY_DEPLOYMENT.md** - Setup guide
- **QUICK_REFERENCE.md** - Common commands
- **MIGRATION_NOTES.md** - What changed from GCP

## Common Tasks

### Backup Your Data

```bash
# Backup database
docker exec resume-api cp /data/resume.db /data/resume_backup.db
docker cp resume-api:/data/resume_backup.db ~/resume_backup.db

# Backup everything
tar -czf ~/resume_backup_$(date +%Y%m%d).tar.gz -C /volume1/docker resume
```

### Update Your Resume

```bash
# Edit files locally
# Then rebuild and deploy
docker-compose down
docker-compose build
docker-compose up -d
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Monitor Performance

```bash
# Real-time stats
docker stats

# Check disk usage
du -sh /volume1/docker/resume
```

## Cloudflare vs Let's Encrypt

Both work, or use both together:

| Feature | Cloudflare | Let's Encrypt |
|---------|-----------|--------------|
| Cost | Free | Free |
| Setup | DNS only | Cert management |
| Auto-renew | Built-in | Cron job |
| DDoS protection | Yes | No |
| CDN | Yes | No |
| Flexibility | Limited (proxied) | Full control |
| Recommended | **Yes** | Optional extra layer |

**Best Setup**: Use Cloudflare for DNS, CDN, and HTTPS. Optionally add Let's Encrypt for end-to-end encryption.

## Troubleshooting

### Can't access via DDNS

```bash
# Verify DDNS is working
nslookup mynas.synology.me

# Check your public IP
curl https://api.ipify.org

# Test local access first
curl http://192.168.1.100
```

### Cloudflare shows error
1. Check containers running: `docker-compose ps`
2. Check API health: `curl http://192.168.1.100/health`
3. Verify DNS points to correct IP: `nslookup yourdomain.com`
4. Purge Cloudflare cache

### Database locked
```bash
docker-compose stop backend
docker volume prune
docker-compose up -d backend
```

## Next Steps

1. ✅ **Deploy to Synology** - Follow [SYNOLOGY_DEPLOYMENT.md](../SYNOLOGY_DEPLOYMENT.md)
2. ✅ **Set up Cloudflare** - Follow [CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md)
3. ✅ **Test HTTPS** - Visit `https://yourdomain.com`
4. ✅ **Monitor** - Check Cloudflare Analytics dashboard
5. ✅ **Backup** - Schedule automatic database backups

## Reference Documentation

- **[SYNOLOGY_DEPLOYMENT.md](../SYNOLOGY_DEPLOYMENT.md)** - Complete setup guide
- **[CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md)** - Free DNS, HTTPS, CDN
- **[QUICK_REFERENCE.md](../QUICK_REFERENCE.md)** - Common commands
- **[MIGRATION_NOTES.md](../MIGRATION_NOTES.md)** - What changed from GCP
- **[backend/README.md](../backend/README.md)** - API documentation

## Support

For issues or questions:
1. Check the relevant documentation above
2. Review container logs: `docker-compose logs -f`
3. Consult [Cloudflare Support](https://support.cloudflare.com)
4. Check [Synology Knowledge Base](https://kb.synology.com)

---

**Platform**: Synology NAS DS925+
**Technology**: Docker, Docker Compose, Flask, SQLite
**DNS/CDN**: Cloudflare (free)
**Status**: Production-ready
**Last Updated**: May 2026

gcloud init
```

---

## Manual Steps (do these first!)

### Step 1 — Create a GCP Project

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or use existing): `cloud-resume-challenge-486522`

### Step 2 — Enable Required APIs

Run these in your terminal or enable them via the GCP Console:

```bash
gcloud services enable storage.googleapis.com
gcloud services enable compute.googleapis.com
gcloud services enable cloudresourcemanager.googleapis.com
```

### Step 3 — Create a Service Account & Download Key

```bash
# Create the service account
gcloud iam service-accounts create terraform-deployer \
  --display-name="Terraform Deployer"

# Grant roles
gcloud projects add-iam-policy-binding cloud-resume-challenge-486522 \
  --member="serviceAccount:terraform-deployer@cloud-resume-challenge-486522.iam.gserviceaccount.com" \
  --role="roles/storage.admin"

gcloud projects add-iam-policy-binding cloud-resume-challenge-486522 \
  --member="serviceAccount:terraform-deployer@cloud-resume-challenge-486522.iam.gserviceaccount.com" \
  --role="roles/compute.admin"

# Download JSON key
gcloud iam service-accounts keys create gcp-key.json \
  --iam-account=terraform-deployer@cloud-resume-challenge-486522.iam.gserviceaccount.com
```

### Step 4 — Set Up Ansible Vault Secrets

```bash
# Copy the example and fill in your service account key
cp playbooks/vaults/secrets.yml.example playbooks/vaults/secrets.yml

# Paste the contents of your gcp-key.json into the gcp_service_account_key field
# Then encrypt it
ansible-vault encrypt playbooks/vaults/secrets.yml
```

### Step 5 — Configure terraform.tfvars

Edit `terraform.tfvars` with your actual values:

```hcl
project_id  = "cloud-resume-challenge-486522"
region      = "us-east1"
bucket_name = "wesleyjeantyresume.com"
domain_name = "wesleyjeantyresume.com"
```

---

## Deployment

### Option A — Using the deploy script (recommended)

```bash
chmod +x bin/deploy
./bin/deploy
# You will be prompted for the Ansible vault password
```

### Option B — Using Terraform directly

```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/gcp-key.json"
terraform init
terraform plan     # Review changes
terraform apply    # Deploy
```

---

## After Deployment

1. **Get your load balancer IP** from the Terraform output:
   ```bash
   terraform output load_balancer_ip
   ```

2. **Point your domain DNS** — Create an **A record** pointing your domain to the load balancer IP.

3. **(Optional) Set up HTTPS** — Use a Google-managed SSL certificate:
   - Add a `google_compute_managed_ssl_certificate` resource to `main.tf`
   - Create an HTTPS proxy and forwarding rule
   - Add an HTTP→HTTPS redirect

---

## File Structure

```
gcp/
├── bin/
│   └── deploy              # Deployment wrapper script
├── playbooks/
│   ├── deploy.yml           # Ansible playbook
│   └── vaults/
│       ├── secrets.yml.example  # Template for secrets
│       └── secrets.yml          # Encrypted secrets (git-ignored)
├── main.tf                  # Terraform resources
├── variables.tf             # Terraform variable definitions
├── terraform.tfvars         # Terraform variable values (git-ignored)
├── outputs.tf               # Terraform outputs
├── .gitignore               # Ignores secrets and state files
└── README.md                # This file
```

## Tear Down

```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/gcp-key.json"
terraform destroy
```
