#!/bin/sh

set -eu

cd "$(dirname "$0")"

checksum_inputs() {
	cksum noqte.sfd specimen.txt Makefile build.sh
}

rebuild() {
	printf '%s\n' 'Rebuilding specimen...'
	"${MAKE:-make}" proof
}

interval=${WATCH_INTERVAL:-1}
previous=$(checksum_inputs)

rebuild
printf '%s\n' 'Watching noqte.sfd and specimen inputs; press Ctrl-C to stop.'

while :; do
	sleep "$interval"
	current=$(checksum_inputs)
	if [ "$current" != "$previous" ]; then
		previous=$current
		rebuild || true
	fi
done
