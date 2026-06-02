#!/usr/bin/env python3
"""
Target Hunter v2
Discover web targets for bug bounty hunting.
Focus: serious sites with real security (not spam/scam).
"""

import json
import os
import sys
import re
from datetime import datetime
from urllib.parse import urlparse

EXA_API_KEY=os.environ.get("EXA_API_KEY", "")
FIRECRAWL_API_KEY=os.environ.get("FIRECRAWL_API_KEY", "")

# TLD Filter - LOW security = our targets (easy to test)
TLD_TARGETS = [
    "xyz", "top", "icu", "cfd", "sbs", "click", "link",
    "surf", "rest", "cam", "bond", "monster", "buzz",
    "space", "website", "press", "fun", "online", "site",
    "store", "tech", "club", "pw", "cc", "ws", "tk",
    "ml", "ga", "cf", "gq", "work", "gdn", "bid",
    "download", "racing", "review", "stream", "win",
    "accountant", "science", "party", "trade", "date",
    "faith", "loan", "men", "vip", "wang", "ren",
    "kim", "mom", "dad", "zip", "mov", "game",
    "lol", "rocks", "cheap", "farm", "estate",
]

# High security TLDs - skip these (hard targets)
TLD_SKIP = [
    "com", "net", "org", "de", "uk", "fr", "it", "es",
    "nl", "be", "se", "no", "dk", "fi", "pl", "cz",
    "at", "ch", "ie", "pt", "gr", "ro", "hu", "sk",
    "ca", "br", "mx", "ar", "cl", "pe", "za", "ng",
    "edu", "gov", "mil", "bank", "insurance",
    "io", "co", "me", "info", "biz", "asia",
    "id", "my", "sg", "ph", "th", "vn", "in",
    "kr", "jp", "tw", "hk", "au", "nz",
]

def get_tld(url):
    """Extract TLD from URL"""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        domain = domain.split(':')[0]  # Remove port
        parts = domain.split('.')
        if len(parts) >= 2:
            return parts[-1].lower()
    except:
        pass
    return ""

def is_serious_target(url):
    """Check if URL is a good target (low security TLD)"""
    tld = get_tld(url)
    
    # Our target TLDs (low security)
    if tld in TLD_TARGETS:
        return True
    
    # Skip high security TLDs
    if tld in TLD_SKIP:
        return False
    
    # Unknown TLD - might be interesting
    return True

def categorize_target(url):
    """Categorize target by TLD"""
    tld = get_tld(url)
    
    if tld in TLD_TARGETS:
        return "TARGET"  # Low security - our target
    elif tld in TLD_SKIP:
        return "SKIP"    # High security - skip
    else:
        return "UNKNOWN" # Unknown - might be interesting

def search_exa(query, num_results=10):
    """Search for targets using Exa API"""
    from exa_py import Exa
    
    if not EXA_API_KEY:
        print("❌ EXA_API_KEY not set")
        return []
    
    exa = Exa(api_key=EXA_API_KEY)
    
    try:
        results = exa.search(
            query,
            num_results=num_results,
        )
        
        targets = []
        for r in results.results:
            targets.append({
                "url": r.url,
                "title": r.title,
                "text": r.text[:500] if r.text else "",
                "highlights": r.highlights[:3] if r.highlights else [],
                "published": r.published_date if hasattr(r, 'published_date') else None,
            })
        
        return targets
    except Exception as e:
        print(f"Exa error: {e}")
        return []

def crawl_target(url, max_pages=10):
    """Crawl a target to discover endpoints"""
    from firecrawl import FirecrawlApp
    
    if not FIRECRAWL_API_KEY:
        print("❌ FIRECRAWL_API_KEY not set")
        return {}
    
    app = FirecrawlApp(api_key=FIRECRAWL_API_KEY)
    
    try:
        result = app.crawl_url(
            url,
            params={
                'limit': max_pages,
                'scrapeOptions': {
                    'formats': ['markdown', 'html'],
                }
            }
        )
        
        return result
    except Exception as e:
        print(f"Firecrawl error: {e}")
        return {}

def extract_endpoints(crawl_data):
    """Extract endpoints from crawl data"""
    endpoints = set()
    
    if not crawl_data or 'data' not in crawl_data:
        return list(endpoints)
    
    for page in crawl_data.get('data', []):
        url = page.get('metadata', {}).get('url', '')
        if url:
            endpoints.add(url)
        
        markdown = page.get('markdown', '')
        if markdown:
            links = re.findall(r'https?://[^\s\)\"]+', markdown)
            for link in links:
                endpoints.add(link)
    
    return sorted(list(endpoints))

