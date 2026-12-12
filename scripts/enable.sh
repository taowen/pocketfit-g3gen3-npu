#!/system/bin/sh
set -eu
dir=/data/local/pocketfit-htp
find_cdsp() {
    for proc in /sys/class/remoteproc/remoteproc*; do
        [ "$(cat "$proc/name")" = "32300000.remoteproc-cdsp" ] && { echo "$proc"; return 0; }
    done
    return 1
}
if ! proc=$(find_cdsp); then
    [ -d /sys/module/pocketfit_cdsp ] || insmod "$dir/pocketfit_cdsp.ko"
    for i in 1 2 3 4 5; do
        proc=$(find_cdsp) && break
        sleep 1
    done
    [ -n "$proc" ] || { echo "CDSP registration failed" >&2; exit 1; }
fi
case "$(cat "$proc/state")" in
    offline) echo start > "$proc/state" ;;
    running) ;;
    *) echo "Unexpected CDSP state: $(cat "$proc/state")" >&2; exit 1 ;;
esac
[ "$(cat "$proc/state")" = running ]
[ "$(getprop init.svc.vendor.cdsprpcd)" = running ] || start vendor.cdsprpcd
for i in 1 2 3 4 5; do
    for channel in /sys/bus/rpmsg/devices/*remoteproc-cdsp*fastrpc*; do
        if [ -d "$channel" ] && [ "$(getprop init.svc.vendor.cdsprpcd)" = running ]; then
            echo "CDSP running; FastRPC ready"
            exit 0
        fi
    done
    sleep 1
done
echo "FastRPC did not become ready" >&2
exit 1
