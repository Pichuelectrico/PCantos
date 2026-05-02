#!/usr/bin/env bash
PID="$1"
[ -z "$PID" ] && { echo "uso: $0 <PID>"; exit 1; }

echo "== PID $PID =="
echo "-- cmdline --"
tr '\0' ' ' </proc/$PID/cmdline 2>/dev/null || echo "no cmdline"; echo

echo "-- cgroup -> container --"
CID=$(grep -Eo '([0-9a-f]{64})' /proc/$PID/cgroup 2>/dev/null | head -n1)
echo "CID=$CID"
docker ps --no-trunc --format '{{.ID}}  {{.Names}}' | awk -v id="$CID" '$1==id{print "NAME="$2}'

echo "-- GPU / VRAM --"
nvidia-smi --query-compute-apps=pid,gpu_uuid,gpu_bus_id,used_gpu_memory --format=csv,noheader | awk -F',' -v p="$PID" '$1==p{print $0}'
nvidia-smi pmon -c 1 | awk -v p="$PID" '$3 ~ /C|G/ && $2==p {print $0}'