def analyze_target(url):
    """Quick analysis of a target"""
    import requests
    
    try:
        resp = requests.get(url, timeout=10, allow_redirects=True, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        info = {
            "url": url,
            "status": resp.status_code,
            "headers": dict(resp.headers),
            "server": resp.headers.get('Server', 'Unknown'),
            "tech": [],
            "size": len(resp.content),
            "tld": get_tld(url),
            "category": categorize_target(url),
        }
        
        body = resp.text.lower()
        headers_str = str(resp.headers).lower()
        
        tech_signatures = {
            'php': ['x-powered-by: php', '.php'],
            'asp.net': ['x-aspnet', 'x-powered-by: asp.net', '__viewstate'],
            'node.js': ['x-powered-by: express'],
            'nginx': ['server: nginx'],
            'apache': ['server: apache'],
            'cloudflare': ['server: cloudflare', 'cf-ray'],
            'react': ['react', '_next'],
            'vue': ['vue', 'nuxt'],
            'angular': ['ng-', 'angular'],
            'wordpress': ['wp-content', 'wp-includes'],
            'laravel': ['laravel', 'x-csrf-token'],
            'django': ['csrfmiddlewaretoken', 'django'],
            'rails': ['x-powered-by: phusion', 'rails'],
            'jquery': ['jquery'],
            'bootstrap': ['bootstrap'],
            'tailwind': ['tailwind'],
        }
        
        for tech, signatures in tech_signatures.items():
            for sig in signatures:
                if sig in body or sig in headers_str:
                    info['tech'].append(tech)
                    break
        
        info['tech'] = list(set(info['tech']))
        
        # Check security headers
        security_headers = [
            'x-frame-options', 'content-security-policy',
            'x-xss-protection', 'strict-transport-security',
            'x-content-type-options', 'access-control-allow-origin',
        ]
        
        info['security_headers'] = {}
        info['missing_headers'] = []
        
        for h in security_headers:
            if h in resp.headers:
                info['security_headers'][h] = resp.headers[h]
            else:
                info['missing_headers'].append(h)
        
        # Security score (basic)
        score = 0
        if 'strict-transport-security' in resp.headers:
            score += 2
        if 'content-security-policy' in resp.headers:
            score += 2
        if 'x-frame-options' in resp.headers:
            score += 1
        if 'x-xss-protection' in resp.headers:
            score += 1
        if 'x-content-type-options' in resp.headers:
            score += 1
        
        info['security_score'] = score
        info['security_level'] = "LOW" if score <= 1 else "MEDIUM" if score <= 3 else "HIGH"
        
        return info
    except Exception as e:
        return {"url": url, "error": str(e)}

def hunt_gambling_sites(region="indonesia", num_results=20):
    """Search for gambling/betting sites"""
    queries = [
        f"situs judi online {region} terpercaya 2025",
        f"agen bola {region} resmi",
        f"casino online {region}",
        f"togel online {region} terpercaya",
        f"poker online {region}",
        f"judi online {region} terbaru",
        f"betting site {region}",
        f"online casino {region}",
    ]
    
    all_targets = []
    seen_urls = set()
    
    for query in queries:
        print(f"\n🔍 Searching: {query}")
        results = search_exa(query, num_results=5)
        
        for r in results:
            url = r['url']
            if url not in seen_urls and is_serious_target(url):
                seen_urls.add(url)
                all_targets.append(r)
                print(f"  ✅ {url} [{categorize_target(url)}]")
            elif url not in seen_urls:
                print(f"  ⛔ {url} [blacklist TLD]")
    
    return all_targets

def hunt_defi_protocols(chain="bsc", num_results=20):
    """Search for new DeFi protocols"""
    queries = [
        f"new DeFi protocol {chain} 2025",
        f"new DEX {chain} launch",
        f"DeFi yield farming {chain}",
        f"new lending protocol {chain}",
        f"new bridge {chain}",
        f"DeFi aggregator {chain}",
    ]
    
    all_targets = []
    seen_urls = set()
    
    for query in queries:
        print(f"\n🔍 Searching: {query}")
        results = search_exa(query, num_results=5)
        
        for r in results:
            url = r['url']
            if url not in seen_urls and is_serious_target(url):
                seen_urls.add(url)
                all_targets.append(r)
                print(f"  ✅ {url} [{categorize_target(url)}]")
    
    return all_targets

def hunt_new_webapps(category="general", num_results=20):
    """Search for new web applications"""
    queries = {
        "general": [
            "new web application launch 2025",
            "startup web app beta",
            "new SaaS platform launch",
        ],
        "ecommerce": [
            "new ecommerce platform 2025",
            "online marketplace launch",
            "new shopping website",
        ],
        "fintech": [
            "new fintech app launch 2025",
            "digital banking app",
            "payment gateway new",
        ],
        "gaming": [
            "new online gaming platform 2025",
            "web3 gaming launch",
            "NFT marketplace new",
        ],
    }
    
    queries_list = queries.get(category, queries["general"])
    
    all_targets = []
    seen_urls = set()
    
    for query in queries_list:
        print(f"\n🔍 Searching: {query}")
        results = search_exa(query, num_results=5)
        
        for r in results:
            url = r['url']
            if url not in seen_urls and is_serious_target(url):
                seen_urls.add(url)
                all_targets.append(r)
                print(f"  ✅ {url} [{categorize_target(url)}]")
    
    return all_targets

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Discover web targets for bug bounty")
    parser.add_argument("mode", choices=["gambling", "defi", "webapp", "custom"], help="Hunting mode")
    parser.add_argument("-q", "--query", help="Custom search query")
    parser.add_argument("-n", "--num", type=int, default=20, help="Number of results")
    parser.add_argument("-r", "--region", default="indonesia", help="Region for gambling")
    parser.add_argument("-c", "--chain", default="bsc", help="Chain for DeFi")
    parser.add_argument("--category", default="general", help="Web app category")
    parser.add_argument("-o", "--output", help="Output JSON file")
    parser.add_argument("--crawl", action="store_true", help="Also crawl discovered targets")
    parser.add_argument("--analyze", action="store_true", help="Analyze each target")
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print(f"TARGET HUNTER v2")
    print(f"Filter: LOW security TLDs only (.xyz, .top, .icu, dll)")
    print(f"{'='*60}")
    
    targets = []
    if args.mode == "gambling":
        targets = hunt_gambling_sites(args.region, args.num)
    elif args.mode == "defi":
        targets = hunt_defi_protocols(args.chain, args.num)
    elif args.mode == "webapp":
        targets = hunt_new_webapps(args.category, args.num)
    elif args.mode == "custom":
        if not args.query:
            print("❌ --query required for custom mode")
            sys.exit(1)
        raw_targets = search_exa(args.query, args.num)
        for t in raw_targets:
            url = t.get('url', '')
            cat = categorize_target(url)
            if cat == "TARGET":
                targets.append(t)
                print(f"  ✅ {url} [{get_tld(url)}]")
            elif cat == "SKIP":
                print(f"  ⛔ {url} [high security TLD, skip]")
            else:
                print(f"  ❓ {url} [unknown TLD]")
    
    print(f"\n{'='*60}")
    print(f"Found {len(targets)} serious targets")
    print(f"{'='*60}")
    
    # Analyze
    if args.analyze:
        print(f"\n📊 Analyzing targets...")
        for i, target in enumerate(targets, 1):
            url = target.get('url', '')
            if url:
                print(f"  [{i}/{len(targets)}] {url[:50]}...")
                info = analyze_target(url)
                target['analysis'] = info
    
    # Crawl
    if args.crawl:
        print(f"\n🕷️  Crawling targets...")
        for i, target in enumerate(targets[:5], 1):
            url = target.get('url', '')
            if url:
                print(f"  [{i}/{min(5, len(targets))}] {url[:50]}...")
                crawl_data = crawl_target(url, max_pages=5)
                endpoints = extract_endpoints(crawl_data)
                target['endpoints'] = endpoints
                target['crawl_pages'] = len(crawl_data.get('data', []))
    
    # Output
    output = {
        "mode": args.mode,
        "timestamp": datetime.now().isoformat(),
        "total": len(targets),
        "targets": targets,
    }
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(output, f, indent=2, default=str)
        print(f"\n💾 Saved to {args.output}")
    else:
        print(f"\n{'='*60}")
        print("TARGETS FOUND")
        print(f"{'='*60}")
        
        for i, t in enumerate(targets, 1):
            url = t.get('url', 'unknown')
            cat = categorize_target(url)
            print(f"\n{i}. {url}")
            print(f"   Title: {t.get('title', 'N/A')}")
            print(f"   TLD Category: {cat}")
            if t.get('analysis'):
                info = t['analysis']
                print(f"   Server: {info.get('server', 'N/A')}")
                print(f"   Tech: {', '.join(info.get('tech', []))}")
                print(f"   Security: {info.get('security_level', 'N/A')} (score: {info.get('security_score', 0)})")
                if info.get('missing_headers'):
                    print(f"   Missing Headers: {', '.join(info['missing_headers'])}")

if __name__ == "__main__":
    main()
