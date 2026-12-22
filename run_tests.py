"""Execute the new workbench contract. Missing tests, errors and skips fail."""
from pathlib import Path
import argparse,json,os,sys,time,unittest
from forge_core.common import *
from tools.test_environment import prepare_test_environment
ROOT=Path(__file__).resolve().parent
prepare_test_environment()
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
if a.out.exists():raise SystemExit('Choose a new output directory')
a.out.mkdir(parents=True)
binding={str(x.relative_to(ROOT)):sha(read(x)) for x in sorted((ROOT/'tests').glob('*.py'))}
start=time.monotonic();suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
# Preserve completed tests and the active test when an external watchdog stops
# the process. The final JSON receipt is still written only after completion.
fd=os.open(a.out/'tests.txt',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as stream:
    r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
obj={'tests_run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skips':len(r.skipped),'failed_ids':[t.id() for t,_ in r.failures],'error_ids':[t.id() for t,_ in r.errors],'duration_seconds':time.monotonic()-start,'test_binding':binding,'independent_evaluation':False,'release_approved':False}
write(a.out/'tests.json',canonical(obj),new=True)
print(json.dumps(obj));raise SystemExit(0 if r.testsRun>0 and r.wasSuccessful() and not r.skipped else 2)
