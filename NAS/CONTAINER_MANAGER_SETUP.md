# Synology Container Manager Setup Guide

Complete walkthrough for deploying your resume project using Synology's **Container Manager** (web GUI - no command line needed).

## Prerequisites

✅ Synology NAS DS925+ (or compatible model)  
✅ Docker installed via Package Center  
✅ Container Manager installed via Package Center  
✅ This project files on your computer  

## Step 1: Install Required Packages

### 1.1 Install Docker

1. Open **Synology DSM** (web interface at `http://192.168.1.100:5000` or similar)
2. Click **Package Center** (icon in top right)
3. Search for **"Docker"**
4. Click **Install**
5. Wait for installation to complete (1-2 minutes)

### 1.2 Install Container Manager

1. In **Package Center**, search for **"Container Manager"**
2. Click **Install**
3. Wait for installation (1-2 minutes)

> **Note**: Container Manager replaced the old Docker app. It's the modern interface for managing containers.

## Step 2: Copy Project Files to Synology

Choose one method:

### Method A: File Station (Easiest - No Command Line)

1. Open **File Station** in DSM
2. Navigate to `/volume2/`
3. Create a new folder: **docker**
4. Double-click to enter the **docker** folder
5. Create another folder inside: **resume**
6. Open the **resume** folder
7. **Drag & drop** your project files here:
   - `docker-compose.yml`
   - `nginx.conf`
   - `backend/` folder
   - `frontend/` folder
   - All other project files

**Result**: Files will be at `/volume2/docker/resume/`

### Method B: SSH (For Advanced Users)

```bash
# From your computer
scp -r /path/to/resume admin@192.168.1.100:/volume2/docker/

# SSH to verify
ssh admin@192.168.1.100
ls -la /volume2/docker/resume/
```

## Step 3: Import Docker Images

You have two options:

### Option A: Build Images from Dockerfile (Recommended)

This automatically builds the backend image from your Dockerfile.

1. Open **Container Manager** from DSM
2. Go to **Image** tab (left sidebar)
3. Click **Build** button (top right)
4. **Image Name**: `resume-backend`
5. **Path**: `/volume2/docker/resume/backend` (where Dockerfile is)
6. Click **Build**
7. Wait for build to complete (2-3 minutes)

**Result**: You'll see `resume-backend:latest` in your Images list

### Option B: Pull Pre-built Images from Docker Hub (if you publish yours)

1. Open **Container Manager**
2. Go to **Image** tab
3. Click **Add** (or search icon at top)
4. Search for `nginx:1.25-alpine`
5. Click **Pull**
6. Wait for download

> For now, use **Option A** to build from your Dockerfile

## Step 4: Create Network (Optional but Recommended)

This allows containers to communicate with each other.

1. Open **Container Manager**
2. Go to **Network** tab (left sidebar)
3. Click **Create** button
4. **Name**: `resume-net`
5. **Driver**: `bridge`
6. Click **Create**

## Step 5: Create Backend Container

### 5.1 Create the Container

1. Open **Container Manager**
2. Go to **Container** tab
3. Click **Create** button

### 5.2 Configure Backend Container

#### Basic Settings

| Setting | Value |
|---------|-------|
| **Name** | `resume-api` |
| **Image** | `resume-backend:latest` |
| **Network** | `resume-net` (if you created it) |

#### Port Settings

1. Click **Port Settings** section
2. Click **Add** port binding:
   - **Container Port**: `5000`
   - **Host Port**: `5000`
   - **Protocol**: `tcp`
3. Click **Add** to save this port

#### Volume Settings

1. Click **Volume Settings** section
2. Click **Add** → **Create volume**:
   - **Volume name**: `resume-data`
   - Click **Create**
3. Click **Add** for mount path:
   - **Volume**: `resume-data`
   - **Mount path**: `/data`
   - Click **Add**

#### Environment Variables

1. Click **Environment** section
2. Click **Add** for each variable:

| Key | Value |
|-----|-------|
| `FLASK_ENV` | `production` |
| `PORT` | `5000` |
| `DB_PATH` | `/data/resume.db` |

3. Click **Add** after each variable

#### Health Check (Optional)

1. Click **Health check** section
2. **Test command**: `curl -f http://localhost:5000/health || exit 1`
3. **Interval**: `30 seconds`
4. **Timeout**: `3 seconds`
5. **Retries**: `3`

### 5.3 Advanced Settings

1. **Auto-restart**: Enable ✅
   - Set to "Unless stopped"
2. **Resource limits** (optional):
   - **Memory limit**: `512 MB`
   - **CPU shares**: Default

### 5.4 Create Container

Click **Create** button at bottom right

**Result**: Container `resume-api` will start running

## Step 6: Create Frontend Container

### 6.1 Create the Container

1. In **Container Manager**
2. Go to **Container** tab
3. Click **Create** button

### 6.2 Configure Frontend Container

#### Basic Settings

| Setting | Value |
|---------|-------|
| **Name** | `resume-frontend` |
| **Image** | `nginx:1.25-alpine` |
| **Network** | `resume-net` (same as backend) |

#### Port Settings

1. Click **Port Settings**
2. Click **Add** for HTTP:
   - **Container Port**: `80`
   - **Host Port**: `80`
3. Click **Add** for HTTPS:
   - **Container Port**: `443`
   - **Host Port**: `443`

#### Volume Settings

