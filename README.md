# httprobe
HTTP endpoint prober and health checker.
```bash
python httprobe.py https://google.com https://github.com
python httprobe.py -f urls.txt --expect-status 200 -j
python httprobe.py https://api.example.com -r 5 -i 2
```
## Zero dependencies. Python 3.6+.
