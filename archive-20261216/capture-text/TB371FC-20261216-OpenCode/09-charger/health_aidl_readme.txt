Example (assuming that your health AIDL service runs in domain
`hal_health_tuna`:

```text
type hal_health_tuna, domain;
hal_server_domain(hal_health_tuna, hal_health)
type hal_health_tuna_exec, exec_type, vendor_file_type, file_type;

# allow hal_health_tuna ...;
```

If you did not define a separate domain, the domain is likely
`hal_health_default`. The device-specific rules for it is likely at
`device/<manufacturer>/<device>/sepolicy/vendor/hal_health_default.te`.
In this case, the aforementioned SELinux rules and types has already been
defined. You only need to add device-specific permissions.

```text
# allow hal_health_default ...;
```

### Implementing charger {#charger}

#### Move charger resources to `/vendor`

Ensure that charger resources are installed to `/vendor`, not `/product`.

`animation.txt` must be moved to the following location:

```text
/vendor/etc/res/values/charger/animation.txt
```

Charger resources in `/system` is not read by the health HAL service in
`/vendor`. Specifically, resources should be installed to the following
location:

```
/vendor/etc/res/images/charger/*.png
```

If resources are not found in these locations, the health HAL service falls
back to the following locations:

```
/vendor/etc/res/images/charger/default/*.png
```

You can use the default resources by installing the default module:

```makefile
PRODUCT_PACKAGES += charger_res_images_vendor
```

#### Modify `init.rc` for charger

It is recommended that you move the existing `service` entry with
`class charger` to the `init.rc` file in your custom health service.

If there are existing actions in the rc file triggered by
`on property:init.svc.<name>=running`, where `<name>` is the name of your
existing charger service (usually `vendor.charger`), then the name of the
service must be kept as-is. If you modify the name of the service, the actions
are not triggered properly.

Modify the entry to invoke the health service binary with `--charger` argument.
