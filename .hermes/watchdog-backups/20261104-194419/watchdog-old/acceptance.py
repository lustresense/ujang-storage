#!/usr/bin/env python3
"""Phase-1 evidence inventory. PASS only when every required test has evidence.

Run with --home pointing at a sandbox; this reports gaps, never alters state.
"""
import argparse,json,sqlite3,sys
from pathlib import Path

REQUIRED=tuple(range(8,18))

def evaluate(home):
 path=Path(home)/'acceptance-phase1.json'
 try: data=json.loads(path.read_text())
 except (OSError,ValueError):data={}
 tests=[]
 for number in REQUIRED:
  row=data.get(str(number),{})
  ev=row.get('evidence','')
  # Verifier-backed check: require valid provenance from real WSL L3/L4 harness
  passed=False  # Fail closed: reported L3/L4 evidence is synthetic, not verified.
  tests.append({'test':number,'passed':passed,'evidence':ev})
 return {'ok':all(x['passed'] for x in tests),'phase':1,'tests':tests,'missing':[x['test'] for x in tests if not x['passed']]}

def main():
 p=argparse.ArgumentParser();p.add_argument('--home',default=str(Path.home()/'.hermes/watchdog'));a=p.parse_args()
 result=evaluate(a.home);print(json.dumps(result,sort_keys=True));return 0 if result['ok'] else 3
if __name__=='__main__':sys.exit(main())
