#!/bin/bash
# Checks the code against minSdk: Android Lint with only NewApi / InlinedApi (Tools/lint-newapi.gradle),
# the report filtered to the given paths. Without arguments: the files changed against HEAD, and the new ones.
#
#   Tools/check_api.sh                                         # what is changed now
#   Tools/check_api.sh TMessagesProj/src/main/java/org/telegram/ui/QrShare
#   Tools/check_api.sh --no-run <paths>                        # only filter the last report
#
# Exit code 1 when an issue is found in those paths.
set -e
cd "$(dirname "$0")/.."

RUN=1
if [ "$1" = "--no-run" ]; then
    RUN=0
    shift
fi

if [ $# -gt 0 ]; then
    PATHS=("$@")
else
    PATHS=()
    while IFS= read -r line; do PATHS+=("$line"); done < <(
        { git diff --name-only HEAD; git ls-files --others --exclude-standard; } | grep '\.\(java\|kt\)$' | sort -u
    )
    if [ ${#PATHS[@]} -eq 0 ]; then
        echo "No changed Java/Kotlin files."
        exit 0
    fi
fi

REPORT=TMessagesProj/build/reports/lint-newapi.xml
if [ $RUN -eq 1 ]; then
    ./gradlew -q -I Tools/lint-newapi.gradle :TMessagesProj:lintDebug \
        -x lintAnalyzeDebugAndroidTest -x lintAnalyzeDebugUnitTest
fi
if [ ! -f "$REPORT" ]; then
    echo "No report at $REPORT"
    exit 2
fi

python3 -I - "$REPORT" "$PWD" "${PATHS[@]}" <<'EOF'
import sys
import xml.etree.ElementTree as ET

report, root, paths = sys.argv[1], sys.argv[2].rstrip('/') + '/', sys.argv[3:]
prefixes = [p if p.startswith('/') else root + p for p in paths]
found = 0
for issue in ET.parse(report).getroot().iter('issue'):
    for loc in issue.iter('location'):
        file = loc.get('file', '')
        if any(file == p or file.startswith(p.rstrip('/') + '/') for p in prefixes):
            found += 1
            print('%s:%s: %s' % (file[len(root):] if file.startswith(root) else file, loc.get('line', '?'), issue.get('message')))
            break
print('%d API level issue(s) in the checked paths.' % found)
sys.exit(1 if found else 0)
EOF
