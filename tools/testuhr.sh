#!/bin/sh
# Führt einen Testlauf mit festem Testtag aus (tests/README.md, „Fester Testtag“):  tools/testuhr.sh python -m pytest …
# Im Januar und Februar gibt es „dieses Jahr“ noch kaum Daten; Jahresziele, Rückblick und Hinweise erscheinen dann zu Recht nicht. Damit die Tests nicht vom Kalender abhängen,
# läuft die Uhr der Testprozesse in diesen Monaten ab dem 15.12. des Vorjahres (anderer Tag: MT_TESTTAG). Wartezeiten (monotone Uhr) bleiben echt.
set -e
monat=$(date +%m)
if [ -z "$MT_TESTTAG" ] && [ "$monat" != 01 ] && [ "$monat" != 02 ]; then exec "$@"; fi          # ab März läuft alles mit der echten Uhr
tag="${MT_TESTTAG:-$(( $(date +%Y) - 1 ))-12-15 12:00}"
lib="${TMPDIR:-/tmp}/mt-testuhr.so"
gcc -shared -fPIC -O2 -o "$lib" "$(dirname "$0")/testuhr.c" -ldl
MT_UHR_VERSATZ=$(( $(TZ=Europe/Berlin date -d "$tag" +%s) - $(date +%s) ))
export MT_UHR_VERSATZ
LD_PRELOAD="$lib${LD_PRELOAD:+:$LD_PRELOAD}" exec "$@"
