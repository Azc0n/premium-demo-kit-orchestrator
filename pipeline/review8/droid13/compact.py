"""Enable the compact AI Editor layout for the demo profile in a disposable source tree."""
import argparse
from pathlib import Path

def apply(tree):
    path=tree/'TMessagesProj/src/main/java/org/telegram/ui/Components/AIEditorAlert.java'
    old=path.read_text()
    marker='    private boolean hasAlways() {\n'
    guard='''        if (org.telegram.messenger.promodemo.PromoDemo.isEnabled()) {
            org.telegram.messenger.promodemo.PromoDemoProfile demo = org.telegram.messenger.promodemo.PromoDemo.getProfile();
            if (demo != null && demo.raw != null && demo.raw.optBoolean("hideAutoRewrite", false)) return false;
        }
'''
    if marker+guard in old:return
    if old.count(marker)!=1:raise ValueError(f'Unknown AI editor source in {path}')
    path.write_text(old.replace(marker,marker+guard))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tree',type=Path)
    apply(p.parse_args().tree)
