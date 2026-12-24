#!/usr/bin/env bash
# whisper-guard -- bring whisper back without a human (MUSHY-160).
#
# Two ways it goes away, neither of which docker repairs:
#   stopped   someone ran `docker stop` to free VRAM (for a game) and nobody
#             started it again. `unless-stopped` honours that across reboots:
#             2026-12-11 to 12-20, and 5.5 weeks in Jul-Aug.
#   lost GPU  NVML fails inside the running container while the host is fine
#             (08-23, 09-09, 09-18, 11-13). Only a container restart fixes it.
#
# A (re)start loads the ~2 GB model for a probe, so both repairs wait until the
# card has room. That is what keeps this from crashing a running game.
#
# To keep whisper down on purpose: systemctl --user stop whisper-guard.timer
set -uo pipefail

C="${GUARD_CONTAINER:-mushy-whisper-transcribe-1}"
MIN_DOWN_S="${GUARD_MIN_DOWN_S:-1800}"
MIN_FREE_MIB="${GUARD_MIN_FREE_MIB:-3000}"
RECHECK_S="${GUARD_RECHECK_S:-10}"

log() { echo "[whisper-guard] $*"; }
gpu_ok() { timeout 20 docker exec "$C" nvidia-smi -L >/dev/null 2>&1; }

state=$(docker inspect -f '{{.State.Status}}' "$C" 2>/dev/null) || { log "no container $C"; exit 0; }

case "$state" in
    running)
        gpu_ok && exit 0
        sleep "$RECHECK_S"
        gpu_ok && exit 0
        action=restart why="GPU lost inside the container" ;;
    exited)
        finished=$(date -d "$(docker inspect -f '{{.State.FinishedAt}}' "$C")" +%s) || exit 1
        down=$(( $(date +%s) - finished ))
        [ "$down" -lt "$MIN_DOWN_S" ] && exit 0
        action=start why="stopped for $((down / 60)) min" ;;
    *) exit 0 ;;
esac

free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
if ! [[ "$free" =~ ^[0-9]+$ ]]; then
    log "$why, but the host GPU does not answer either; not touching it"
    exit 1
fi
if [ "$free" -lt "$MIN_FREE_MIB" ]; then
    log "$why; waiting, only ${free} MiB free of the ${MIN_FREE_MIB} needed"
    exit 0
fi

log "$why; docker $action (${free} MiB free)"
docker "$action" "$C"