1. Click **Volume Settings**
2. Click **Add** for frontend files:
   - **Type**: `Bind mount`
   - **Source**: `/volume2/docker/resume/frontend`
   - **Mount path**: `/usr/share/nginx/html`
3. Click **Add** for nginx config:
   - **Type**: `Bind mount`
   - **Source**: `/volume2/docker/resume/nginx.conf`
   - **Mount path**: `/etc/nginx/nginx.conf`

#### Environment Variables

No specific environment variables needed for Nginx.

#### Auto-restart

1. Enable ✅ "Unless stopped"

### 6.3 Create Container

Click **Create** button

**Result**: Container `resume-frontend` will start running

## Step 7: Verify Everything is Running

### 7.1 Check Containers

1. Open **Container Manager**
2. Go to **Container** tab
3. You should see:
   - ✅ `resume-api` (status: Running)
   - ✅ `resume-frontend` (status: Running)

### 7.2 Check Container Status

For each container:
1. Click on container name
2. Check:
   - **Status**: Should show "Running"
   - **Recent logs**: Should show no errors
   - **Ports**: Should show forwarded ports

### 7.3 Test Your Site

**From your computer:**

```bash
# Test frontend
curl http://192.168.1.100
# Should return HTML content

# Test backend health
curl http://192.168.1.100/health
# Should return: {"status": "healthy", "timestamp": "..."}

# Test visitor counter
curl -X POST http://192.168.1.100/
# Should return: {"count": 1}
```

## Step 8: Access Your Resume Site

### Local Network
```
http://192.168.1.100
```

### With Custom Domain (After Cloudflare Setup)
```
https://yourdomain.com
```

See [CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md) for DNS configuration.

## Troubleshooting in Container Manager

### Container Won't Start

1. Click on container name in **Container** tab
2. Click **Logs** tab
3. Scroll to bottom to see error messages
4. Common issues:
   - **Port already in use**: Change host port (e.g., `8080` instead of `80`)
   - **Image not found**: Make sure image was built successfully in **Image** tab
   - **Permission denied**: Check folder permissions at `/volume2/docker/resume/`

### Cannot Connect to Website

1. Verify containers are running: `resume-api` and `resume-frontend` both show "Running"
2. Check ports are correct:
   - **`resume-frontend`** should have port `80` mapped
   - **`resume-api`** should have port `5000` mapped
3. Test from same machine first: `http://192.168.1.100`

### API Returns 502 Bad Gateway

1. Check if `resume-api` container is running
2. Verify network is set to same (`resume-net`) for both containers
3. Check logs in `resume-api` container

### Database Locked Errors

1. Stop `resume-api` container:
   - Right-click container → **Stop**
2. Delete database volume:
   - Go to **Volume** tab
   - Delete `resume-data` volume
3. Restart container:
   - Right-click container → **Start**

## Common Tasks

### View Container Logs

1. Click container name in **Container** tab
2. Click **Logs** tab
3. Watch real-time logs
4. Scroll to see all messages

### Restart a Container

1. Click container name
2. Click **Restart** button (top right)
3. Container will restart in a few seconds

### Stop All Containers

1. Select `resume-api` container
2. Press `Ctrl+Click` (or `Cmd+Click` on Mac) to select `resume-frontend`
3. Click **Stop** button

### Update Project Files

1. Edit files in `/volume2/docker/resume/` via File Station
2. Restart containers:
   - **Frontend**: Restart `resume-frontend` (serves static files)
   - **Backend**: Rebuild `resume-backend` image and restart

### Rebuild Backend Image After Code Changes

1. Go to **Image** tab
2. Find `resume-backend:latest`
3. Click **Build** again
4. Restart `resume-api` container

## Monitoring & Maintenance

### In Container Manager Dashboard

- **Container** tab: See all running containers, status, uptime
- **Image** tab: See installed images, storage used
- **Volume** tab: See data volumes, storage used
- **Network** tab: See custom networks

### Monitor Resource Usage

1. Each container card shows:
   - **CPU %**: Current CPU usage
   - **Memory**: Current memory usage
   - **Status**: Running/Stopped

### Backup Database

1. Go to **Volume** tab
2. Find `resume-data` volume
3. In File Station, navigate to volume location
4. Download `resume.db` file to backup

## Next Steps

✅ **Containers are running locally**

### To access from the internet:
1. Follow [CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md)
2. Set up free Cloudflare DNS
3. Configure firewall port forwarding (if needed)

### To keep data safe:
1. Regular backups of database
2. Monitor container logs for errors
3. Keep Docker updated

## Quick Reference Commands (If you prefer SSH)

```bash
# SSH into NAS
ssh admin@192.168.1.100

# View container logs
docker logs resume-api
docker logs resume-frontend

# Check running containers
docker ps

# View volumes
docker volume ls

# Restart container
docker restart resume-api
docker restart resume-frontend

# Stop all
docker stop $(docker ps -q)

# Start all
cd /volume2/docker/resume
docker-compose up -d
```

## Support

- **Container Manager Help**: Click **?** icon in Container Manager
- **Docker Logs**: Check container logs for detailed error messages
- **Synology Knowledge Base**: https://kb.synology.com/
- **Cloudflare Setup**: See [CLOUDFLARE_SETUP.md](CLOUDFLARE_SETUP.md)

---

**You now have:**
- ✅ Docker running on Synology
- ✅ Frontend serving your resume
- ✅ Backend API for visitor counter
- ✅ Database persisted across restarts
- ✅ Auto-restart enabled for reliability

**Next**: Set up Cloudflare for free HTTPS and global CDN!
