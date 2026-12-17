# AOSP Perfetto on TB371FC

The shipped Android 17 traced binds a VSOCK producer listener as well as
its Unix sockets. The board needs the socket family. It does not need a
hypervisor transport for local tracing. Merge perfetto.config into the
ACK 6.18.65 device configuration before olddefconfig. Require
CONFIG_VSOCKETS=y in the final config and recheck the module ABI.

## M1 live diagnostic (not a cold-boot result)

On TB371FC-UNIT-A, boot df3ee2c4-7415-42c1-b6b8-01ba4d0af513, the early-UFS boot
and Thermal01 vendor had CONFIG_VSOCKETS unset. The device repeatedly logged

    host_impl.cc:163 Failed to create vsock://-1:2010 (errno: 97, Address family not supported by protocol)

Building the unmodified net/vmw_vsock core with Clang r596125 against the
deployed output matched all 77 required CRCs. Module SHA-256 was
3c0eebe92bdc296e60c3fcc45e1d4840c92cbe49d026bae80611592681158bb1.
A single RAM-only module load at uptime 1060.78 s let init recover without
a property change, service restart command or transport module.

    service.cc:304 Started traced, listening on /dev/socket/traced_producer /dev/socket/traced_consumer
    probes_producer.cc:435 Connected to the service
    1068.18 running 18838
    1761.22 running 18838
    Service: Perfetto v58.3 (N/A)
    linux.sys_stats                          perfetto.traced_probes (2)

Only CONFIG_VSOCKETS switched on in the isolated olddefconfig comparison.
The two diagnostic and loopback defaults were explicitly left off.
Keep the test module out of the product. Verify a fresh boot without a
manual load, stable traced PID, and both linux.ftrace and linux.sys_stats
in perfetto --query before claiming the persistent fix.
