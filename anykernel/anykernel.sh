### AnyKernel3 Ramdisk Mod Script
## osm0sis @ xda-developers
## Target: Google Pixel 4 XL (coral) / Pixel 4 (flame) - Droidspaces Kernel

### AnyKernel setup
# global properties
properties() { '
kernel.string=Pixel 4 XL (coral) 4.14 Droidspaces Kernel
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=coral
device.name2=flame
supported.versions=13 - 17
supported.patchlevels=
supported.vendorpatchlevels=
'; }

### AnyKernel install
block=boot;
is_slot_device=1;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;

# import functions/variables and setup patching - see for reference (DO NOT REMOVE)
. tools/ak3-core.sh;

# boot install
split_boot;
flash_boot;
## end boot install
