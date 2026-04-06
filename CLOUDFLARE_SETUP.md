# Cloudflare DNS Setup for botwave.app

## Manual Configuration Required

Since Cloudflare API access requires verification, follow these steps to manually configure your domain:

### Step 1: Add Domain to GitHub Pages

1. Go to https://github.com/LyferGang/LyferGang.github.io/settings/pages
2. Under "Custom domain", enter: `botwave.app`
3. Click "Save"
4. Check "Enforce HTTPS" (wait for DNS to propagate first)

### Step 2: Configure Cloudflare DNS

Log into Cloudflare dashboard: https://dash.cloudflare.com

Add these DNS records:

**Option A: CNAME Record (Recommended)**
```
Type: CNAME
Name: @
Target: lyfergang.github.io
TTL: Auto
Proxy status: DNS only (grey cloud)
```

**Option B: A Records (Alternative)**
```
Type: A
Name: @
Target: 185.199.108.153
Target: 185.199.109.153
Target: 185.199.110.153
Target: 185.199.111.153
TTL: Auto
```

### Step 3: Verify Setup

Wait 5-10 minutes for DNS propagation, then test:

```bash
# Check DNS resolution
nslookup botwave.app

# Should return: lyfergang.github.io or GitHub IPs
```

### Step 4: Test Website

Visit: https://botwave.app

If you see a 404, ensure:
1. CNAME file exists in repo root with "botwave.app"
2. index.html exists at repo root
3. DNS has propagated (can take up to 24 hours)

## Troubleshooting

**HTTPS not working?**
- Wait 24 hours after DNS configuration
- Ensure "Enforce HTTPS" is checked in GitHub Pages settings

**Domain showing old content?**
- Clear Cloudflare cache: Dashboard → Caching → Purge Everything

**GitHub Pages 404?**
- Verify CNAME file exists in repository root
- Check that it contains exactly: `botwave.app`

## Security Notes

- Keep "Always Use HTTPS" enabled in Cloudflare
- Enable "Automatic HTTPS Rewrites"
- Set SSL/TLS mode to "Full (strict)" once HTTPS is working
