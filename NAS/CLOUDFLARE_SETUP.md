# Cloudflare Configuration for Synology NAS Hosting

This guide explains how to use Cloudflare with your self-hosted resume site on Synology NAS.

## Why Cloudflare?

Cloudflare is **completely free** and provides excellent benefits for self-hosted sites:

- ✅ **Free HTTPS/SSL** - Auto-renewing certificates
- ✅ **Global CDN** - Caches static content worldwide
- ✅ **DDoS Protection** - Protects against attacks
- ✅ **DNS Management** - Free, reliable nameservers
- ✅ **Page Rules** - Cache control and forwarding
- ✅ **Always-On** - Serves cached pages if your server is down
- ✅ **Workers** - Serverless functions (free tier available)
- ✅ **Email Forwarding** - Route emails to your inbox
- ✅ **Analytics** - See traffic patterns

## Prerequisites

1. **Domain Name** (e.g., `wesleyjeantyresume.com`)
2. **Cloudflare Account** (free tier) - Create at https://dash.cloudflare.com/signup
3. **Synology NAS** running your Docker containers
4. **Static IP or DDNS** for your Synology (see below)

## Step 1: Set Up Dynamic DNS (if you don't have static IP)

Most residential ISPs don't provide static IPs, so you'll need Dynamic DNS.

### Option A: Synology Built-in DDNS

1. **In Synology DSM**:
   - Control Panel → External Access → DDNS
   - Click "Add"
   - Select "Synology" as service provider
   - Create a hostname (e.g., `mynas.synology.me`)
   - Note: This gives you `mynas.synology.me`, your own domain via Cloudflare

2. **This creates a public URL** pointing to your NAS
   - Example: `192.168.1.100` → updates through Synology's DDNS
   - You'll use this in Cloudflare setup

### Option B: Cloudflare DDNS

Use Cloudflare's API to update your DNS record automatically:

1. **Get your Cloudflare API credentials**:
   - Visit https://dash.cloudflare.com/profile/api-tokens
   - Create new token with DNS edit permissions
   - Copy the token

2. **On Synology, create a DDNS script** (via SSH):

```bash
#!/bin/bash
# Save as: /volume2/scripts/cloudflare-ddns.sh

# Cloudflare API details
CF_API_TOKEN="your-api-token-here"
CF_ZONE_ID="your-zone-id-here"
CF_RECORD_ID="your-record-id-here"
CF_DOMAIN="yourdomain.com"

# Get current public IP
PUBLIC_IP=$(curl -s https://api.ipify.org)

# Update Cloudflare DNS record
curl -X PATCH "https://api.cloudflare.com/client/v4/zones/${CF_ZONE_ID}/dns_records/${CF_RECORD_ID}" \
  -H "Authorization: Bearer ${CF_API_TOKEN}" \
  -H "Content-Type: application/json" \
  --data "{\"type\":\"A\",\"name\":\"${CF_DOMAIN}\",\"content\":\"${PUBLIC_IP}\",\"ttl\":120}"

echo "Updated ${CF_DOMAIN} to ${PUBLIC_IP} at $(date)"
```

3. **Make executable and add to crontab**:

```bash
chmod +x /volume2/scripts/cloudflare-ddns.sh

# Edit crontab: crontab -e
# Run every 5 minutes:
*/5 * * * * /volume2/scripts/cloudflare-ddns.sh >> /var/log/cloudflare-ddns.log 2>&1
```

## Step 2: Add Domain to Cloudflare

1. **Go to Cloudflare Dashboard**: https://dash.cloudflare.com
2. **Add a Site** → Enter your domain (e.g., `wesleyjeantyresume.com`)
3. **Select Free Plan** (at bottom)
4. **Review DNS records** (skip if not present yet)
5. **Update nameservers** at your domain registrar:
   - Cloudflare will show you 2 nameservers
   - Example: `ns1.cloudflare.com`, `ns2.cloudflare.com`
   - Log in to your registrar (GoDaddy, Namecheap, etc.)
   - Replace nameservers with Cloudflare's
   - **Wait 24 hours for propagation** (often faster)

## Step 3: Configure DNS Records in Cloudflare

Once nameservers are updated, configure your DNS:

