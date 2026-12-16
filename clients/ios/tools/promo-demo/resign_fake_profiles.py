#!/usr/bin/env python3
"""Re-sign the fake-codesigning provisioning profiles with a new ExpirationDate.

The profiles in build-system/fake-codesigning/profiles are CMS-signed plists; rules_apple's plisttool refuses an
expired one ("provisioning profile ExpirationDate is in the past"), which fails every build at
ProcessEntitlementsFiles. This rewrites ExpirationDate (and the developer certificate) and re-signs each profile with
build-system/fake-codesigning/certs/SelfSigned.p12, reusing build-system/Make/GenerateProfiles.py's keychain helpers.

    python3 tools/promo-demo/resign_fake_profiles.py [--until 2036-01-01] [--profiles build-system/fake-codesigning/profiles]
"""
import argparse, base64, datetime, os, plistlib, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'build-system', 'Make'))
os.environ['PATH'] = '/opt/homebrew/opt/openssl@3/bin:' + os.environ.get('PATH', '')  # LibreSSL has no -legacy
import GenerateProfiles as G
from BuildEnvironment import run_executable_with_output

def setup_keychain(p12):
    # Own helper: GenerateProfiles.setup_temp_keychain rewrites the user's keychain search list with a broken argument.
    name, pw = 'resign-fake-profiles.keychain', os.urandom(32).hex()
    run_executable_with_output('security', arguments=['delete-keychain', name], check_result=False)
    run_executable_with_output('security', arguments=['create-keychain', '-p', pw, name], check_result=True)
    run_executable_with_output('security', arguments=['set-keychain-settings', name])
    run_executable_with_output('security', arguments=['unlock-keychain', '-p', pw, name])
    run_executable_with_output('security', arguments=['import', p12, '-k', name, '-P', '', '-T', '/usr/bin/codesign', '-T', '/usr/bin/security'], check_result=True)
    run_executable_with_output('security', arguments=['set-key-partition-list', '-S', 'apple-tool:,apple:', '-k', pw, name], check_result=True)
    return name

ap = argparse.ArgumentParser()
ap.add_argument('--until', default='2036-01-01')
ap.add_argument('--profiles', default=os.path.join(REPO, 'build-system', 'fake-codesigning', 'profiles'))
ap.add_argument('--certs', default=os.path.join(REPO, 'build-system', 'fake-codesigning', 'certs'))
args = ap.parse_args()
p12 = os.path.join(args.certs, 'SelfSigned.p12')
cert_b64 = G.get_certificate_base64_from_p12(p12, '')
identity = G.get_signing_identity_from_p12(p12, '')
until = datetime.datetime.strptime(args.until, '%Y-%m-%d')
print('identity:', identity, '| new ExpirationDate:', until.isoformat())
keychain = setup_keychain(p12)
try:
    for fn in sorted(os.listdir(args.profiles)):
        if not fn.endswith('.mobileprovision'):
            continue
        path = os.path.join(args.profiles, fn)
        xml = run_executable_with_output('security', arguments=['cms', '-D', '-i', path], check_result=True)
        d = plistlib.loads(xml.encode('utf-8'))
        old = d.get('ExpirationDate')
        d['ExpirationDate'] = until
        d['DeveloperCertificates'] = [base64.b64decode(cert_b64)]
        d.pop('DER-Encoded-Profile', None)
        tmp = tempfile.mktemp(suffix='.plist')
        with open(tmp, 'wb') as f:
            plistlib.dump(d, f)
        run_executable_with_output('security', arguments=['cms', '-S', '-k', keychain, '-N', identity, '-i', tmp, '-o', path], check_result=True)
        os.unlink(tmp)
        check = plistlib.loads(run_executable_with_output('security', arguments=['cms', '-D', '-i', path], check_result=True).encode('utf-8'))
        print('%-40s %s -> %s' % (fn, old.date() if old else '?', check['ExpirationDate'].date()))
finally:
    run_executable_with_output('security', arguments=['delete-keychain', keychain], check_result=False)
