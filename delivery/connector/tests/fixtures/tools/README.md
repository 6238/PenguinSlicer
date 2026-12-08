# The system tools' output, as the probe reads it

Each folder holds, for one system, what its tools print, as the connector's probe runs them
(`delivery/connector/penguin_delivery_connector/observe.py`, the table `TOOLS`):

| File | The tool |
|---|---|
| `ping_answered.txt`, `ping_silent.txt` | the system's `ping`, one echo, answered and not |
| `neighbours.txt` | the neighbour table: the printer at 192.168.1.40 there but stale (turned off), the router at 192.168.1.1 reachable |
| `network.txt` | the computer's addresses, 192.168.1.23 on a network of 254 addresses |
| `route.txt` | the routes, the router at 192.168.1.1 |

**Every file is believed.** They were written by hand from each tool's documented form, not
recorded from a computer. A calibration run on each system replaces them with what the tools
print there, the addresses replaced by the design's example values; where the real output
differs, the row of `TOOLS` is corrected, never the code that reads it. The test that reads
them is `test_connector_probe.py::test_each_systems_tool_output`.

No file holds a real address, hardware address or name: the addresses are the design's
examples and the hardware addresses are made up.