### For `wesleyjeantyresume.com`

Use these records as your starting point:

| Type | Name | Content | TTL | Proxy |
|------|------|---------|-----|-------|
| A | @ | your public IP address | 120 | Proxied |
| A | www | your public IP address | 120 | Proxied |

If your home IP changes, replace `your public IP address` with a DDNS hostname such as `yourname.synology.me`.

Important: do not point Cloudflare to a private LAN address like `192.168.x.x` or `10.x.x.x`. Cloudflare must reach an Internet-routable address, or a DDNS name that resolves to one.

Also note: DNS records do not include a port number. If your site is only exposed on `8080`, you will need either a Synology reverse proxy or Cloudflare Tunnel so requests for `wesleyjeantyresume.com` on `80/443` reach the container.

### For Home Internet (Dynamic IP)

If your home IP changes frequently, use Cloudflare DDNS (setup above).

1. **In Cloudflare Dashboard** → DNS:
   - Click "Add record"
   - **Type**: A record
   - **Name**: @ (root domain) or www (for www.example.com)
   - **IPv4 Address**: Your Synology's public IP (or DDNS hostname)
   - **TTL**: 120 (shorter = faster updates)
   - **Proxy status**: "Proxied" (orange cloud)
   - Click Save

Example records:
```
@ (root)          → points to your Synology IP or DDNS
www               → points to your Synology IP or DDNS
cdn               → points to your Synology IP (optional)
```

### SSL/TLS Configuration

1. **In Cloudflare Dashboard** → SSL/TLS:
   - Mode: **"Full"** or **"Flexible"**
     - Full: Your server has valid HTTPS (recommended)
     - Flexible: HTTP to your server, HTTPS from Cloudflare
   - For best security: Choose "Full" and use Let's Encrypt cert on Synology

## Step 4: Enable HTTPS (Free with Cloudflare)

Cloudflare provides free SSL/TLS certificates automatically.

### Option A: Cloudflare Fully Proxied (Easiest)

Your setup: **Client → HTTPS via Cloudflare → HTTP to your NAS**

1. Cloudflare → SSL/TLS → Mode: **"Flexible"**
2. Your NAS serves HTTP (default nginx.conf setup)
3. Done! Clients see HTTPS

**Pros**: Simplest, no setup needed
**Cons**: Cloudflare to NAS traffic is unencrypted

### Option B: Full SSL (More Secure)

Your setup: **Client → HTTPS via Cloudflare → HTTPS to your NAS**

