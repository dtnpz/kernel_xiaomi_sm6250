# F04 • OrangeFox compatibility review

The [board recipe](https://github.com/AzyrRuthless/ofox_device_xiaomi_miatoll/blob/b98dce717502dbb778245003779ecd8f3ea4e6f6/BoardConfig.mk) uses a prebuilt Image.gz. Neither the GKI build nor the archived boot image establishes that recovery kernel's config. Require CONFIG_EROFS_FS and LZ4 decoding, EROFS xattrs and security labels, device mapper and logical partition mapping at recovery startup. Check built-ins or prove module availability before mounts. The config, label handling and actual decryption remain unknown.

The [standard fstab](https://github.com/AzyrRuthless/ofox_device_xiaomi_miatoll/blob/b98dce717502dbb778245003779ecd8f3ea4e6f6/recovery/root/system/etc/recovery.fstab) and [wrapped-key variant](https://github.com/AzyrRuthless/ofox_device_xiaomi_miatoll/blob/b98dce717502dbb778245003779ecd8f3ea4e6f6/recovery/root/system/etc/recovery-fbev2-wrap0.fstab) agree on this table. The [donor inspection](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49181000017) supplies the target filesystem information.

| Logical name | Recovery definition | Donor requirement |
|---|---|---|
| system | EXT4 ro, wait, logical, first_stage_mount, avb=vbmeta_system | EROFS 4096, LZ4 |
| system_ext | EXT4 ro, wait, logical, first_stage_mount, avb | EROFS 4096, LZ4 |
| product | EXT4 ro, wait, logical, first_stage_mount, avb | EROFS 4096, LZ4 |
| mi_ext | absent from both tables and board partition group | EROFS 4096, LZ4 |

A separate recovery adaptation is required for this reference if all four donor filesystems are retained. Confirm the resulting logical partition map and space budget before adding mi_ext. Preserve legacy EXT4 handling where needed. Do not carry EXT4 barrier or discard options into EROFS. Verify trust metadata against the final layout. Retain original vendor and ODM until independently reviewed.

Both variants use F2FS inline encryption and an EXT4 metadata partition. The default selects v2+inlinecrypt_optimized. The alternate also specifies wrappedkey_v0 for file and metadata encryption. The default resembles the archived test profile, but neither file identifies an installed device. Require independent evidence of the precise key policy, metadata handling, recovery build and credential-encrypted file access. No formatting, conversion or key change is authorized. No installation approval.
