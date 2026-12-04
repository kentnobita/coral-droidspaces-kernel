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
device.name3=floral
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; } # end properties

### AnyKernel install
# boot shell variables
BLOCK=boot;
IS_SLOT_DEVICE=1;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

# import functions/variables and setup patching - see for reference (DO NOT REMOVE)
. tools/ak3-core.sh;

# boot install
split_boot;
flash_boot;
## end boot install
