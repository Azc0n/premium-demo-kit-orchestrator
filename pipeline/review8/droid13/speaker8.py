"""Keep the native GroupCallUserCell voice lease alive during a slow AVD take."""
from pathlib import Path
import sys


def patch(root):
    src=Path(root)/'TMessagesProj/src/main/java/org/telegram/messenger/promodemo/PromoDemoVideoChat.java'
    text=src.read_text()
    if 'slow AVD runs' in text:return
    old='''            if (frames[0]++ % 6 != 0) {
                return;
            }
'''
    if text.count(old)!=1:raise ValueError('Unexpected speaker clock')
    text=text.replace(old,'').replace('        final int[] frames = {0};\n','')
    start=text.index('     * The staged speaker')
    end=text.index('     */',start)
    text=text[:start]+'''     * In slow AVD runs the display clock is stretched but the native
     * 500ms voice lease uses elapsed time. Renew the lease on every tick
     * while still evaluating the speaker envelope on the clip clock.
'''+text[end:]
    src.write_text(text)


if __name__=='__main__':
    patch(sys.argv[1])