1. **Get SSL cert on Synology** (self-signed or Let's Encrypt):
   ```bash
   # Self-signed cert (quick for testing)
   openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

   # Or use Let's Encrypt (recommended)
   sudo certbot certonly --standalone -d yourdomain.com
   ```

2. **Update nginx.conf**:
   ```nginx
   server {
       listen 443 ssl;
       listen [::]:443 ssl;
       server_name yourdomain.com www.yourdomain.com;

       ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

       # ... rest of config
   }
   ```

3. **In Cloudflare** → SSL/TLS:
   - Mode: **"Full"** (strict)
   - Enable "Always Use HTTPS"

4. **Restart Nginx**:
   ```bash
   docker-compose restart frontend
   ```

## Step 5: Enable Page Rules (Caching)

Optimize performance with caching rules:

1. **Cloudflare Dashboard** → Rules → Page Rules
2. **Add Rule**:

```
URL Match: yourdomain.com/css/*
Actions: Cache Level = Cache Everything
         Browser Cache TTL = 30 days

URL Match: yourdomain.com/js/*
Actions: Cache Level = Cache Everything
         Browser Cache TTL = 7 days

URL Match: yourdomain.com/images/*
Actions: Cache Level = Cache Everything
         Browser Cache TTL = 30 days

URL Match: yourdomain.com/
Actions: Cache Level = Bypass
         (API endpoints shouldn't be cached)

URL Match: yourdomain.com/api/*
Actions: Cache Level = Bypass
         Browser Cache TTL = 10 minutes
```

## Step 6: Test Your Setup

```bash
# Test DNS resolution
nslookup yourdomain.com
# Should return Cloudflare IP address

# Test HTTPS
curl -I https://yourdomain.com
# Should show 200 OK

# Test API (should NOT be cached)
curl -X POST https://yourdomain.com/
# Should increment counter

# Check Cloudflare Analytics
# Dashboard → Analytics → Traffic
```

## Step 7: Advanced Cloudflare Features

### Email Forwarding

Forward emails to your resume domain:

1. **Cloudflare Dashboard** → Email → Email Routing
2. **Add address**:
   - Email: `hello@yourdomain.com`
   - Forwards to: your personal email
3. Send test email to verify

### Rate Limiting (DDoS Protection)

Prevent abuse with rate limiting:

1. **Dashboard** → Security → Rate limiting
2. **Create rule**:
   - Threshold: 50 requests per 10 seconds
   - Action: Block for 1 minute
   - Scope: `/` or specific endpoints

### Worker (Optional - Advanced)

Cloudflare Workers let you run serverless code. Free tier includes:
- 100,000 requests/day
- Easy redirects and security

Example use case: Redirect visitors to an error page if your server is down:

```javascript
// Cloudflare Worker example
addEventListener('fetch', event => {
  event.respondWith(
    fetch(event.request)
      .catch(() => {
        return new Response('Server under maintenance', { status: 503 });
      })
  );
});
```

## Step 8: Monitor and Maintain

### Regular Tasks

```bash
# Monthly: Check Cloudflare Analytics
Dashboard → Analytics

# Quarterly: Review security settings
Dashboard → Security

# As needed: Purge cache if content updated
Dashboard → Caching → Purge Cache → Purge Everything
```

### Cloudflare API Monitoring

Monitor your site health:

```bash
# Check cached content
curl -I -H "CF-Cache-Status" https://yourdomain.com/css/styles.css
# Should show: CF-Cache-Status: HIT or MISS

# Verify SSL status
curl --show-error -I https://yourdomain.com
# Status 200 = working

# Manually purge cache
curl -X POST "https://api.cloudflare.com/client/v4/zones/YOUR_ZONE_ID/purge_cache" \
  -H "Authorization: Bearer YOUR_API_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"purge_everything":true}'
```

## Troubleshooting

### DNS Not Resolving

```bash
# Check DNS propagation
dig yourdomain.com
# Should show Cloudflare nameservers

# Force DNS lookup
nslookup yourdomain.com 1.1.1.1
# Cloudflare's nameserver

# Wait up to 24 hours for full propagation
```

### HTTPS Not Working

1. Check Cloudflare SSL mode: Dashboard → SSL/TLS
2. Verify certificate on Synology (if using Full SSL)
3. Check nginx.conf syntax: `docker-compose logs frontend`
4. Purge Cloudflare cache: Dashboard → Caching → Purge

### Site Shows as Down

1. Check Synology Docker containers: `docker-compose ps`
2. Verify API health: `curl https://yourdomain.com/health`
3. Check Cloudflare status page

### Cache Issues

- **Content not updating**: Purge cache in Cloudflare Dashboard
- **API returning stale data**: Ensure API routes bypass (Cache Level = Bypass)
- **Images not loading**: Check Page Rules for cache settings

## Cost Summary

| Service | Cost |
|---------|------|
| Domain Name | $10-15/year (Namecheap, GoDaddy, etc.) |
| Cloudflare | **FREE** |
| Synology NAS | One-time hardware cost |
| **Total** | **Starting at $10-15/year** |

---

## Quick Setup for wesleyjeantyresume.com

This section walks through the exact steps for your domain.

### Prerequisites Checklist

- ✅ **Cloudflare account** - Already created
- ✅ **Domain** - `wesleyjeantyresume.com` already registered
- ✅ **Docker containers** running on Synology at `/volume2/docker/resume/`
- ✅ **Synology IP** - Know your NAS IP (e.g., `192.168.1.100`)

### Step-by-Step for Your Domain

#### 1. Update Domain Nameservers

1. Log in to your domain registrar (GoDaddy, Namecheap, etc.)
2. Find **DNS Settings** or **Nameservers**
3. Replace current nameservers with Cloudflare's:
   - `ns1.cloudflare.com`
   - `ns2.cloudflare.com`
4. Save changes
5. **Wait 15 minutes to 24 hours** for propagation

#### 2. Add Domain to Cloudflare

1. Visit https://dash.cloudflare.com
2. Click **Add a Site**
3. Enter: `wesleyjeantyresume.com`
4. Select **Free Plan**
5. Click **Continue**
6. Cloudflare scans for DNS records
7. You'll see the nameserver update confirmation

#### 3. Configure DNS Records in Cloudflare

In Cloudflare Dashboard → **DNS**:

**Create these records:**

| Type | Name | Content | TTL | Proxy |
|------|------|---------|-----|-------|
| A | @ | 192.168.1.100 | 120 | Proxied 🟠 |
| A | www | 192.168.1.100 | 120 | Proxied 🟠 |
| CNAME | cdn | wesleyjeantyresume.com | Auto | Proxied 🟠 |

**If using DDNS** (for dynamic IP):
- Replace `192.168.1.100` with your Synology DDNS hostname
- Example: `mynas.synology.me`

**To add records:**
1. Click **+ Add record**
2. Select **Type** (A or CNAME)
3. Enter **Name** (@ for root, www for www subdomain)
4. Enter **Content** (your IP or DDNS hostname)
5. Set **TTL** to 120 (updates faster)
6. Toggle **Proxied** (orange cloud) ON
7. Save

#### 4. Enable HTTPS on Your Domain

**Choose one approach:**

**Option A: Flexible SSL** (Easiest - recommended for quick start)
1. Cloudflare Dashboard → **SSL/TLS**
2. Mode: Set to **"Flexible"**
3. Your nginx serves HTTP, Cloudflare encrypts to visitors
4. No setup needed on Synology

**Option B: Full SSL** (More secure)
1. On Synology, create self-signed cert:
   ```bash
   ssh admin@192.168.1.100
   openssl req -x509 -newkey rsa:4096 \
     -keyout /volume2/docker/resume/key.pem \
     -out /volume2/docker/resume/cert.pem \
     -days 365 -nodes \
     -subj "/CN=wesleyjeantyresume.com"
   ```

2. Update docker-compose.yml to mount SSL certs:
   ```yaml
   frontend:
     volumes:
       # ... existing volumes ...
       - /volume2/docker/resume/cert.pem:/etc/nginx/cert.pem
       - /volume2/docker/resume/key.pem:/etc/nginx/key.pem
   ```

3. Update nginx.conf to use HTTPS:
   ```nginx
   server {
       listen 443 ssl;
       listen [::]:443 ssl;
       server_name wesleyjeantyresume.com www.wesleyjeantyresume.com;

       ssl_certificate /etc/nginx/cert.pem;
       ssl_certificate_key /etc/nginx/key.pem;

       # ... rest of config ...
   }

   # Redirect HTTP to HTTPS
   server {
       listen 80;
       server_name wesleyjeantyresume.com www.wesleyjeantyresume.com;
       return 301 https://$server_name$request_uri;
   }
   ```

4. Restart containers:
   ```bash
   cd /volume2/docker/resume
   docker-compose restart frontend
   ```

5. In Cloudflare → SSL/TLS:
   - Mode: Set to **"Full"** (strict)
   - Enable: **"Always Use HTTPS"**

#### 5. Test Your Setup

```bash
# Verify DNS is working
nslookup wesleyjeantyresume.com
# Should show Cloudflare IP (1.1.1.1 resolves to Cloudflare)

# Test HTTPS (should be working)
curl -I https://wesleyjeantyresume.com

# Visit in browser
# https://wesleyjeantyresume.com
```

#### 6. Set Up Caching Rules

In Cloudflare Dashboard → **Rules** → **Page Rules**:

1. **Rule 1: Cache Static Assets**
   - URL: `wesleyjeantyresume.com/css/*`
   - Action: Cache Level = Cache Everything
   - Browser Cache TTL = 30 days

2. **Rule 2: Cache JS**
   - URL: `wesleyjeantyresume.com/js/*`
   - Action: Cache Level = Cache Everything
   - Browser Cache TTL = 7 days

3. **Rule 3: Don't Cache API**
   - URL: `wesleyjeantyresume.com/api/*`
   - Action: Cache Level = Bypass
   - Browser Cache TTL = 10 minutes

4. **Rule 4: Home Page**
   - URL: `wesleyjeantyresume.com/`
   - Action: Cache Level = Bypass
   - (Allows counter increments to work)

#### 7. Email Forwarding (Optional)

Route emails sent to `hello@wesleyjeantyresume.com`:

1. Cloudflare Dashboard → **Email** → **Email Routing**
2. **Create Route**:
   - From: `hello@wesleyjeantyresume.com`
   - To: Your personal email
3. Save
4. Send test email to verify

#### 8. Monitor Your Site

1. **View Analytics**: Cloudflare Dashboard → **Analytics**
   - See visitors, cache hit rate, threats blocked
   - Verify traffic coming through Cloudflare

2. **Check SSL Certificate**:
   - Visit https://www.ssllabs.com/ssltest/analyze.html?d=wesleyjeantyresume.com
   - Should show **A or A+** rating

3. **Purge Cache if Needed**:
   - Make changes to site
   - Cloudflare Dashboard → **Caching** → **Purge Cache** → **Purge Everything**

### Troubleshooting Your Domain

#### DNS Not Resolving
```bash
# Check nameservers are correct
dig wesleyjeantyresume.com
# Should show: ns1.cloudflare.com, ns2.cloudflare.com

# If not updated yet, wait and retry (up to 24 hours)
```

#### HTTPS Error (SSL_ERROR_RX_RECORD_TOO_LONG)
- **Solution**: Switch SSL mode to "Flexible" if using unencrypted HTTP on Synology
- Or enable Full SSL per instructions above

#### Site Not Loading
1. Verify Docker containers running:
   ```bash
   ssh admin@192.168.1.100
   docker-compose ps
   ```
2. Check Cloudflare is pointing to correct IP
3. Check firewall allows port 80/443

#### Cache Not Working
- Purge cache: Cloudflare Dashboard → Caching → Purge Cache
- Verify Page Rules are configured correctly
- Check Safari dev tools for `cf-cache-status` header

### Summary

Your domain is now:
- ✅ Hosted on Synology NAS (saves $100+/year vs cloud providers)
- ✅ Protected by Cloudflare (DDoS protection, faster cache)
- ✅ Encrypted with HTTPS (Cloudflare provides free SSL)
- ✅ Fast globally with CDN caching
- ✅ Ready for `wesleyjeantyresume.com` visits!

**Next**: Visit https://wesleyjeantyresume.com to verify everything works

## Comparison: GCP vs Synology + Cloudflare

| Feature | GCP | Synology + Cloudflare |
|---------|-----|----------------------|
| Storage | Paid (~$0.10/GB/month) | Unlimited local |
| HTTPS | Free (Google managed) | Free (Cloudflare) |
| CDN | Paid (CloudFront) | Free (Cloudflare) |
| DNS | Paid (Route 53) | Free (Cloudflare) |
| DDoS Protection | Paid | Free (Cloudflare) |
| Uptime | 99.99% SLA | Depends on your ISP |
| Cold starts | ~100-200ms | None (always warm) |
| **Monthly Cost** | **$20-50+** | **$0-2** |

## Next Steps

1. ✅ Register domain (if needed)
2. ✅ Create Cloudflare account
3. ✅ Update nameservers
4. ✅ Configure DNS records
5. ✅ Test HTTPS access
6. ✅ Set up Page Rules for caching
7. ✅ Monitor via Cloudflare Analytics

## Additional Resources

- [Cloudflare DNS Learning Center](https://www.cloudflare.com/learning/dns/what-is-dns/)
- [Cloudflare SSL/TLS Guide](https://support.cloudflare.com/hc/en-us/articles/200170416-Overview-of-the-Cloudflare-SSL-TLS-options)
- [Cloudflare DDoS Protection](https://www.cloudflare.com/ddos/)
- [Synology Dynamic DNS Guide](https://kb.synology.com/en-us/DSM/help/DSM/AdminCenter/connection_ddns)

---

**Perfect for**: Self-hosted resume sites, portfolios, blogs
**Free Forever**: Yes, with unlimited bandwidth
**Performance**: Global CDN + local Synology = fast everywhere
