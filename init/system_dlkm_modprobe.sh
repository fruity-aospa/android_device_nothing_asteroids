#! /vendor/bin/sh

SYSTEM_DLKM_DIR="/system_dlkm/lib/modules"
VENDOR_DLKM_DIR="/vendor_dlkm/lib/modules"

MODPROBE="/vendor/bin/modprobe"

for dir in "${SYSTEM_DLKM_DIR}" "${SYSTEM_DLKM_DIR}"/* ;
do
	# 6.1 GKI modules are installed in a versioned directory by the ROM build.
	[ -f "${dir}/modules.dep" ] || continue
	if [ -e ${VENDOR_DLKM_DIR}/system_dlkm.modules.blocklist ] && grep -q blocklist ${VENDOR_DLKM_DIR}/system_dlkm.modules.blocklist; then
		blocklist_expr="$(sed -n -e 's/blocklist \(.*\)/\1/p' ${VENDOR_DLKM_DIR}/system_dlkm.modules.blocklist | sed -e 's/-/[-_]/g' -e 's/^/-e /')"
	else
		# Use pattern that won't be found in modules list so that all modules pass through grep below
		blocklist_expr="-e %"
	fi
	# Use the packaged order. Android modprobe tries every positional argument
	# and returns failure if any requested module failed to load.
	[ -s "${dir}/modules.load" ] || continue
	load_modules=$(grep -w -v ${blocklist_expr} "${dir}/modules.load")
	[ -n "$load_modules" ] || continue
	exec "$MODPROBE" -b -s -d "$dir" -a $load_modules > /dev/null
done

exit 1
