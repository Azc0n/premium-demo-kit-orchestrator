import lldb, sys, freeze
VIEWS = [('ctxExtracted', '0x10be7b2c0'), ('aniContainer', '0x10bf6c600'), ('backdrop', '0x10bf9ea00'), ('clipping', '0x10bf9f800'), ('textContent', '0x10bf14600'), ('textContainer', '0x10bf14800'), ('textNode', '0x10bf14a00'), ('replicant', '0x10be7ad80')]
def geom(debugger, command, result, internal_dict):
    p = debugger.GetSelectedTarget().GetProcess()
    out = open(command.strip(), 'w')
    for name, a in VIEWS:
        out.write('=== %s %s\n' % (name, a))
        L = '((CALayer *)[(UIView *)%s layer])' % a
        for k in ['position', 'bounds', 'anchorPoint', 'masksToBounds', 'opacity', 'hidden']:
            freeze.ev(p, '(id)[%s valueForKey:@"%s"]' % (L, k), out)
        for k in ['position', 'bounds', 'opacity']:
            freeze.ev(p, '(id)[(CALayer *)[%s presentationLayer] valueForKey:@"%s"]' % (L, k), out)
        freeze.ev(p, '(id)[%s animationKeys]' % L, out)
        freeze.ev(p, '(id)[%s mask]' % L, out)
    out.close()
def __lldb_init_module(debugger, internal_dict):
    debugger.HandleCommand('command script add -f geom.geom geom')
