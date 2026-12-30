#!/vendor/bin/sh

hwid=$(cat /sys/bus/i2c/devices/1-0008/hw_version) || exit 1
case "$hwid" in
    ST21)
        case "$(getprop ro.boot.pbid)" in
            Base) config=libnfc-hal-st21-BASE.conf ;;
            Pro) config=libnfc-hal-st21-PRO.conf ;;
            *) exit 1 ;;
        esac
        ;;
    ST54)
        case "$(getprop ro.boot.hardware.sku)" in
            JPN) config=libnfc-hal-st54j-JPN.conf ;;
            *) config=libnfc-hal-st54j-PRO.conf ;;
        esac
        ;;
    *) exit 1 ;;
esac

# init persists these values. Never announce a model without its configuration.
setprop vendor.nfc.config_file_name "$config" || exit 1
setprop vendor.nfc_model "$hwid"
