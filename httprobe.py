#!/usr/bin/env python3
"""httprobe - Probe HTTP endpoints for health/status."""
import urllib.request, urllib.error, argparse, sys, time, json, ssl, concurrent.futures

def probe(url, timeout=5, follow=True, expect_status=None, expect_body=None):
    start = time.time()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'httprobe/1.0'})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            body = r.read(8192).decode(errors='replace')
            elapsed = (time.time() - start) * 1000
            status = r.status
            ok = True
            if expect_status and status != expect_status: ok = False
            if expect_body and expect_body not in body: ok = False
            return {'url': url, 'status': status, 'ms': elapsed, 'ok': ok,
                    'size': len(body), 'content_type': r.headers.get('Content-Type', '')}
    except urllib.error.HTTPError as e:
        elapsed = (time.time() - start) * 1000
        return {'url': url, 'status': e.code, 'ms': elapsed, 'ok': False, 'error': str(e)}
    except Exception as e:
        elapsed = (time.time() - start) * 1000
        return {'url': url, 'status': 0, 'ms': elapsed, 'ok': False, 'error': str(e)}

def main():
    p = argparse.ArgumentParser(description='HTTP endpoint prober')
    p.add_argument('urls', nargs='*', help='URLs to probe')
    p.add_argument('-f', '--file', help='File with URLs (one per line)')
    p.add_argument('-t', '--timeout', type=float, default=5)
    p.add_argument('-w', '--workers', type=int, default=10)
    p.add_argument('-r', '--repeat', type=int, default=1, help='Repeat N times')
    p.add_argument('-i', '--interval', type=float, default=1, help='Interval between repeats')
    p.add_argument('--expect-status', type=int)
    p.add_argument('--expect-body', help='Expected string in body')
    p.add_argument('-j', '--json', action='store_true')
    args = p.parse_args()

    urls = list(args.urls)
    if args.file:
        with open(args.file) as f:
            urls.extend(line.strip() for line in f if line.strip() and not line.startswith('#'))
    if not urls:
        print("No URLs provided"); sys.exit(1)

    for rep in range(args.repeat):
        if args.repeat > 1 and rep > 0:
            time.sleep(args.interval)
            print(f"\n--- Round {rep+1} ---")
        
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futures = {ex.submit(probe, url, args.timeout, True, args.expect_status, args.expect_body): url for url in urls}
            for f in concurrent.futures.as_completed(futures):
                results.append(f.result())
        
        results.sort(key=lambda r: urls.index(r['url']))
        
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            for r in results:
                icon = '✓' if r['ok'] else '✗'
                status = r['status'] or 'ERR'
                ms = f"{r['ms']:.0f}ms"
                err = f" ({r.get('error', '')[:40]})" if 'error' in r else ''
                print(f"  {icon} {status:<4} {ms:>7}  {r['url']}{err}")
            
            ok = sum(1 for r in results if r['ok'])
            print(f"\n{ok}/{len(results)} healthy")

if __name__ == '__main__':
    main()
