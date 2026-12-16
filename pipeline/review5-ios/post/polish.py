from paths import *
import importlib
def polish(edit,i,f):
 hooks=json.load(open(V/'hooks.json')) if not hasattr(edit,'hooks') else None
 if hooks is not None:
  edit.hooks=[getattr(importlib.import_module(mod.split(':')[0]),mod.split(':')[-1] if ':' in mod else 'fix') for mod in hooks.get(edit.pl+'/'+edit.key,[])]
 for cb in edit.hooks:f=cb(edit,i,f)
 return f
