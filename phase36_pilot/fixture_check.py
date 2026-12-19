import json, time
from adapter_lib import fixture_check
t0=time.time(); out=fixture_check(); out['elapsed_s']=round(time.time()-t0,6)
print(json.dumps(out,indent=2))
open('fixture_check.json','w').write(json.dumps(out,indent=2))
